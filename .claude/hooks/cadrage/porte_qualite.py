#!/usr/bin/env python3
"""Hooks Stop et SubagentStop — porte qualité : Claude ne termine pas tant que le code modifié
n'est pas vérifié.

Ne s'active que dans un projet cadré (.claude/cadrage.json présent), dans un
dépôt git, et seulement si des fichiers sources ont changé depuis la base
(la branche amont si elle existe, sinon le dernier commit).

Contrôles, dans l'ordre :
  1. aucun fichier .env ni export de données versionné ; dépendances ajoutées existantes ; verrouillage présent (douze_facteurs) ;
  2. aucun accès réseau dans le code modifié (si interdire_reseau) ;
  3. aucun bloc copié à l'identique (duplication_lignes) ;
  4. chaque fichier source modifié a son test ;
  5. les commandes de `commandes_porte` passent (lint, types, tests + couverture) ;
  6. couverture du code modifié ≥ seuils (100 % lignes et branches par défaut) ;
  7. couverture globale ≥ seuils (80 % par défaut).

Si un contrôle échoue, la porte bloque l'arrêt et donne à Claude la liste
exacte à corriger. Si le même échec revient trois fois de suite, elle laisse
Claude terminer : il doit alors expliquer à l'utilisateur ce qui reste.
Échappatoire réservée à l'utilisateur : lancer `CADRAGE_PORTE=off claude`.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cadrage_lib as lib  # noqa: E402
import dependances  # noqa: E402
import duplication  # noqa: E402

ARBRE_VIDE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
LIGNES_SORTIE = 60

RESEAU = [
    (r"\bfetch\s*\(", "fetch()"), (r"\bXMLHttpRequest\b", "XMLHttpRequest"),
    (r"\bnew\s+WebSocket\b", "WebSocket"), (r"\bEventSource\s*\(", "EventSource"),
    (r"\bsendBeacon\s*\(", "sendBeacon"), (r"\baxios\b", "axios"),
    (r"@tauri-apps/plugin-(?:http|websocket|upload)", "plugin réseau Tauri"),
    (r"\btauri[-_]plugin[-_](?:http|websocket|upload)\b", "plugin réseau Tauri"),
    (r"\breqwest\b", "reqwest"), (r"\bureq\b", "ureq"), (r"\bhyper::", "hyper"),
    (r"\b(?:TcpStream|UdpSocket)\b", "socket"), (r"\btungstenite\b", "websocket"),
]
MANIFESTES = {"package.json", "src-tauri/Cargo.toml"}
VERROUS = {
    "package.json": ["package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb"],
    "Cargo.toml": ["Cargo.lock"],
}


# --------------------------------------------------------------------- git
def git(racine: Path, *args: str) -> Tuple[int, str]:
    res = subprocess.run(["git", *args], cwd=racine, capture_output=True, text=True)
    return res.returncode, res.stdout


def reference_base(racine: Path, config: Dict[str, Any]) -> str:
    if git(racine, "rev-parse", "--verify", "-q", "HEAD")[0] != 0:
        return ARBRE_VIDE
    candidates = [config["branche_base"]] if config.get("branche_base") else []
    rc, amont = git(racine, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if rc == 0 and amont.strip():
        candidates.append(amont.strip())
    for cand in candidates:
        rc, base = git(racine, "merge-base", "HEAD", cand)
        if rc == 0 and base.strip():
            return base.strip()
    return "HEAD"


def fichiers_modifies(racine: Path, base: str) -> Tuple[Set[str], Set[str]]:
    """(modifiés suivis, nouveaux non suivis) — chemins relatifs existants."""
    _, suivis = git(racine, "diff", "--name-only", base)
    _, nouveaux = git(racine, "ls-files", "--others", "--exclude-standard")
    existe = lambda r: (racine / r).is_file()  # noqa: E731
    return ({r for r in suivis.splitlines() if r and existe(r)},
            {r for r in nouveaux.splitlines() if r and existe(r)})


def lignes_ajoutees(racine: Path, base: str, rel: str, nouveau: bool) -> Set[int]:
    if nouveau or base == ARBRE_VIDE:
        try:
            n = len((racine / rel).read_text(encoding="utf-8", errors="replace").splitlines())
        except OSError:
            return set()
        return set(range(1, n + 1))
    _, diff = git(racine, "diff", "-U0", base, "--", rel)
    lignes: Set[int] = set()
    for m in re.finditer(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", diff, flags=re.MULTILINE):
        debut, nombre = int(m.group(1)), int(m.group(2) or 1)
        lignes.update(range(debut, debut + nombre))
    return lignes


def tous_les_fichiers(racine: Path) -> List[str]:
    _, suivis = git(racine, "ls-files")
    _, nouveaux = git(racine, "ls-files", "--others", "--exclude-standard")
    return [r for r in (suivis + nouveaux).splitlines() if r]


# -------------------------------------------------------------------- lcov
class Fiche:
    def __init__(self) -> None:
        self.lignes: Dict[int, int] = {}
        self.branches: List[Tuple[int, bool]] = []  # (ligne, prise)
        self.fonctions: Dict[str, List[int]] = {}  # nom -> [ligne, appels]


def lire_lcov(chemin: Path, racine: Path) -> Dict[str, Fiche]:
    fiches: Dict[str, Fiche] = {}
    courant: Optional[Fiche] = None
    for brut in chemin.read_text(encoding="utf-8", errors="replace").splitlines():
        ligne = brut.strip()
        if ligne.startswith("SF:"):
            source = Path(ligne[3:])
            if not source.is_absolute():
                source = racine / source if (racine / source).exists() else chemin.parent.parent / source
            rel = lib.relatif(source, racine) or ligne[3:]
            courant = fiches.setdefault(rel, Fiche())
        elif courant is None:
            continue
        elif ligne.startswith("DA:"):
            morceaux = ligne[3:].split(",")
            if len(morceaux) >= 2 and morceaux[0].isdigit():
                n, coups = int(morceaux[0]), int(float(morceaux[1] or 0))
                courant.lignes[n] = max(courant.lignes.get(n, 0), coups)
        elif ligne.startswith("BRDA:"):
            morceaux = ligne[5:].split(",")
            if len(morceaux) == 4 and morceaux[0].isdigit():
                courant.branches.append((int(morceaux[0]), morceaux[3] not in ("-", "0")))
        elif ligne.startswith("FN:"):
            morceaux = ligne[3:].split(",", 1)
            if len(morceaux) == 2 and morceaux[0].isdigit():
                courant.fonctions.setdefault(morceaux[1], [int(morceaux[0]), 0])[0] = int(morceaux[0])
        elif ligne.startswith("FNDA:"):
            morceaux = ligne[5:].split(",", 1)
            if len(morceaux) == 2:
                entree = courant.fonctions.setdefault(morceaux[1], [0, 0])
                entree[1] = max(entree[1], int(float(morceaux[0] or 0)))
        elif ligne == "end_of_record":
            courant = None
    return fiches


def plages(nombres: List[int], maximum: int = 12) -> str:
    nombres = sorted(set(nombres))
    morceaux, i = [], 0
    while i < len(nombres):
        j = i
        while j + 1 < len(nombres) and nombres[j + 1] == nombres[j] + 1:
            j += 1
        morceaux.append(str(nombres[i]) if i == j else f"{nombres[i]}-{nombres[j]}")
        i = j + 1
    texte = ", ".join(morceaux[:maximum])
    return texte + (f" … (+{len(morceaux) - maximum})" if len(morceaux) > maximum else "")


def pourcentage(couverts: int, total: int) -> float:
    return 100.0 if total == 0 else 100.0 * couverts / total


# ----------------------------------------------------------------- contrôles
def controle_reseau(racine: Path, fichiers: List[str]) -> List[str]:
    problemes = []
    for rel in fichiers:
        try:
            texte = (racine / rel).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for num, ligne in enumerate(texte.splitlines(), start=1):
            if ligne.lstrip().startswith(("//", "#", "*", "/*")):
                continue
            for motif, nom in RESEAU:
                if re.search(motif, ligne):
                    problemes.append(f"- {rel}:{num} : {nom}")
    return problemes


def controle_fichiers_versionnes(racine: Path, config: Dict[str, Any], modifies: Set[str]) -> List[str]:
    _, suivis = git(racine, "ls-files")
    return [f"- {r} : à retirer du dépôt (git rm --cached) ; s'il contient des secrets ou des données, préviens l'utilisateur"
            for r in suivis.splitlines()
            if (lib.donnee_versionnee(r, config) and r in modifies) or lib.correspond(r, ["**/.env", "**/.env.*"]) and not lib.correspond(r, config["chemins_toujours_permis"])]


def controle_verrous(racine: Path, modifies: Set[str]) -> List[str]:
    """Facteur II : un manifeste modifié est accompagné de son fichier de verrouillage."""
    problemes = []
    for rel in sorted(modifies):
        verrous = VERROUS.get(Path(rel).name)
        dossiers = [(racine / rel).parent, racine]
        if verrous and not any((d / v).is_file() for d in dossiers for v in verrous):
            problemes.append(f"- {rel} : aucun fichier de verrouillage ({', '.join(verrous[:3])})")
    return problemes


def controle_dependances(racine: Path, base: str, modifies: Set[str],
                         config: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    introuvables: List[str] = []
    inconnues: List[str] = []
    for rel in sorted(modifies):
        if dependances.registre(rel)[0]:
            _, avant = git(racine, "show", f"{base}:{rel}")
            apres = (racine / rel).read_text(encoding="utf-8", errors="replace")
            non, inconnu = dependances.verifier(rel, avant, apres, config)
            introuvables += non
            inconnues += inconnu
    return introuvables, inconnues


def controle_tests_presents(racine: Path, config: Dict[str, Any], sources: List[str]) -> List[str]:
    tests = [r for r in tous_les_fichiers(racine) if lib.correspond(r, config["tests"])]
    noms_tests = [Path(t).name for t in tests]
    manquants = []
    for rel in sources:
        if lib.correspond(rel, config["sans_test_requis"]) or lib.correspond(rel, config["couverture"]["exclure"]):
            continue
        souche = Path(rel).name.split(".")[0]
        if rel.endswith(".rs"):
            try:
                if "#[cfg(test)]" in (racine / rel).read_text(encoding="utf-8", errors="replace"):
                    continue
            except OSError:
                pass
        if not any(n.startswith(souche + ".") or n.startswith(souche + "_") or n == souche for n in noms_tests):
            manquants.append(f"- {rel} : aucun test trouvé (attendu par ex. {souche}.test.ts, ou #[cfg(test)] en Rust)")
    return manquants


def lancer_commandes(racine: Path, config: Dict[str, Any]) -> List[str]:
    delai = int(config.get("delai_commande_s", 300))
    for entree in config.get("commandes_porte", []):
        nom, commande = (entree.get("nom", entree.get("commande")), entree.get("commande")) if isinstance(entree, dict) else (entree, entree)
        if not commande:
            continue
        try:
            res = subprocess.run(commande, shell=True, cwd=racine, capture_output=True, text=True, timeout=delai)
        except subprocess.TimeoutExpired:
            return [f"- « {nom} » dépasse {delai} s : `{commande}`"]
        if res.returncode != 0:
            sortie = "\n".join((res.stdout + res.stderr).strip().splitlines()[-LIGNES_SORTIE:])
            return [f"- « {nom} » a échoué (`{commande}`, code {res.returncode}) :\n```\n{sortie}\n```"]
    return []


def controle_couverture(racine: Path, base: str, config: Dict[str, Any],
                        sources: List[str], nouveaux: Set[str]) -> List[str]:
    cfg = config["couverture"]
    fiches: Dict[str, Fiche] = {}
    absents = []
    for brut in cfg.get("lcov", []):
        chemin = racine / brut
        if chemin.is_file():
            for rel, fiche in lire_lcov(chemin, racine).items():
                fiches[rel] = fiche
        else:
            absents.append(brut)
    if absents and not fiches:
        return [f"- rapport de couverture absent : {', '.join(absents)} (la commande de tests doit le produire)"]

    problemes: List[str] = []
    # Code modifié
    tot_l = cou_l = tot_b = cou_b = 0
    fonctions_ratees = False
    for rel in sources:
        if lib.correspond(rel, cfg.get("exclure", [])) or rel not in fiches:
            continue
        ajout = lignes_ajoutees(racine, base, rel, rel in nouveaux)
        fiche = fiches[rel]
        mesurees = [n for n in fiche.lignes if n in ajout]
        non_couvertes = [n for n in mesurees if fiche.lignes[n] == 0]
        branches = [(n, prise) for n, prise in fiche.branches if n in ajout]
        branches_ratees = [n for n, prise in branches if not prise]
        fonctions_jamais = sorted(n for n, appels in fiche.fonctions.values() if n in ajout and appels == 0)
        fonctions_ratees = fonctions_ratees or bool(fonctions_jamais)
        tot_l += len(mesurees)
        cou_l += len(mesurees) - len(non_couvertes)
        tot_b += len(branches)
        cou_b += len(branches) - len(branches_ratees)
        if non_couvertes or branches_ratees or fonctions_jamais:
            detail = []
            if fonctions_jamais:
                detail.append(f"fonctions jamais appelées aux lignes {plages(fonctions_jamais)}")
            if non_couvertes:
                detail.append(f"lignes non couvertes {plages(non_couvertes)}")
            if branches_ratees:
                detail.append(f"branches jamais prises aux lignes {plages(branches_ratees)}")
            problemes.append(f"- {rel} : " + " ; ".join(detail))
    pl, pb = pourcentage(cou_l, tot_l), pourcentage(cou_b, tot_b)
    seuil_l, seuil_b = cfg["seuil_modifie_lignes"], cfg["seuil_modifie_branches"]
    if pl < seuil_l or pb < seuil_b or fonctions_ratees:
        problemes.insert(0, f"Couverture du code modifié : lignes {pl:.1f} % (seuil {seuil_l} %), "
                            f"branches {pb:.1f} % (seuil {seuil_b} %).")
    else:
        problemes = []

    # Global
    gt_l = gc_l = gt_b = gc_b = 0
    for rel, fiche in fiches.items():
        if not lib.correspond(rel, config["sources"]) or lib.correspond(rel, config["tests"]) \
                or lib.correspond(rel, cfg.get("exclure", [])):
            continue
        gt_l += len(fiche.lignes)
        gc_l += sum(1 for c in fiche.lignes.values() if c > 0)
        gt_b += len(fiche.branches)
        gc_b += sum(1 for _, prise in fiche.branches if prise)
    gl, gb = pourcentage(gc_l, gt_l), pourcentage(gc_b, gt_b)
    if gl < cfg["seuil_global_lignes"] or gb < cfg["seuil_global_branches"]:
        problemes.append(f"Couverture globale : lignes {gl:.1f} % (seuil {cfg['seuil_global_lignes']} %), "
                         f"branches {gb:.1f} % (seuil {cfg['seuil_global_branches']} %).")
    return problemes


# -------------------------------------------------------------- répétitions
def fichier_etat(session: str) -> Path:
    return lib.dossier_etat("cadrage-porte") / f"{lib.nom_sur(session)}.json"


def repetitions(session: str, rapport: str, relance: bool) -> int:
    chemin = fichier_etat(session)
    empreinte = hashlib.sha256(rapport.encode("utf-8")).hexdigest()
    try:
        etat = json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        etat = {}
    n = etat.get("n", 0) + 1 if relance and etat.get("empreinte") == empreinte else 1
    chemin.write_text(json.dumps({"empreinte": empreinte, "n": n}), encoding="utf-8")
    return n


def effacer_etat(session: str) -> None:
    try:
        fichier_etat(session).unlink()
    except OSError:
        pass


# --------------------------------------------------------------------- main
def evaluer(racine: Path, config: Dict[str, Any], avis: List[str]) -> List[Tuple[str, List[str]]]:
    base = reference_base(racine, config)
    modifies, nouveaux = fichiers_modifies(racine, base)
    tous = modifies | nouveaux
    est_test = lambda r: lib.correspond(r, config["tests"])  # noqa: E731
    sources = sorted(r for r in tous if lib.correspond(r, config["sources"]) and not est_test(r))
    sections: List[Tuple[str, List[str]]] = []

    def ajouter(titre: str, problemes: List[str]) -> None:
        if problemes:
            sections.append((titre, problemes))

    ajouter("Secrets ou données dans le dépôt", controle_fichiers_versionnes(racine, config, tous))
    introuvables, inconnues = controle_dependances(racine, base, tous, config)
    ajouter("Dépendances introuvables (nom inventé ?)", introuvables)
    if inconnues:
        avis.append("dépendances non vérifiées (registre injoignable ou trop d'ajouts) :\n" + "\n".join(inconnues))
    if config["douze_facteurs"]:
        ajouter("Twelve-Factor II : dépendances non verrouillées", controle_verrous(racine, tous))
    if not sources and not any(lib.correspond(r, config["tests"]) for r in tous):
        return sections

    if config["duplication_lignes"]:
        existantes = [r for r in tous_les_fichiers(racine) if lib.correspond(r, config["sources"]) and not est_test(r)]
        ajouts = {r: lignes_ajoutees(racine, base, r, r in nouveaux) for r in sources}
        ajouter("Code dupliqué : mutualise-le dans une fonction ou un module commun",
                duplication.chercher(racine, existantes, ajouts, int(config["duplication_lignes"])))
    if config.get("interdire_reseau"):
        a_scanner = sources + sorted(r for r in tous if r in MANIFESTES)
        reseau = controle_reseau(racine, a_scanner)
        if reseau:
            sections.append(("Accès réseau interdit dans cette app (les données restent sur le Mac)", reseau))
    manquants = controle_tests_presents(racine, config, sources)
    if manquants:
        sections.append(("Fichiers sources sans test", manquants))
    echecs = lancer_commandes(racine, config)
    if echecs:
        sections.append(("Vérifications en échec", echecs))
        return sections  # couverture non fiable si les tests échouent
    couverture = controle_couverture(racine, base, config, sources, nouveaux)
    if couverture:
        sections.append(("Couverture insuffisante", couverture))
    return sections


def main() -> None:
    if os.environ.get("CADRAGE_PORTE", "").lower() in ("off", "0", "non"):
        sys.exit(0)
    entree = lib.lire_entree()
    racine = lib.racine_projet(entree)
    config, cadre = lib.charger_config(racine)
    if not cadre or git(racine, "rev-parse", "--is-inside-work-tree")[0] != 0:
        sys.exit(0)

    if entree.get("hook_event_name") == "SubagentStop" and entree.get("agent_type") in config["agents_sans_porte"]:
        sys.exit(0)

    session = str(entree.get("session_id", "")) + str(entree.get("agent_id") or "")
    avis: List[str] = []
    sections = evaluer(racine, config, avis)
    if not sections:
        effacer_etat(session)
        if avis:
            lib.avertir("\n".join(avis))
        sys.exit(0)

    rapport = "\n\n".join(f"## {titre}\n" + "\n".join(lignes) for titre, lignes in sections)
    n = repetitions(session, rapport, bool(entree.get("stop_hook_active")))
    if n >= 3:
        effacer_etat(session)
        sys.exit(0)  # on laisse terminer : Claude a été prévenu au tour précédent
    consigne = ("Tu ne peux pas terminer : la porte qualité a trouvé des points à corriger. "
                "Corrige-les (écris les tests manquants, couvre chaque ligne et chaque branche ajoutée), "
                "puis termine à nouveau. N'abaisse aucun seuil et n'exclus aucun fichier.\n\n")
    if n == 2:
        consigne += ("Même résultat qu'à la tentative précédente. Si tu ne peux vraiment pas corriger, "
                     "ta réponse finale doit lister ces points à l'utilisateur, avec la raison ; "
                     "au prochain arrêt identique, la porte te laissera terminer.\n\n")
    lib.bloquer_arret(consigne + rapport)


if __name__ == "__main__":
    main()
