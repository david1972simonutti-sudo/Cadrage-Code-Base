#!/usr/bin/env python3
"""Copie le kit de cadrage dans le .claude/ d'un projet, ou le met à jour (lancé par cadrage.sh).

- Un fichier du kit est remplacé seulement si le projet ne l'a pas modifié. Sinon il est gardé et signalé.
- Un fichier retiré du kit est retiré du projet, à la même condition.
- Les fichiers du projet (cadrage.json, mémoire, personae, CLAUDE.md, autres skills) ne sont jamais touchés.
- .claude/settings.json est complété : les réglages du projet restent, les hooks du kit sont remis à jour.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

DOSSIERS = [".claude/rules/cadrage", ".claude/cadrage", ".claude/hooks/cadrage", ".claude/skills", ".claude/agents"]
FICHIERS = [".claude/.gitignore"]
MANIFESTE = ".claude/cadrage/manifeste.json"
ANCIEN_KIT = "outils/kit-session.json"
MODELES = ".claude/cadrage/modeles/commun"
HOOKS_DU_KIT = (".claude/hooks/cadrage/", ".claude/hooks/kit/")


def empreinte(fichier: Path) -> Optional[str]:
    return hashlib.sha256(fichier.read_bytes()).hexdigest() if fichier.is_file() else None


def lire(fichier: Path) -> Dict[str, Any]:
    if not fichier.is_file():
        return {}
    contenu = json.loads(fichier.read_text(encoding="utf-8"))
    if not isinstance(contenu, dict):
        raise ValueError("un objet JSON est attendu")
    return contenu


def ecrire(fichier: Path, contenu: Dict[str, Any]) -> None:
    fichier.parent.mkdir(parents=True, exist_ok=True)
    fichier.write_text(json.dumps(contenu, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def fichiers_du_kit(source: Path) -> List[str]:
    liste = list(FICHIERS)
    for dossier in DOSSIERS:
        liste += [f.relative_to(source).as_posix() for f in (source / dossier).rglob("*")
                  if f.is_file() and "__pycache__" not in f.parts and f.name != ".DS_Store"]
    return sorted(f for f in liste if f != MANIFESTE)


def fusionner_reglages(actuels: Dict[str, Any], kit: Dict[str, Any]) -> Dict[str, Any]:
    """Ajoute les permissions et les hooks du kit sans retirer ceux du projet."""
    fusion = json.loads(json.dumps(actuels))
    fusion.setdefault("$schema", kit["$schema"])
    permissions = fusion.setdefault("permissions", {})
    for genre, regles in kit["permissions"].items():
        liste = permissions.setdefault(genre, [])
        liste += [r for r in regles if r not in liste]
    hooks = fusion.setdefault("hooks", {})
    for evenement in list(hooks):
        gardes = []
        for groupe in hooks[evenement]:
            restants = [h for h in groupe.get("hooks", []) if not any(k in h.get("command", "") for k in HOOKS_DU_KIT)]
            if restants:
                gardes.append(dict(groupe, hooks=restants))
        hooks[evenement] = gardes
    for evenement, groupes in kit["hooks"].items():
        hooks[evenement] = groupes + hooks.get(evenement, [])
    fusion["hooks"] = {e: g for e, g in hooks.items() if g}
    return fusion


def retirer(cible: Path, rel: str) -> None:
    (cible / rel).unlink()
    dossier = (cible / rel).parent
    while dossier != cible / ".claude" and not any(f for f in dossier.iterdir() if f.name != "__pycache__"):
        shutil.rmtree(dossier)
        dossier = dossier.parent


def installer(source: Path, cible: Path) -> int:
    if cible in (Path.home().resolve(), Path("/")):
        print("Place-toi d'abord dans le dossier du projet (ici, tu es dans ton dossier personnel).", file=sys.stderr)
        return 1
    if (cible / "cadrage.sh").is_file():
        print("Ce dossier est le dépôt du kit lui-même. Place-toi dans le dossier du projet.", file=sys.stderr)
        return 1
    reglages = cible / ".claude" / "settings.json"
    try:  # tout lire avant d'écrire quoi que ce soit
        actuels = lire(reglages)
        connus: Dict[str, List[str]] = {f: [h] for f, h in lire(cible / MANIFESTE).get("fichiers", {}).items()}
        fusion = fusionner_reglages(actuels, lire(source / ".claude" / "settings.json"))
    except (ValueError, AttributeError, TypeError) as e:
        print(f"Réglages illisibles dans {cible / '.claude'} : {e}. Rien n'a été modifié.", file=sys.stderr)
        return 1
    mise_a_jour = (cible / MANIFESTE).is_file()
    ancien_kit = lire(source / ANCIEN_KIT)
    for f, empreintes in ancien_kit.items():
        connus.setdefault(f, []).extend(empreintes)

    manifeste, gardes = {}, []
    for rel in fichiers_du_kit(source):
        voulu, present = empreinte(source / rel), empreinte(cible / rel)
        if present is None or present == voulu or present in connus.get(rel, []):
            (cible / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source / rel, cible / rel)
            manifeste[rel] = voulu
        else:
            gardes.append(rel)
            if mise_a_jour and rel in connus:
                manifeste[rel] = connus[rel][0]
    for rel, empreintes in connus.items():
        if rel not in manifeste and rel not in gardes and (cible / rel).is_file():
            if empreinte(cible / rel) in empreintes:
                retirer(cible, rel)
            else:
                gardes.append(rel)

    if fusion != actuels:
        if reglages.is_file():
            (cible / ".claude" / ".etat").mkdir(exist_ok=True)
            shutil.copy2(reglages, cible / ".claude" / ".etat" / "settings.avant.json")
        ecrire(reglages, fusion)
    for modele in sorted((source / MODELES / "memory").glob("*.md")):
        destination = cible / ".claude" / "memory" / modele.name
        if not destination.exists():
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(modele, destination)
    version = (source / ".claude" / "cadrage" / "VERSION").read_text(encoding="utf-8").strip()
    ecrire(cible / MANIFESTE, {"version": version, "fichiers": manifeste})

    print(f"Kit de cadrage {version} {'mis à jour' if mise_a_jour else 'installé'} dans {cible / '.claude'}")
    if gardes:
        print("\nModifiés dans ce projet, donc gardés tels quels (supprime-les puis relance pour avoir ceux du kit) :")
        print("\n".join(f"  - {g}" for g in gardes))
    if not (cible / ".claude" / "cadrage.json").is_file():
        print("\nOuvre maintenant Claude ici :  claude\nChoisis « Yes, I trust this folder », puis tape :  /admin")
    return 0


if __name__ == "__main__":
    sys.exit(installer(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()))
