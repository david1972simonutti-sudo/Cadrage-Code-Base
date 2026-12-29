#!/usr/bin/env python3
"""Hook PreToolUse(Write|Edit|MultiEdit|NotebookEdit) — écritures interdites.

Refuse :
- toute écriture dans `chemins_proteges`, `chemins_interdits` (.env) ou hors de `chemins_autorises` ;
- toute écriture dans les fichiers du kit (`fichiers_du_kit`), sauf dans le dépôt du kit ;
- demande un accord avant de MODIFIER un fichier de `config_verrouillee` déjà existant dans un projet
  cadré (seuils, hooks, CI) ;
- les marqueurs qui retirent du code de la mesure de couverture ;
- les secrets écrits en clair (clés privées, jetons d'API, URL de base avec mot de passe).

Avec --filtre : lit des chemins sur stdin et affiche les interdits (utilisé par push_controle.sh).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadrage_lib as lib  # noqa: E402

MARQUEURS_COUVERTURE = [
    r"istanbul\s+ignore", r"c8\s+ignore", r"v8\s+ignore", r"@vitest-environment-ignore",
    r"#\[\s*coverage\s*\(\s*off\s*\)\s*\]", r"#\[\s*cfg_attr\s*\([^)]*coverage", r"tarpaulin::skip",
    r"pragma:\s*no\s*cover",
]

SECRETS = [
    (r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----", "clé privée"),
    (r"\bAKIA[0-9A-Z]{16}\b", "clé AWS"),
    (r"\bsk-ant-[A-Za-z0-9_-]{20,}", "clé API Anthropic"),
    (r"\bsk-[A-Za-z0-9]{32,}\b", "clé API"),
    (r"\bgh[pousr]_[A-Za-z0-9]{36,}\b", "jeton GitHub"),
    (r"\bxox[abprs]-[A-Za-z0-9-]{10,}", "jeton Slack"),
    (r"\bAIza[0-9A-Za-z_-]{35}\b", "clé Google"),
    (r"(?i)\b(?:api[_-]?key|secret|password|passwd|mot_de_passe|token)\s*[:=]\s*['\"]([^'\"\s]{12,})['\"]",
     "secret en clair"),
    (r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|rediss?|amqps?)://[^\s:/'\"]*:[^\s@'\"]+@[^\s'\"]+",
     "URL de service avec mot de passe"),
]
FAUX_SECRETS = re.compile(r"(?i)example|exemple|fake|factice|dummy|placeholder|changeme|xxxx|<|\$\{|process\.env|import\.meta\.env|@localhost|@127\.0\.0\.1")


def _contenus(outil: str, params: Dict[str, Any]) -> List[str]:
    if outil == "Write":
        return [str(params.get("content", ""))]
    if outil == "Edit":
        return [str(params.get("new_string", ""))]
    if outil == "MultiEdit":
        return [str(e.get("new_string", "")) for e in params.get("edits", []) or []]
    if outil == "NotebookEdit":
        return [str(params.get("new_source", ""))]
    return []


def _secret(texte: str) -> str:
    for motif, nom in SECRETS:
        for trouve in re.finditer(motif, texte):
            valeur = trouve.group(trouve.lastindex or 0)
            if not FAUX_SECRETS.search(valeur):
                return nom
    return ""


def filtrer() -> None:
    config, _ = lib.charger_config(lib.racine_projet({}))
    for rel in sys.stdin.read().splitlines():
        if rel and (lib.ecriture_interdite(rel, config) or lib.donnee_versionnee(rel, config)):
            print(rel)


def main() -> None:
    entree = lib.lire_entree(strict=True)
    outil = entree.get("tool_name", "")
    if outil not in {"Write", "Edit", "MultiEdit", "NotebookEdit"}:
        sys.exit(0)
    params = entree.get("tool_input") or {}
    brut = params.get("file_path") or params.get("notebook_path")
    if not brut:
        sys.exit(0)

    racine = lib.racine_projet(entree)
    config, cadre = lib.charger_config(racine)
    chemin = lib.resoudre(str(brut), racine)
    rel = lib.relatif(chemin, racine)

    if rel is not None:
        if lib.correspond(rel, config["fichiers_du_kit"], protection=True) and not lib.est_depot_du_kit(racine):
            lib.refuser(f"« {rel} » appartient au kit de cadrage : il se modifie dans le dépôt Cadrage-Code-Base, "
                        "puis se met à jour avec la commande du kit. Un ajout propre au projet va ailleurs dans .claude/.")
        if lib.ecriture_interdite(rel, config):
            lib.refuser(f"« {rel} » est un chemin interdit en écriture. Propose le changement à l'utilisateur.")
        if lib.correspond(rel, config.get("chemins_proteges", []), protection=True):
            lib.refuser(f"« {rel} » est un chemin protégé de ce projet : ne le modifie pas.")
    # Demandé en dernier, plus bas : un secret ou un contournement reste refusé.
    accord = rel is not None and cadre and chemin.exists() and not lib.est_depot_du_kit(racine) \
        and lib.correspond(rel, config["config_verrouillee"], protection=True)

    est_source = rel is not None and lib.correspond(rel, config.get("sources", []))
    for texte in _contenus(outil, params):
        for marqueur in MARQUEURS_COUVERTURE if est_source else []:
            if re.search(marqueur, texte, flags=re.IGNORECASE):
                lib.refuser(
                    "ce contenu retire du code de la mesure de couverture. Écris le test qui couvre "
                    "ce code au lieu de l'exclure."
                )
        nom = _secret(texte)
        if nom:
            lib.refuser(
                f"ce contenu contient un secret ({nom}). Lis-le depuis une variable d'environnement "
                "ou le trousseau, jamais en clair dans le code."
            )
    if accord:
        lib.refuser(f"« {rel} » règle les contrôles du projet (seuils, hooks, CI). Accepter cette modification ?", "ask")
    sys.exit(0)


if __name__ == "__main__":
    lib.proteger(filtrer if "--filtre" in sys.argv else main)
