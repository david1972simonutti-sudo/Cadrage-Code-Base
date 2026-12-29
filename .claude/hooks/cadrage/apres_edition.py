#!/usr/bin/env python3
"""Hook PostToolUse(Write|Edit|MultiEdit) — contrôle rapide du fichier modifié.

`verifications_fichier` associe un glob à une commande, par exemple :
    {"src/**/*.{ts,tsx}": "npx eslint --max-warnings=0 {fichier}"}
Si la commande échoue, sa sortie est renvoyée à Claude (code 2) pour qu'il
corrige tout de suite. Le contrôle complet (types, tests, couverture) est fait
par la porte qualité au moment où Claude veut terminer.
"""
from __future__ import annotations

import shlex
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadrage_lib as lib  # noqa: E402

LIGNES_MAX = 40


def main() -> None:
    entree = lib.lire_entree()
    params = entree.get("tool_input") or {}
    brut = params.get("file_path")
    if not brut:
        sys.exit(0)
    racine = lib.racine_projet(entree)
    config, cadre = lib.charger_config(racine)
    if not cadre:
        sys.exit(0)
    chemin = lib.resoudre(str(brut), racine)
    rel = lib.relatif(chemin, racine)
    if rel is None or not chemin.exists():
        sys.exit(0)

    for motif, commande in (config.get("verifications_fichier") or {}).items():
        if not lib.correspond(rel, [motif]):
            continue
        ligne = commande.replace("{fichier}", shlex.quote(rel))
        try:
            res = subprocess.run(ligne, shell=True, cwd=racine, capture_output=True, text=True, timeout=90)
        except subprocess.TimeoutExpired:
            sys.stderr.write(f"[cadrage] contrôle de {rel} trop long (>90 s) : `{ligne}`\n")
            sys.exit(2)
        if res.returncode == 127:  # outil absent : on ne bloque pas l'édition
            sys.stderr.write(f"[cadrage] outil introuvable pour `{ligne}` (installe les dépendances)\n")
            sys.exit(0)
        if res.returncode != 0:
            sortie = (res.stdout + res.stderr).strip().splitlines()[-LIGNES_MAX:]
            sys.stderr.write(f"[cadrage] `{ligne}` a échoué sur {rel}. Corrige avant de continuer :\n")
            sys.stderr.write("\n".join(sortie) + "\n")
            sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
