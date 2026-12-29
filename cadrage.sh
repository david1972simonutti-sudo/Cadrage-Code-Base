#!/usr/bin/env bash
# Descend le kit de cadrage dans le .claude/ du dossier courant, ou le met à jour. Même commande dans les deux cas :
#   curl -fsSL https://raw.githubusercontent.com/david1972simonutti-sudo/Cadrage-Code-Base/main/cadrage.sh | bash
set -euo pipefail

main() {
  local outil source="" tmp=""
  for outil in python3 git; do
    command -v "$outil" >/dev/null || { echo "$outil introuvable. Sur Mac : xcode-select --install" >&2; exit 1; }
  done
  # Lancé depuis une copie du dépôt : on l'utilise. Sinon on télécharge la dernière version dans un dossier temporaire.
  [ -z "${BASH_SOURCE[0]:-}" ] || source="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  if [ -z "$source" ] || [ ! -f "$source/outils/installer.py" ] || [ ! -f "$source/cadrage.sh" ]; then
    tmp="$(mktemp -d)"
    trap "rm -rf '$tmp'" EXIT
    git clone -q --depth 1 https://github.com/david1972simonutti-sudo/Cadrage-Code-Base.git "$tmp/kit"
    source="$tmp/kit"
  fi
  python3 "$source/outils/installer.py" "$source" "$PWD"
}

main "$@"
