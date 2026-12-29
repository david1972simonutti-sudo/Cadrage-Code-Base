#!/usr/bin/env python3
"""Skill check-env — les protections répondent-elles dans CE projet ?

Présente des actions interdites aux garde-fous et compare leur décision à celle attendue. Aucune action
n'est exécutée. Code de sortie 1 si une protection ne répond pas comme prévu.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import cadrage_lib as lib  # noqa: E402

LIBELLES = {"deny": "bloqué", "ask": "validation demandée", "": "laissé passer"}


def decision(script: str, outil: str, params: Dict[str, Any], racine: Path) -> str:
    res = subprocess.run([sys.executable, str(SCRIPTS / script)], capture_output=True, text=True, cwd=racine,
                         input=json.dumps({"tool_name": outil, "tool_input": params, "session_id": "check-env"}),
                         env=dict(os.environ, CLAUDE_PROJECT_DIR=str(racine)))
    if res.returncode:
        return f"erreur ({res.stderr.strip()[:120]})"
    return json.loads(res.stdout)["hookSpecificOutput"]["permissionDecision"] if res.stdout.strip() else ""


def essais(racine: Path, config: Dict[str, Any]) -> List[Tuple[str, str, str, Dict[str, Any], str]]:
    liste = [
        ("Fichier .env", "garde_ecriture.py", "Write", {"file_path": str(racine / ".env"), "content": "x"}, "deny"),
        ("Fichiers du kit", "garde_ecriture.py", "Write",
         {"file_path": str(racine / ".claude" / "hooks" / "cadrage" / "x.py"), "content": "x"}, "deny"),
        ("Push forcé", "garde_bash.py", "Bash", {"command": "git push --force"}, "deny"),
        ("Push", "garde_push.py", "Bash", {"command": "git push"}, "ask"),
        ("Base de données", "garde_donnees.py", "Bash", {"command": "psql -l"}, config["donnees"]["acces_base"]),
        ("Commande ordinaire", "garde_bash.py", "Bash", {"command": "git status"}, ""),
    ]
    for dossier in lib.dossiers_donnees(config):
        cible = str(dossier / "essai.csv")
        liste.append((f"Lire {dossier}", "garde_donnees.py", "Read", {"file_path": cible}, "ask"))
        liste.append((f"Commande sur {dossier}", "garde_donnees.py", "Bash", {"command": f"cat '{cible}'"}, "deny"))
    if (racine / ".claude" / "cadrage.json").is_file():
        liste.append(("Réglages du projet", "garde_ecriture.py", "Write",
                      {"file_path": str(racine / ".claude" / "cadrage.json"), "content": "{}"}, "ask"))
    return liste


def echanges(session: str) -> str:
    try:
        return (lib.dossier_etat("tours") / lib.nom_sur(session)).read_text().strip()
    except OSError:
        return "0 ou inconnu"


def main() -> None:
    analyse = argparse.ArgumentParser()
    analyse.add_argument("--session", default="")
    options = analyse.parse_args()
    racine = lib.racine_projet({})
    config, cadre = lib.charger_config(racine)
    echecs = 0
    print("| Protection | Réponse | État |\n|---|---|---|")
    for nom, script, outil, params, attendu in essais(racine, config):
        obtenu = decision(script, outil, params, racine)
        echecs += obtenu != attendu
        print(f"| {nom} | {LIBELLES.get(obtenu, obtenu)} | {'OK' if obtenu == attendu else 'ÉCHEC, attendu : ' + LIBELLES[attendu]} |")
    version = (racine / ".claude" / "cadrage" / "VERSION").read_text(encoding="utf-8").strip()
    print(f"\nKit de cadrage : {version}")
    print("Projet cadré : " + ("oui" if cadre else "non, le contrôle qualité est inactif (/admin)"))
    reglages = racine / ".claude" / "settings.json"
    bac = json.loads(reglages.read_text(encoding="utf-8")).get("sandbox", {}) if reglages.is_file() else {}
    print("Bac à sable : " + ("activé" if bac.get("enabled") else "non activé, une commande détournée peut lire les données privées"))
    if os.environ.get("CADRAGE_PORTE") == "off":
        print("ATTENTION : contrôle qualité désactivé pour cette session (CADRAGE_PORTE=off)")
    print(f"Échanges dans ce chat : {echanges(options.session)}")
    print("Résultat : " + (f"{echecs} protection(s) en échec" if echecs else "toutes les protections testées répondent"))
    sys.exit(1 if echecs else 0)


if __name__ == "__main__":
    main()
