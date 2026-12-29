#!/usr/bin/env python3
"""Hook UserPromptSubmit — ajoute les rappels du projet dont un mot-clé figure dans la demande."""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadrage_lib as lib  # noqa: E402


def main() -> None:
    entree = lib.lire_entree()
    demande = str(entree.get("prompt", "")).lower()
    config, _ = lib.charger_config(lib.racine_projet(entree))
    actifs = [f"- {r['nom']} : {r['message']}" for r in config["rappels"]
              if any(re.search(rf"(?<!\w){re.escape(m.lower())}(?!\w)", demande) for m in r["mots"])]
    if actifs:
        lib.contexte("UserPromptSubmit", "Rappels du projet :\n" + "\n".join(actifs))


if __name__ == "__main__":
    main()
