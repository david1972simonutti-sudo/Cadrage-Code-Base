#!/usr/bin/env python3
"""Hooks PreToolUse et PostToolUse — les données privées ne sortent que sur validation de l'utilisateur.

Tout ce que Claude lit part chez Anthropic. Règle : bloqué par défaut, une validation par envoi.
  1. lire UN fichier de données avec l'outil Read : accord demandé, fichier et destinataire affichés ;
  2. toute autre voie vers ces fichiers (shell, recherche, écriture) : refus ;
  3. interroger une base ou un serveur (psql, ssh, connecteur SQL…) : accord demandé
     (ou refus si donnees.acces_base vaut "deny") ;
  4. dès qu'une donnée privée a été lue dans la session, tout envoi extérieur (curl, web, connecteur)
     demande aussi un accord.
Après un envoi validé, le hook PostToolUse (--journal) note la date et la cible, jamais le contenu.

S'applique même sans .claude/cadrage.json. Limite connue : une commande qui construit le chemin
(variable, joker, `cd` puis chemin relatif) ou un script qui lit le dossier peut passer. Le bac à
sable de Claude Code (`sandbox` dans .claude/settings.json, proposé par /admin) ferme ces cas.
"""
from __future__ import annotations

import json
import re
import shlex
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadrage_lib as lib  # noqa: E402

OUTILS_FICHIER = {
    "Read": "file_path", "Write": "file_path", "Edit": "file_path",
    "MultiEdit": "file_path", "NotebookEdit": "notebook_path",
    "Grep": "path", "Glob": "path",
}

MESSAGE_DONNEES = (
    "accès refusé à « {chemin} » : c'est un dossier de vraies données. Tout ce que "
    "tu lis part chez Anthropic. Travaille avec des fausses données dans fixtures/. "
    "Si l'utilisateur t'a demandé explicitement ce fichier, ouvre-le avec l'outil Read, "
    "un fichier à la fois : il devra valider l'envoi."
)
MESSAGE_EXTENSION = (
    "accès refusé à « {chemin} » : extension sensible ({ext}) hors d'un dossier de "
    "fausses données ({factices}). Si c'est un fichier factice, place-le dans fixtures/."
)


def _probleme_chemin(chemin: Path, racine: Path, config: Dict[str, Any]) -> str:
    for dossier in lib.dossiers_donnees(config):
        if lib.est_sous(chemin, dossier):
            return MESSAGE_DONNEES.format(chemin=chemin)
    extensions = [e.lower() for e in config["donnees"]["extensions_sensibles"]]
    suffixe = chemin.suffix.lower()
    if suffixe and suffixe in extensions:
        rel = lib.relatif(chemin, racine)
        factices = config["donnees"]["dossiers_factices"]
        if rel is None or not lib.correspond(rel, factices):
            return MESSAGE_EXTENSION.format(chemin=chemin, ext=suffixe, factices=", ".join(factices))
    return ""


