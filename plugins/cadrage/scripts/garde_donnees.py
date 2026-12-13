#!/usr/bin/env python3
"""Hook PreToolUse — cloisonnement des vraies données.

Tout ce que Claude lit part chez Anthropic. Ce hook refuse donc :
  1. toute lecture/écriture/recherche dans un dossier de vraies données
     (par défaut ~/Donnees-Outils, voir donnees.dossiers) ;
  2. tout fichier à extension sensible (.xlsx, .msg…) hors des dossiers de
     fausses données (fixtures/…) ;
  3. toute commande shell qui vise l'un ou l'autre.

Il s'applique même dans un projet sans .claude/cadrage.json (valeurs par défaut).
Limite connue : une commande qui construit le chemin dynamiquement
(variable, base64…) peut passer. Le hook réduit le risque, il ne l'annule pas.
"""
from __future__ import annotations

import re
import shlex
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadrage_lib as lib  # noqa: E402

OUTILS_FICHIER = {
    "Read": "file_path", "Write": "file_path", "Edit": "file_path",
    "MultiEdit": "file_path", "NotebookEdit": "notebook_path",
    "Grep": "path", "Glob": "path",
}

MESSAGE_DONNEES = (
    "accès refusé à « {chemin} » : c'est un dossier de vraies données. Tout ce que "
    "tu lis part chez Anthropic, donc tu ne dois jamais voir de vraies données. "
    "Travaille avec des fausses données dans fixtures/ ; si tu as besoin de la "
    "structure d'un fichier, demande à l'utilisateur de la décrire."
)
MESSAGE_EXTENSION = (
    "accès refusé à « {chemin} » : extension sensible ({ext}) hors d'un dossier de "
    "fausses données ({factices}). Si c'est un fichier factice, place-le dans fixtures/."
)


def _probleme_chemin(chemin: Path, racine: Path, config: Dict[str, Any]) -> str:
    for dossier in lib.dossiers_donnees(config):
        if chemin == dossier or lib.est_sous(chemin, dossier):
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
        maison = Path.home()
        if lib.est_sous(dossier, maison):
            suite = dossier.relative_to(maison).as_posix()
            formes |= {"~/" + suite, "$HOME/" + suite, "${HOME}/" + suite}
        for forme in formes:
            if re.search(re.escape(forme) + r"(?:/|\b|$)", commande):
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


def main() -> None:
    entree = lib.lire_entree()
    racine = lib.racine_projet(entree)
    config, _ = lib.charger_config(racine)
    outil = entree.get("tool_name", "")
    params = entree.get("tool_input") or {}

    if outil == "Bash":
        probleme = _probleme_commande(str(params.get("command", "")), racine, config)
    elif outil in OUTILS_FICHIER:
        brut = params.get(OUTILS_FICHIER[outil])
        probleme = _probleme_chemin(lib.resoudre(str(brut), racine), racine, config) if brut else ""
    else:
        probleme = ""

    if probleme:
        lib.refuser(probleme)
    sys.exit(0)


if __name__ == "__main__":
    main()
