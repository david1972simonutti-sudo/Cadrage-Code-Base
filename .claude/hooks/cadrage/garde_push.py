#!/usr/bin/env python3
"""Hook PreToolUse(Bash, connecteurs GitHub) — aucun envoi sans accord explicite de l'utilisateur.

Repris du kit-session (push-guard.py). Limite : ne voit que le texte de la commande, pas le contenu
d'un script qu'elle lance.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadrage_lib as lib  # noqa: E402

LECTURE = re.compile(r"__(?:get|list|search|read)_\w+$|_read$|__authenticate$|__complete_authentication$")
METHODE = r"\W?(?:POST|PUT|PATCH|DELETE)"
MOTIFS = [
    r"\bgit\b[^\n;|&]*\b(?:push|send-pack)\b",
    r"push_controle|safe-push|PUSH_CONFIRM",
    r"\bgh\s+(?:pr\s+(?:merge|create)|repo\s+(?:sync|create|delete|edit)|release\s+create)\b",
    # gh api en écriture : méthode explicite, ou champs (-f, -F, --input) qui déclenchent un POST
    r"\bgh\s+api\b.*?(?:\s-X\s*=?\s*" + METHODE + r"|--method[\s=]+" + METHODE
    + r"|\s-[fF]|--field|--raw-field|--input)",
]


def main() -> None:
    entree = lib.lire_entree(strict=True)
    if entree.get("tool_name") == "Bash":
        commande = str((entree.get("tool_input") or {}).get("command", ""))
        # Une commande coupée par « \ » reste une seule commande ; les guillemets ne cachent rien.
        texte = re.sub(r"[\"']", "", commande.replace("\\\n", " "))
        if not any(re.search(m, texte, re.I | re.S) for m in MOTIFS):
            sys.exit(0)
    elif LECTURE.search(str(entree.get("tool_name", ""))):
        sys.exit(0)  # connecteur GitHub : lire est libre, toute autre action demande un accord
    lib.refuser("cette action peut envoyer vers GitHub : accord explicite requis.", "ask")


if __name__ == "__main__":
    lib.proteger(main)
