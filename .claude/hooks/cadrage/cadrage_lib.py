"""Bibliothèque commune des hooks du kit de cadrage.

Contraintes : Python 3.9+ (celui des Command Line Tools d'Apple), bibliothèque
standard uniquement, aucune dépendance à installer.
"""
from __future__ import annotations

import copy
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Configuration par défaut. Un projet la surcharge dans .claude/cadrage.json
# (fusion profonde : on ne réécrit que les clés présentes dans le projet).
# ---------------------------------------------------------------------------
CONFIG_PAR_DEFAUT: Dict[str, Any] = {
    "donnees": {
        # Dossiers de vraies données : jamais lus ni écrits par Claude.
        "dossiers": ["~/Donnees-Outils"],
        # Base ou serveur interrogé par Claude : "ask" (validation à chaque fois) ou "deny".
        "acces_base": "ask",
        # Extensions refusées partout sauf dans les dossiers de fausses données.
        "extensions_sensibles": [
            ".xlsx", ".xls", ".xlsm", ".numbers", ".msg", ".eml", ".pst",
            ".mbox", ".vcf", ".sqlite", ".db",
        ],
        # En plus des précédentes : lisibles, mais jamais versionnées hors des dossiers factices.
        "extensions_non_versionnees": [".csv", ".tsv", ".parquet", ".dump", ".bak"],
        "dossiers_factices": ["fixtures/**", "tests/fixtures/**", "**/__fixtures__/**"],
    },
    # Fichiers de cadre/ ajoutés aux règles communes (ex. "douze-facteurs", "documentaire").
    "regles": [],
    "role": "",
    "sources": ["src/**/*.ts", "src/**/*.tsx", "src-tauri/src/**/*.rs"],
    "tests": [
        "**/*.test.ts", "**/*.test.tsx", "**/*.spec.ts", "**/*.spec.tsx",
        "tests/**/*", "src-tauri/tests/**/*.rs",
    ],
    "sans_test_requis": ["**/*.d.ts", "src/main.tsx", "src/vite-env.d.ts", "src-tauri/src/main.rs"],
    "chemins_proteges": [],
    # Jamais écrits par Claude ni envoyés par push_controle.sh, projet cadré ou non.
    "chemins_interdits": ["**/.env", "**/.env.*"],
    "chemins_toujours_permis": ["**/.env.example", "**/.env.exemple", "**/.env.sample"],
    # Vide = tout est permis. Rempli = seuls ces chemins sont modifiables.
    "chemins_autorises": [],
    "config_verrouillee": [
        ".claude/cadrage.json", ".claude/settings.json", ".claude/settings.local.json",
        "vitest.config.*", "vite.config.*", ".github/workflows/*",
    ],
    # Fichiers du kit : ils se modifient dans le dépôt Cadrage-Code-Base, pas dans un projet.
    "fichiers_du_kit": [".claude/hooks/cadrage/", ".claude/rules/cadrage/", ".claude/cadrage/", ".claude/.etat/"],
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
    "douze_facteurs": False,
    # Bloc copié à l'identique d'au moins N lignes utiles. 0 = désactivé.
    "duplication_lignes": 8,
    "dependances": {
        "verifier": True,
        "privees": [],
        "registres": {
            "npm": "https://registry.npmjs.org/{nom}",
            "pypi": "https://pypi.org/pypi/{nom}/json",
            "crates": "https://crates.io/api/v1/crates/{nom}",
        },
    },
    "preuves": {"verifier_fichiers_cites": True},
    # Agents en lecture seule : la porte qualité ne les retient pas pour le code d'un autre.
    "agents_sans_porte": ["relecteur", "Explore", "Plan", "claude-code-guide", "statusline-setup"],
    "memoire": {"dossier": ".claude/memory", "auteurs_surveilles": [], "chemins": [".claude/", "docs/"]},
    "compteur": {"seuils": [15, 25, 35]},
    "rappels": [
        {"nom": "Avant de créer", "mots": ["crée", "créer", "ajoute", "ajouter", "nouvelle fonction", "nouveau composant"],
         "message": "Chercher d'abord si l'équivalent existe déjà. Lancer /clarifier si les fichiers ou le "
                    "résultat attendu ne sont pas précis."},
        {"nom": "Base de données", "mots": ["migration", "table", "colonne", "schéma"],
         "message": "Lire le schéma réel avant de proposer, ne jamais deviner une colonne. Signaler toute opération "
                    "irréversible."},
    ],
    "push": {"branche": ""},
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


def lire_entree(strict: bool = False) -> Dict[str, Any]:
    """Lit le JSON que Claude Code envoie au hook sur stdin. strict : une entrée illisible est une erreur."""
    try:
        brut = sys.stdin.read()
        return json.loads(brut) if brut.strip() else {}
    except (ValueError, OSError):
        if strict:
            raise
        return {}


def proteger(main: Callable[[], None]) -> None:
    """Lance un garde-fou : s'il plante, l'action est bloquée au lieu de passer en silence."""
    try:
        main()
    except Exception as e:  # noqa: BLE001
        sys.stderr.write(f"[cadrage] garde-fou en erreur, action bloquée : {e}\n")
        sys.exit(2)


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


def est_depot_du_kit(racine: Path) -> bool:
    """Vrai dans Cadrage-Code-Base, où l'on développe le kit lui-même."""
    return (racine / "cadrage.sh").is_file()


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
    cle = motif
    if motif.endswith("/"):  # « docs/ » = tout le dossier, comme dans le kit-session
        motif += "**"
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
    _CACHE_RE[cle] = regex
    return regex


def sans_casse(texte: str) -> str:
    """Forme commune des noms que macOS confond : majuscules/minuscules et accents composés ou non."""
    return unicodedata.normalize("NFC", texte).casefold()


def correspond(chemin_relatif: str, motifs: Iterable[str], protection: bool = False) -> bool:
    """protection : compare comme macOS, pour que « .ENV » soit protégé comme « .env »."""
    if protection:
        chemin_relatif, motifs = sans_casse(chemin_relatif), [sans_casse(m) for m in motifs]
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
    """Vrai si `chemin` est `dossier` ou dedans, même atteint par un lien ou une autre casse (macOS)."""
    parties, base = ([sans_casse(p) for p in x.resolve().parts] for x in (chemin, dossier))
    if parties[:len(base)] == base:
        return True
    for parent in (chemin, *chemin.parents):  # même dossier sur le disque sous un autre nom
        try:
            if parent.samefile(dossier):
                return True
        except OSError:
            continue
    return False


def resoudre(chemin_brut: str, racine: Path) -> Path:
    chemin = Path(os.path.expandvars(os.path.expanduser(chemin_brut)))
    if not chemin.is_absolute():
        chemin = racine / chemin
    try:
        return chemin.resolve()
    except OSError:
        return chemin.absolute()


def donnee_versionnee(rel: str, config: Dict[str, Any]) -> bool:
    """Vrai si ce fichier ressemble à un export de données qui ne doit pas entrer dans le dépôt."""
    donnees = config["donnees"]
    suffixe = Path(rel).suffix.lower()
    return suffixe in donnees["extensions_sensibles"] + donnees["extensions_non_versionnees"] \
        and not correspond(rel, donnees["dossiers_factices"])


def ecriture_interdite(rel: str, config: Dict[str, Any]) -> bool:
    """Vrai si ce chemin relatif ne doit être ni écrit par Claude, ni poussé par push_controle.sh."""
    if correspond(rel, config["chemins_toujours_permis"], protection=True):
        return False
    autorises = config["chemins_autorises"]
    return correspond(rel, config["chemins_interdits"], protection=True) or bool(autorises and not correspond(rel, autorises))


# ---------------------------------------------------------------------------
# Réponses aux hooks
# ---------------------------------------------------------------------------
def dossier_etat(nom: str) -> Path:
    dossier = Path(os.environ.get("CADRAGE_ETAT") or racine_projet({}) / ".claude" / ".etat") / nom
    dossier.mkdir(parents=True, exist_ok=True)
    return dossier


def nom_sur(texte: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "_", texte or "sans-session")


def contexte(evenement: str, texte: str) -> None:
    """Ajoute du texte au contexte de Claude."""
    print(json.dumps({"hookSpecificOutput": {"hookEventName": evenement, "additionalContext": texte}},
                     ensure_ascii=False))


def avertir(message: str) -> None:
    """Message affiché à l'utilisateur, sans rien bloquer."""
    print(json.dumps({"systemMessage": "[cadrage] " + message}, ensure_ascii=False))


def refuser(motif: str, decision: str = "deny") -> None:
    """PreToolUse : refuse l'appel d'outil (ou, avec "ask", demande l'accord de l'utilisateur)."""
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": "[cadrage] " + motif,
        }
    }, ensure_ascii=False))
    sys.exit(0)


def bloquer_arret(motif: str) -> None:
    """Stop : empêche Claude de terminer ; il reçoit le motif et continue."""
    print(json.dumps({"decision": "block", "reason": "[cadrage] " + motif}, ensure_ascii=False))
    sys.exit(0)
