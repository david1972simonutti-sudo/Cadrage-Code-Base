#!/usr/bin/env python3
"""Hook Stop — compte les échanges de ce chat et prévient l'utilisateur aux seuils réglés."""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadrage_lib as lib  # noqa: E402


def main() -> None:
    entree = lib.lire_entree()
    if entree.get("stop_hook_active"):
        return
    config, _ = lib.charger_config(lib.racine_projet(entree))
    fichier = lib.dossier_etat("tours") / lib.nom_sur(str(entree.get("session_id", "")))
    try:
        n = int(fichier.read_text()) + 1
    except (OSError, ValueError):
        n = 1
    fichier.write_text(str(n))
    if n == 1:  # nouveau chat : on oublie les compteurs de plus de 30 jours
        for vieux in fichier.parent.iterdir():
            if time.time() - vieux.stat().st_mtime > 30 * 86400:
                vieux.unlink()
    if n in config["compteur"]["seuils"]:
        lib.avertir(f"{n} échanges dans ce chat, le risque de dérive augmente : "
                    "lance /cadrage:check-env, ou /cadrage:session-close puis un nouveau chat.")


if __name__ == "__main__":
    main()
