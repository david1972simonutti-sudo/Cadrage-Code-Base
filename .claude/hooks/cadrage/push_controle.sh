#!/usr/bin/env bash
# Push contrôlé : chemins vérifiés, rebase, liste affichée, confirmation. Jamais de --force. Repris du kit-session.
set -euo pipefail
[[ $# -eq 0 ]] || { echo "Ce script ne prend aucun argument (--force est interdit)."; exit 1; }
SCRIPTS="$(cd "$(dirname "$0")" && pwd)"
cd "$(git rev-parse --show-toplevel)"
export GIT_TERMINAL_PROMPT=0 CLAUDE_PROJECT_DIR="$PWD"
B=$(python3 -c 'import sys;sys.path.insert(0,sys.argv[1]);import cadrage_lib as l;print(l.charger_config(l.racine_projet({}))[0]["push"]["branche"])' "$SCRIPTS")
B="${B:-$(git symbolic-ref --short HEAD)}"
git fetch origin
if git rev-parse -q --verify "refs/remotes/origin/$B" >/dev/null; then
  git pull --rebase origin "$B"; BASE="origin/$B"
else
  BASE=$(git symbolic-ref -q --short refs/remotes/origin/HEAD || true)
fi
if [[ -n "$BASE" ]]; then
  COMMITS=$(git log --oneline "$BASE..HEAD"); FICHIERS=$(git -c core.quotePath=false diff --name-only "$BASE...HEAD")
else
  COMMITS=$(git log --oneline); FICHIERS=$(git -c core.quotePath=false ls-tree -r --name-only HEAD)
fi
[[ -n "$COMMITS" ]] || { echo "Rien à pousser."; exit 0; }
INTERDITS=$(printf '%s\n' "$FICHIERS" | python3 "$SCRIPTS/garde_ecriture.py" --filtre)
[[ -z "$INTERDITS" ]] || { echo "Push refusé, chemins protégés :"; echo "$INTERDITS"; exit 1; }
echo "--- Commits vers origin/$B"; echo "$COMMITS"
echo "--- Fichiers"; echo "$FICHIERS"
if [[ -t 0 ]]; then
  read -r -t 60 -p "Confirmer le push ? (oui/non) : " C || C=""
else
  C="${PUSH_CONFIRM:-}"   # hors terminal : seulement après accord explicite de l'utilisateur
fi
[[ "$C" == "oui" ]] || { echo "Push annulé (pas de confirmation)."; exit 0; }
git push origin "HEAD:refs/heads/$B"
