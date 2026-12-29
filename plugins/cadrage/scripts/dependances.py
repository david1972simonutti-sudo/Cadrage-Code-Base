"""Dépendances nouvellement déclarées : existent-elles dans leur registre public ?

Les modèles proposent parfois des paquets inventés (Spracklen et al., USENIX Security 2025). Seul le nom
du paquet est envoyé, au registre que l'installation contacterait de toute façon. L'existence d'un paquet
ne prouve pas qu'il est sûr.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from fnmatch import fnmatch
from typing import Any, Dict, List, Set, Tuple

DELAI_S = 5
MAXIMUM = 30


def _npm(texte: str) -> Set[str]:
    try:
        manifeste = json.loads(texte or "{}")
    except ValueError:
        return set()
    noms = set()
    for cle in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
        for nom, version in (manifeste.get(cle) or {}).items():
            if not re.match(r"(?:file|link|workspace|git|github|https?|npm)\b.*:", str(version)):
                noms.add(nom)
    return noms


def _pip(texte: str) -> Set[str]:
    noms = set()
    for ligne in texte.splitlines():
        m = re.match(r"\s*([A-Za-z0-9][\w.-]*)\s*(?:\[[^\]]*\])?\s*(?:[=<>~!;#]|$)", ligne)
        if m:
            noms.add(m[1])
    return noms


def _cargo(texte: str) -> Set[str]:
    noms, actif = set(), False
    for ligne in texte.splitlines():
        if ligne.startswith("["):
            actif = bool(re.match(r"\[(?:.*\.)?(?:dev-|build-)?dependencies\]", ligne))
        elif actif:
            m = re.match(r"([\w-]+)\s*=\s*(.*)", ligne)
            if m and not re.search(r"\b(?:path|git|package|workspace)\s*=", m[2]):
                noms.add(m[1])
    return noms


def registre(rel: str) -> Tuple[str, Any]:
    nom = rel.rsplit("/", 1)[-1]
    if nom == "package.json":
        return "npm", _npm
    if fnmatch(nom, "requirements*.txt"):
        return "pypi", _pip
    if nom == "Cargo.toml":
        return "crates", _cargo
    return "", None


def _existe(url: str) -> str:
    """'oui', 'non' ou 'inconnu'. Un réessai sur panne, jamais sur une erreur 4xx."""
    requete = urllib.request.Request(url, headers={"User-Agent": "cadrage-plugin"})
    for essai in range(2):
        try:
            with urllib.request.urlopen(requete, timeout=DELAI_S):
                return "oui"
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return "non"
            if e.code < 500:
                return "inconnu"
        except (urllib.error.URLError, OSError):
            pass
        if essai == 0:
            time.sleep(1)
    return "inconnu"


def verifier(rel: str, avant: str, apres: str, config: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """(paquets introuvables, paquets non vérifiés) parmi ceux ajoutés à ce manifeste."""
    reglage = config["dependances"]
    source, lire = registre(rel)
    if not reglage["verifier"] or not lire:
        return [], []
    ajoutes = sorted(n for n in lire(apres) - lire(avant) if not any(fnmatch(n, p) for p in reglage["privees"]))
    introuvables, inconnus = [], [f"- {rel} : {n}" for n in ajoutes[MAXIMUM:]]
    for nom in ajoutes[:MAXIMUM]:
        etat = _existe(reglage["registres"][source].format(nom=urllib.parse.quote(nom, safe="@")))
        if etat == "non":
            introuvables.append(f"- {rel} : « {nom} » n'existe pas sur {source}")
        elif etat == "inconnu":
            inconnus.append(f"- {rel} : {nom}")
    return introuvables, inconnus
