#!/usr/bin/env bash
# Installe ou met à jour le socle Cadrage-Code-Base sur ce Mac.
# Relançable sans risque : à exécuter après chaque `git pull`.
#
#   ./install.sh                     installe / met à jour
#   CADRAGE_DONNEES_DIR=~/Autre ./install.sh   autre dossier de vraies données
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_DIR="${HOME}/.claude"
DONNEES="${CADRAGE_DONNEES_DIR:-${HOME}/Donnees-Outils}"
HORODATAGE="$(date +%Y%m%d-%H%M%S)"

ok()   { printf '  \033[32m✓\033[0m %s\n' "$1"; }
info() { printf '  • %s\n' "$1"; }
ko()   { printf '  \033[31m✗\033[0m %s\n' "$1" >&2; }

echo "Socle Cadrage-Code-Base — installation depuis ${REPO}"

# 1. Prérequis -----------------------------------------------------------------
for outil in python3 git; do
  command -v "$outil" >/dev/null || { ko "$outil introuvable (installe les Command Line Tools : xcode-select --install)"; exit 1; }
done
ok "python3 $(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])') et git présents"

# 2. Auto-test des hooks (refuse d'installer un socle cassé) ----------------------
if python3 -m unittest discover -s "${REPO}/tests" -q >/tmp/cadrage-tests.log 2>&1; then
  ok "tests des hooks : OK"
else
  ko "les tests des hooks échouent, installation annulée (détail : /tmp/cadrage-tests.log)"
  exit 1
fi

# 3. Règles générales -> ~/.claude/rules/cadrage (copie exacte du repo) ------------
mkdir -p "${CLAUDE_DIR}/rules"
rm -rf "${CLAUDE_DIR}/rules/cadrage"
cp -R "${REPO}/user/rules/cadrage" "${CLAUDE_DIR}/rules/cadrage"
ok "règles copiées dans ${CLAUDE_DIR}/rules/cadrage"

# 4. Consignes personnelles : import dans ~/.claude/CLAUDE.md (sans écraser) ---------
mkdir -p "${CLAUDE_DIR}/cadrage"
cp "${REPO}/user/CLAUDE-socle.md" "${CLAUDE_DIR}/cadrage/CLAUDE-socle.md"
IMPORT="@~/.claude/cadrage/CLAUDE-socle.md"
if [ -f "${CLAUDE_DIR}/CLAUDE.md" ] && grep -qF "$IMPORT" "${CLAUDE_DIR}/CLAUDE.md"; then
  ok "~/.claude/CLAUDE.md importe déjà le socle"
else
  [ -f "${CLAUDE_DIR}/CLAUDE.md" ] && cp "${CLAUDE_DIR}/CLAUDE.md" "${CLAUDE_DIR}/CLAUDE.md.bak-${HORODATAGE}"
  printf '\n%s\n' "$IMPORT" >> "${CLAUDE_DIR}/CLAUDE.md"
  ok "import du socle ajouté à ~/.claude/CLAUDE.md"
fi

# 5. Interdictions de lecture des vraies données dans ~/.claude/settings.json --------
mkdir -p "$DONNEES"
chmod 700 "$DONNEES"
ok "dossier de vraies données : ${DONNEES} (accès réservé à ton compte)"
python3 - "${CLAUDE_DIR}/settings.json" "$DONNEES" "$HORODATAGE" <<'PY'
import json, os, shutil, sys
chemin, donnees, horodatage = sys.argv[1], sys.argv[2], sys.argv[3]
maison = os.path.expanduser("~")
motif = "~/" + os.path.relpath(donnees, maison) if donnees.startswith(maison + "/") else "/" + donnees
regles = [f"Read({motif}/**)", f"Edit({motif}/**)"]
config = {}
if os.path.exists(chemin):
    shutil.copy(chemin, f"{chemin}.bak-{horodatage}")
    with open(chemin, encoding="utf-8") as f:
        config = json.load(f)
refus = config.setdefault("permissions", {}).setdefault("deny", [])
ajoutees = [r for r in regles if r not in refus]
refus.extend(ajoutees)
with open(chemin, "w", encoding="utf-8") as f:
    json.dump(config, f, indent=2, ensure_ascii=False)
    f.write("\n")
print("  ✓ " + (f"règles deny ajoutées : {', '.join(ajoutees)}" if ajoutees else "règles deny déjà présentes"))
PY

# 6. Marketplace + plugin ----------------------------------------------------------
if command -v claude >/dev/null; then
  if claude plugin marketplace list 2>/dev/null | grep -q "cadrage-code-base"; then
    ok "marketplace cadrage-code-base déjà déclarée"
  else
    claude plugin marketplace add "${REPO}" >/dev/null && ok "marketplace déclarée (lecture en place depuis ce dossier)"
  fi
  if claude plugin list 2>/dev/null | grep -q "cadrage@cadrage-code-base"; then
    ok "plugin cadrage déjà installé (les modifications du repo s'appliquent à la prochaine session)"
  else
    claude plugin install cadrage@cadrage-code-base >/dev/null && ok "plugin cadrage installé"
  fi
else
  info "Claude Code introuvable : installe-le, puis relance ./install.sh"
fi

echo
echo "Terminé. Dans Claude Code : /status pour vérifier, /cadrage:demarrer-projet pour un nouveau projet."
