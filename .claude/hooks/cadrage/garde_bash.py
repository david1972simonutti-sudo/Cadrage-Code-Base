#!/usr/bin/env python3
"""Hook PreToolUse(Bash) — commandes dangereuses ou qui contournent le cadrage.

Refuse (Claude reçoit le motif et doit demander à l'utilisateur) :
- suppressions massives (rm -rf sur /, ~, $HOME, *, ., ..) ;
- réécriture d'historique distant (git push --force) et pertes de travail local
  (git reset --hard, git clean -f, git checkout -- .) ;
- contournement des contrôles (git commit --no-verify) ;
- exécution d'un script téléchargé (curl/wget … | sh) ;
- élévation de privilèges (sudo), chmod 777, effacement de disque ;
- lecture des secrets : trousseau macOS, ~/.ssh, ~/.aws, fichiers .env.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadrage_lib as lib  # noqa: E402

CIBLES_RM = r"(?:/|~|~/|\$HOME|\$\{HOME\}|\*|\.|\.\.|/\*|~/\*)"

ECRITURE = r"(?:>|\btee\b|\bsed\b[^;&|\n]*\s-i|\b(?:cp|mv|rm|ln|truncate)\b)"

REGLES: List[Tuple[str, str]] = [
    (r"\brm\s+(?:-[a-zA-Z]*[rR][a-zA-Z]*f[a-zA-Z]*|-[a-zA-Z]*f[a-zA-Z]*[rR][a-zA-Z]*|-[rR]\s+-f|-f\s+-[rR]|--recursive\s+--force|--force\s+--recursive)\s+(?:--\s+)?" + CIBLES_RM + r"(?:\s|$|;|&|\|)",
     "suppression récursive d'un dossier racine, du dossier personnel ou du projet entier"),
    (r"\bgit\b[^;&|\n]*\bpush\b[^;&|\n]*(?:\s--force(?!-with-lease)\b|\s-f\b|\s\+\S+)",
     "git push --force réécrit l'historique distant"),
    (r"\bgit\s+reset\s+[^;&|]*--hard\b", "git reset --hard efface le travail non commité"),
    (r"\bgit\s+clean\s+[^;&|]*-[a-zA-Z]*f", "git clean -f supprime des fichiers non suivis"),
    (r"\bgit\s+checkout\s+(?:--\s+)?\.(?:\s|$)", "git checkout . efface les modifications locales"),
    (r"\bgit\s+restore\s+(?:--\S+\s+)*\.(?:\s|$)", "git restore . efface les modifications locales"),
    (r"\bgit\s+(?:commit|push|merge|rebase)\b[^;&|]*--no-verify\b", "--no-verify contourne les contrôles git"),
    (r"\b(?:curl|wget)\b[^;&]*\|\s*(?:sudo\s+)?(?:ba|z|k|fi)?sh\b", "exécution directe d'un script téléchargé"),
    (r"(?:^|[;&|]\s*|\s)sudo\s", "sudo : élévation de privilèges"),
    (r"\bchmod\s+(?:-R\s+)?0?777\b", "chmod 777 ouvre les droits à tout le monde"),
    (r"\b(?:dd\s+if=|mkfs\b|diskutil\s+(?:erase|reformat|partition))", "commande d'effacement de disque"),
    (r"\bsecurity\s+(?:find-generic-password|find-internet-password|dump-keychain|export)\b",
     "lecture du trousseau macOS"),
    (r"(?:~|\$HOME|\$\{HOME\}|/Users/[^/\s]+)/\.(?:ssh|aws|gnupg|config/gh)\b", "lecture de clés ou d'identifiants"),
    (r"(?:^|[\s'\"=/<])\.env(?:\.(?!example\b|exemple\b|sample\b)[\w.-]+)?(?=$|[\s'\";|&)])",
     "lecture d'un fichier .env (secrets)"),
    (r"\bCADRAGE_PORTE\s*=", "désactivation de la porte qualité, réservée à l'utilisateur"),
]
KIT = r"\.claude/(?:(?:hooks/|rules/)?cadrage/|\.etat)"
# Partout sauf dans le dépôt du kit. Copier un modèle DEPUIS .claude/cadrage/ reste permis.
REGLES_KIT: List[Tuple[str, str]] = [
    (r"(?:>|\btee\b|\bsed\b[^;&|\n]*\s-i|\b(?:mv|rm|ln|truncate)\b)[^;&|\n]*" + KIT, "modification des fichiers du kit de cadrage"),
    (r"\bcp\b[^;&|\n]*\s\S*" + KIT + r"\S*\s*(?:$|[;&|\n])", "modification des fichiers du kit de cadrage"),
]
# Seulement dans un projet déjà cadré : au démarrage, Claude doit pouvoir créer ces fichiers.
REGLES_PROJET_CADRE: List[Tuple[str, str]] = [
    (ECRITURE + r"[^;&|\n]*\.claude/(?:cadrage\.json|settings(?:\.local)?\.json)",
     "modification des réglages de cadrage"),
]


def probleme(commande: str, cadre: bool = False, depot_du_kit: bool = False) -> str:
    for motif, raison in REGLES + ([] if depot_du_kit else REGLES_KIT) + (REGLES_PROJET_CADRE if cadre else []):
        if re.search(motif, commande, flags=re.IGNORECASE):  # macOS confond .env et .ENV
            return raison
    return ""


def main() -> None:
    entree = lib.lire_entree(strict=True)
    if entree.get("tool_name") != "Bash":
        sys.exit(0)
    commande = str((entree.get("tool_input") or {}).get("command", ""))
    racine = lib.racine_projet(entree)
    raison = probleme(commande, lib.charger_config(racine)[1], lib.est_depot_du_kit(racine))
    if raison:
        lib.refuser(
            f"commande refusée ({raison}). Si elle est vraiment nécessaire, explique "
            "pourquoi à l'utilisateur et laisse-le la lancer lui-même."
        )
    sys.exit(0)


if __name__ == "__main__":
    lib.proteger(main)
