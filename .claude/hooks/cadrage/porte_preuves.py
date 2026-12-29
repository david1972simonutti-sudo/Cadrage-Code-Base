#!/usr/bin/env python3
"""Hooks Stop et SubagentStop — les fichiers cités dans la réponse existent-ils ?

Bloque une fois : Claude corrige sa citation ou dit que le fichier n'existe pas. S'il maintient sa
réponse, elle passe et l'utilisateur est averti. Le contrôle porte sur l'existence du fichier et de la
ligne, pas sur le sens de ce qui en est dit.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import List
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadrage_lib as lib  # noqa: E402

CHEMIN = re.compile(r"^(?:\./)?(?:[\w@.()\[\]-]+/)+[\w@.()\[\]-]*\.[A-Za-z]\w{0,9}(?::(\d+)(?:-\d+)?)?$")
# Ligne qui parle justement d'un fichier absent, supprimé ou à venir : rien à vérifier.
ABSENT = re.compile(r"(?i)n'existe|inexistant|introuvable|absent|manqu|supprim|à créer|a créer|créer|crée|ajouter|"
                    r"propos|futur|renomm|ancien|par exemple|exemple|doesn't exist|missing|deleted")


def citations(message: str) -> List[str]:
    trouvees, code = [], False
    for ligne in message.splitlines():
        if ligne.lstrip().startswith("```"):
            code = not code
            continue
        if code or ABSENT.search(ligne):
            continue
        for brut in re.findall(r"`([^`\s]+)`", ligne) + re.findall(r"\]\(\s*<?([^)\s>]+)", ligne):
            cible = unquote(brut).split("#")[0]
            if "://" not in cible and CHEMIN.match(cible) and cible not in trouvees:
                trouvees.append(cible)
    return trouvees


def inexistantes(racine: Path, cibles: List[str]) -> List[str]:
    connus = None
    problemes = []
    for cible in cibles:
        nom, _, reste = cible.partition(":")
        nom = nom[2:] if nom.startswith("./") else nom
        fichier = racine / nom
        if not fichier.exists():
            if connus is None:
                connus = subprocess.run(
                    ["git", "-c", "core.quotePath=false", "ls-files", "--cached", "--others", "--exclude-standard"],
                    cwd=racine, capture_output=True, text=True, timeout=10).stdout.splitlines()
            # Un chemin abrégé reste valable s'il désigne la fin d'un fichier réel.
            candidats = [c for c in connus if c.endswith("/" + nom)]
            if not candidats:
                problemes.append(f"- {cible} : ce fichier n'existe pas dans le projet")
                continue
            fichier = racine / candidats[0]
        if reste and fichier.is_file():
            total = len(fichier.read_text(encoding="utf-8", errors="replace").splitlines())
            if int(reste.split("-")[0]) > total:
                problemes.append(f"- {cible} : le fichier n'a que {total} lignes")
    return problemes


def main() -> None:
    entree = lib.lire_entree()
    message = str(entree.get("last_assistant_message") or "")
    racine = lib.racine_projet(entree)
    config, _ = lib.charger_config(racine)
    problemes = inexistantes(racine, citations(message)) if config["preuves"]["verifier_fichiers_cites"] else []
    if problemes and not entree.get("stop_hook_active"):
        lib.bloquer_arret("ta réponse cite des fichiers ou des lignes introuvables. Vérifie la source, puis corrige, "
                          "ou dis clairement que le fichier n'existe pas :\n" + "\n".join(problemes))
    avis = []
    if problemes:
        avis.append("citation non vérifiée dans la réponse :\n" + "\n".join(problemes))
    persona = str(entree.get("agent_type") or "")
    if entree.get("hook_event_name") == "SubagentStop" and message and persona \
            and persona not in config["agents_sans_porte"] and not re.search(r"(?im)^\W*rôle\W", message):
        avis.append(f"le persona « {persona} » n'a pas annoncé son rôle.")
    if avis:
        lib.avertir("\n".join(avis))


if __name__ == "__main__":
    main()