def _jetons(commande: str) -> List[str]:
    try:
        lex = shlex.shlex(commande, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        return list(lex)
    except ValueError:
        return commande.split()


def _probleme_commande(commande: str, racine: Path, config: Dict[str, Any]) -> str:
    # 1. Mention littérale d'un dossier de données (même collée à autre chose : >, =, ")
    for dossier in lib.dossiers_donnees(config):
        formes = {str(dossier)}
        maison = Path.home().resolve()
        if lib.est_sous(dossier, maison):
            suite = "/".join(dossier.parts[len(maison.parts):])
            formes |= {"~/" + suite, "$HOME/" + suite, "${HOME}/" + suite}
        for forme in formes:
            if re.search(re.escape(forme) + r"(?:/|\b|$)", commande, flags=re.IGNORECASE):
                return MESSAGE_DONNEES.format(chemin=forme)
    # 2. Chaque jeton qui ressemble à un chemin
    for jeton in _jetons(commande):
        if not jeton or jeton.startswith("-") or ("/" not in jeton and "." not in jeton):
            continue
        valeur = jeton.split("=", 1)[1] if jeton.count("=") == 1 and not jeton.startswith("=") else jeton
        probleme = _probleme_chemin(lib.resoudre(valeur, racine), racine, config)
        if probleme:
            return probleme
    return ""


REQUETE_MCP = re.compile(r"^mcp__.*__(?:execute_sql|query|run_query|query_logs|run_notebook)$")
# Outils qui affichent le contenu d'une base ou d'un serveur.
ACCES_DISTANT = re.compile(
    r"(?:^\s*|[;&|(`]\s*|\b(?:sudo|env|exec|xargs|time|nohup)\s+|\b\w+=\S*\s+|-c\s*['\"]\s*)(?:[\w/.-]*/)?(?:psql|pg_dump|pg_dumpall|mysql|mysqldump|mariadb|mongosh|mongodump|mongoexport|sqlite3|"
    r"redis-cli|sqlcmd|bq|ssh|scp|sftp|rsync|smbutil|mount(?:_\w+)?)\s"
)


ENVOI = re.compile(r"\b(?:curl|wget|nc|ncat|telnet|ftp|http|mail|sendmail|gh|git\s+push|npm\s+publish)\b")


def journal() -> Path:
    return lib.dossier_etat("sorties") / "journal.jsonl"


def session_exposee(session: str) -> bool:
    """Une donnée privée a-t-elle déjà été lue dans cette session ?"""
    try:
        lignes = journal().read_text(encoding="utf-8").splitlines()
    except OSError:
        return False
    return any(json.loads(ligne)["session"] == session for ligne in lignes)


def evaluer(entree: Dict[str, Any]) -> Tuple[str, str, bool]:
    """(décision, motif, vrai si l'action expose une donnée privée). Décision vide = laisser passer."""
    racine = lib.racine_projet(entree)
    config, _ = lib.charger_config(racine)
    outil = str(entree.get("tool_name", ""))
    params = entree.get("tool_input") or {}
    commande = str(params.get("command", "")) if outil == "Bash" else ""

    probleme = ""
    if outil == "Bash":
        probleme = _probleme_commande(commande, racine, config)
    elif outil in OUTILS_FICHIER and params.get(OUTILS_FICHIER[outil]):
        chemin = lib.resoudre(str(params[OUTILS_FICHIER[outil]]), racine)
        probleme = _probleme_chemin(chemin, racine, config)
        if probleme and outil == "Read":
            return "ask", f"DONNÉE PRIVÉE. Fichier : {chemin}. Destinataire : Anthropic (le modèle). " \
                          "Valider cet envoi, pour cette fois seulement ?", True
    if probleme:
        return "deny", probleme, False
    if REQUETE_MCP.search(outil) or ACCES_DISTANT.search(commande):
        cible = commande or f"{outil} {json.dumps(params, ensure_ascii=False)}"
        return config["donnees"]["acces_base"], \
            f"ACCÈS À UNE BASE OU UN SERVEUR. Action : {cible[:300]}. Le résultat part chez Anthropic (le modèle). " \
            "Valider cet envoi, pour cette fois seulement ?", True
    externe = ENVOI.search(commande) or outil in {"WebFetch", "WebSearch"} or outil.startswith("mcp__")
    if externe and session_exposee(str(entree.get("session_id", ""))):
        cible = commande or f"{outil} {json.dumps(params, ensure_ascii=False)}"
        return "ask", "une donnée privée a été lue dans cette session et cette action envoie du contenu à " \
                      f"l'extérieur : {cible[:300]}. Valider cet envoi ?", False
    return "", "", False


def main() -> None:
    entree = lib.lire_entree(strict=True)
    decision, motif, expose = evaluer(entree)
    if "--journal" in sys.argv:
        if expose:
            params = entree.get("tool_input") or {}
            cible = params.get("file_path") or params.get("command") or "requête"
            with journal().open("a", encoding="utf-8") as f:
                f.write(json.dumps({"date": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "outil": entree.get("tool_name"),
                                    "session": str(entree.get("session_id", "")), "cible": str(cible)[:300],
                                    "projet": str(lib.racine_projet(entree))}, ensure_ascii=False) + "\n")
    elif decision:
        lib.refuser(motif, decision)


if __name__ == "__main__":
    lib.proteger(main)
