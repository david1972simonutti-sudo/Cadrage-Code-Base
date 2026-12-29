#!/usr/bin/env python3
"""Hooks SessionStart et SubagentStart — donne le cadre à Claude et à chaque persona.

Un plugin ne peut pas livrer de CLAUDE.md : le cadre (dossier cadre/) est donc injecté ici, au même
endroit pour la conversation principale et pour les sous-agents.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadrage_lib as lib  # noqa: E402

CADRE = Path(__file__).resolve().parent.parent / "cadre"
COMMUNES = ["socle", "donnees", "qualite"]
LIMITE = 9500  # Claude Code remplace au-delà de 10 000 caractères le texte par un aperçu


def regles(config: Dict[str, Any]) -> List[str]:
    blocs = []
    for nom in COMMUNES + [n for n in config["regles"] if n not in COMMUNES]:
        fichier = CADRE / f"{lib.nom_sur(nom)}.md"
        blocs.append(fichier.read_text(encoding="utf-8").strip() if fichier.is_file()
                     else f"ATTENTION : règle « {nom} » inconnue dans .claude/cadrage.json. Préviens l'utilisateur.")
    return blocs


def memoire(racine: Path, config: Dict[str, Any]) -> List[str]:
    dossier = racine / config["memoire"]["dossier"]
    noms = sorted(f.name for f in dossier.glob("*.md"))
    lignes = []
    if noms:
        lignes.append(f"Mémoire du projet dans {config['memoire']['dossier']}/ : {', '.join(noms)}. "
                      "La lire avant toute proposition.")
    if "todo.md" in noms:
        lignes.append("Extrait de todo.md :\n" + (dossier / "todo.md").read_text(encoding="utf-8")[:1200])
    return lignes


def fichiers_effaces(racine: Path, config: Dict[str, Any]) -> List[str]:
    """Fichiers de cadrage supprimés par un autre outil qui pousse sur le même dépôt (Lovable, bot…)."""
    auteurs = [a.lower() for a in config["memoire"]["auteurs_surveilles"]]
    if not auteurs:
        return []

    def git(*args: str) -> "subprocess.CompletedProcess[str]":
        return subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=racine,
                              capture_output=True, text=True, timeout=8)

    alertes, vus, commit, auteur = [], set(), "", ""
    journal = git("log", "-n200", "--diff-filter=D", "--name-only", "--pretty=format:@@%h|%an",
                  "--", *config["memoire"]["chemins"]).stdout
    for ligne in journal.splitlines():
        if ligne.startswith("@@"):
            commit, _, auteur = ligne[2:].partition("|")
        elif ligne and ligne not in vus:
            vus.add(ligne)
            if any(a in auteur.lower() for a in auteurs) and git("cat-file", "-e", f"HEAD:{ligne}").returncode:
                alertes.append(f"ATTENTION : {ligne} a été supprimé par {auteur} ({commit}). Préviens l'utilisateur. "
                               f"Restauration : git checkout {commit}^ -- '{ligne}'")
    return alertes


def main() -> None:
    entree = lib.lire_entree()
    racine = lib.racine_projet(entree)
    config, cadre = lib.charger_config(racine)
    evenement = entree.get("hook_event_name") or "SessionStart"
    blocs = regles(config)
    if evenement == "SubagentStart":
        blocs.append(f"Ton rôle ici : {entree.get('agent_type') or 'sous-agent'}. Annonce-le par la ligne « Rôle : … ».")
    else:
        if config["role"]:
            blocs.append(f"Rôle par défaut dans ce projet : {config['role']}.")
        if not cadre:
            blocs.append("Ce projet n'a pas de .claude/cadrage.json : la porte qualité est inactive. Avant d'y écrire "
                         "du code durable, propose /cadrage:demarrer-projet.")
        blocs += fichiers_effaces(racine, config) + memoire(racine, config)
    lib.contexte(evenement, "\n\n".join(blocs)[:LIMITE])


if __name__ == "__main__":
    main()
