"""Bibliothèque commune des hooks du plugin « cadrage ».

Contraintes : Python 3.9+ (celui des Command Line Tools d'Apple), bibliothèque
standard uniquement, aucune dépendance à installer.
"""
from __future__ import annotations

import copy
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Configuration par défaut. Un projet la surcharge dans .claude/cadrage.json
# (fusion profonde : on ne réécrit que les clés présentes dans le projet).
# ---------------------------------------------------------------------------
CONFIG_PAR_DEFAUT: Dict[str, Any] = {
    "donnees": {
        # Dossiers de vraies données : jamais lus ni écrits par Claude.
        "dossiers": ["~/Donnees-Outils"],
        # Extensions refusées partout sauf dans les dossiers de fausses données.
        "extensions_sensibles": [
            ".xlsx", ".xls", ".xlsm", ".numbers", ".msg", ".eml", ".pst",
            ".mbox", ".vcf", ".sqlite", ".db",
        ],
        "dossiers_factices": ["fixtures/**", "tests/fixtures/**", "**/__fixtures__/**"],
    },
    "sources": ["src/**/*.ts", "src/**/*.tsx", "src-tauri/src/**/*.rs"],
    "tests": [
        "**/*.test.ts", "**/*.test.tsx", "**/*.spec.ts", "**/*.spec.tsx",
        "tests/**/*", "src-tauri/tests/**/*.rs",
    ],
    "sans_test_requis": ["**/*.d.ts", "src/main.tsx", "src/vite-env.d.ts", "src-tauri/src/main.rs"],
    "chemins_proteges": [],
    "config_verrouillee": [
        ".claude/cadrage.json", ".claude/settings.json", ".claude/settings.local.json",
        "vitest.config.*", "vite.config.*", ".github/workflows/*",
    ],
    "verifications_fichier": {},
    "commandes_porte": [],
    "couverture": {
        "lcov": ["coverage/lcov.info"],
        "exclure": [],
        "seuil_modifie_lignes": 100,
        "seuil_modifie_branches": 100,
        "seuil_global_lignes": 80,
        "seuil_global_branches": 80,
    },
    "interdire_reseau": False,
    "branche_base": None,
    "delai_commande_s": 300,
}


def fusion_profonde(base: Dict[str, Any], ajout: Dict[str, Any]) -> Dict[str, Any]:
    """Fusionne `ajout` dans une copie de `base` (les listes sont remplacées)."""
    resultat = copy.deepcopy(base)
    for cle, valeur in ajout.items():
        if isinstance(valeur, dict) and isinstance(resultat.get(cle), dict):
            resultat[cle] = fusion_profonde(resultat[cle], valeur)
        else:
            resultat[cle] = copy.deepcopy(valeur)
    return resultat


def lire_entree() -> Dict[str, Any]:
    """Lit le JSON que Claude Code envoie au hook sur stdin."""
    try:
        brut = sys.stdin.read()
        return json.loads(brut) if brut.strip() else {}
    except (ValueError, OSError):
        return {}


def racine_projet(entree: Dict[str, Any]) -> Path:
    racine = os.environ.get("CLAUDE_PROJECT_DIR") or entree.get("cwd") or os.getcwd()
    return Path(racine).resolve()


def charger_config(racine: Path) -> Tuple[Dict[str, Any], bool]:
    """Renvoie (config, projet_cadre). projet_cadre = .claude/cadrage.json existe."""
    chemin = racine / ".claude" / "cadrage.json"
    if not chemin.is_file():
        return copy.deepcopy(CONFIG_PAR_DEFAUT), False
    try:
        donnees = json.loads(chemin.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        # Config illisible : on applique les défauts (plus stricts) et on le signale.
        sys.stderr.write("[cadrage] .claude/cadrage.json illisible : valeurs par défaut appliquées\n")
        return copy.deepcopy(CONFIG_PAR_DEFAUT), True
    return fusion_profonde(CONFIG_PAR_DEFAUT, donnees), True


def dossiers_donnees(config: Dict[str, Any]) -> List[Path]:
    """Dossiers de vraies données, absolus et résolus (liens suivis)."""
    bruts = list(config.get("donnees", {}).get("dossiers", []))
    env = os.environ.get("CADRAGE_DONNEES", "")
    bruts += [d for d in env.split(":") if d.strip()]
    resultat: List[Path] = []
    for d in bruts:
        chemin = Path(os.path.expandvars(os.path.expanduser(d)))
        try:
            resultat.append(chemin.resolve())
        except OSError:
            resultat.append(chemin.absolute())
    return resultat


# ---------------------------------------------------------------------------
# Globs façon gitignore : ** traverse les dossiers, * reste dans un segment.
# ---------------------------------------------------------------------------
_CACHE_RE: Dict[str, "re.Pattern[str]"] = {}


def _glob_vers_regex(motif: str) -> "re.Pattern[str]":
    if motif in _CACHE_RE:
        return _CACHE_RE[motif]
    i, n, morceaux = 0, len(motif), []
    while i < n:
        c = motif[i]
        if motif.startswith("**/", i):
            morceaux.append("(?:.*/)?")
            i += 3
        elif motif.startswith("**", i):
            morceaux.append(".*")
            i += 2
        elif c == "*":
            morceaux.append("[^/]*")
            i += 1
        elif c == "?":
            morceaux.append("[^/]")
            i += 1
        elif c == "{":
            fin = motif.find("}", i)
            if fin == -1:
                morceaux.append(re.escape(c))
                i += 1
            else:
                options = motif[i + 1:fin].split(",")
                morceaux.append("(?:" + "|".join(re.escape(o) for o in options) + ")")
                i = fin + 1
        else:
            morceaux.append(re.escape(c))
            i += 1
    regex = re.compile("^" + "".join(morceaux) + "$")
    _CACHE_RE[motif] = regex
    return regex


def correspond(chemin_relatif: str, motifs: Iterable[str]) -> bool:
    chemin = chemin_relatif.replace("\\", "/")
    while chemin.startswith("./"):
        chemin = chemin[2:]
    return any(_glob_vers_regex(m).match(chemin) for m in motifs)


def relatif(chemin: Path, racine: Path) -> Optional[str]:
    """Chemin relatif à la racine, ou None s'il est en dehors."""
    try:
        return chemin.resolve().relative_to(racine).as_posix()
    except (ValueError, OSError):
        return None


def est_sous(chemin: Path, dossier: Path) -> bool:
    try:
        chemin.relative_to(dossier)
        return True
    except ValueError:
        return False


def resoudre(chemin_brut: str, racine: Path) -> Path:
    chemin = Path(os.path.expandvars(os.path.expanduser(chemin_brut)))
    if not chemin.is_absolute():
        chemin = racine / chemin
    try:
        return chemin.resolve()
    except OSError:
        return chemin.absolute()


# ---------------------------------------------------------------------------
# Réponses aux hooks
# ---------------------------------------------------------------------------
def refuser(motif: str) -> None:
    """PreToolUse : refuse l'appel d'outil ; Claude reçoit le motif."""
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "[cadrage] " + motif,
        }
    }, ensure_ascii=False))
    sys.exit(0)


def bloquer_arret(motif: str) -> None:
    """Stop : empêche Claude de terminer ; il reçoit le motif et continue."""
    print(json.dumps({"decision": "block", "reason": "[cadrage] " + motif}, ensure_ascii=False))
    sys.exit(0)
