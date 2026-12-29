"""Blocs de code copiés à l'identique (indentation et lignes vides ignorées)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Set, Tuple

SANS_VALEUR = re.compile(r"^(?:import\b.*|use\b.*|export \{.*|[\W_]*|//.*|#(?!\[).*|/?\*.*)$")


def lignes_utiles(chemin: Path) -> List[Tuple[int, str]]:
    try:
        brut = chemin.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    propres = [(n, " ".join(ligne.split())) for n, ligne in enumerate(brut, 1)]
    return [(n, t) for n, t in propres if not SANS_VALEUR.match(t)]


def chercher(racine: Path, sources: List[str], ajouts: Dict[str, Set[int]], taille: int) -> List[str]:
    """Un bloc ajouté de `taille` lignes utiles qui existe déjà ailleurs dans les sources."""
    index: Dict[Tuple[str, ...], List[Tuple[str, int]]] = {}
    utiles = {rel: lignes_utiles(racine / rel) for rel in sources}
    for rel, lignes in utiles.items():
        for i in range(len(lignes) - taille + 1):
            index.setdefault(tuple(t for _, t in lignes[i:i + taille]), []).append((rel, lignes[i][0]))
    problemes = []
    for rel, ajoutees in ajouts.items():
        lignes, i = utiles.get(rel, []), 0
        while i <= len(lignes) - taille:
            bloc = lignes[i:i + taille]
            debut, fin = bloc[0][0], bloc[-1][0]
            autres = [(r, n) for r, n in index[tuple(t for _, t in bloc)] if r != rel or n > fin or n < debut]
            if autres and all(n in ajoutees for n, _ in bloc):
                r, n = autres[0]
                problemes.append(f"- {rel}:{debut}-{fin} : bloc identique à {r}:{n}")
                i += taille
            else:
                i += 1
    return problemes
