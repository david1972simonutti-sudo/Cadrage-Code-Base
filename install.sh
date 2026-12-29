#!/usr/bin/env bash
# Installe ou met à jour le socle Cadrage-Code-Base sur ce Mac.
# Relançable sans risque : à exécuter après chaque `git pull`.
#
#   ./install.sh                     installe / met à jour
#   CADRAGE_DONNEES_DIR=~/Autre ./install.sh   autre dossier de vraies données
#   ./install.sh --verrou            en plus : aucun projet ne peut désactiver le socle (mot de passe demandé)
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

# 3. Anciennes copies (v1) : les règles sont maintenant livrées par le plugin ---------
IMPORT="@~/.claude/cadrage/CLAUDE-socle.md"
if [ -d "${CLAUDE_DIR}/rules/cadrage" ] || [ -d "${CLAUDE_DIR}/cadrage" ]; then
  rm -rf "${CLAUDE_DIR}/rules/cadrage" "${CLAUDE_DIR}/cadrage"
  ok "anciennes copies des règles retirées"
fi
if [ -f "${CLAUDE_DIR}/CLAUDE.md" ] && grep -qF "$IMPORT" "${CLAUDE_DIR}/CLAUDE.md"; then
  cp "${CLAUDE_DIR}/CLAUDE.md" "${CLAUDE_DIR}/CLAUDE.md.bak-${HORODATAGE}"
  grep -vF "$IMPORT" "${CLAUDE_DIR}/CLAUDE.md.bak-${HORODATAGE}" > "${CLAUDE_DIR}/CLAUDE.md" || true
  ok "ancien import retiré de ~/.claude/CLAUDE.md"
fi

# 4. Accès aux vraies données dans ~/.claude/settings.json --------
mkdir -p "$DONNEES"
chmod 700 "$DONNEES"
ok "dossier de vraies données : ${DONNEES} (accès réservé à ton compte)"
python3 - "${CLAUDE_DIR}/settings.json" "$DONNEES" "$HORODATAGE" <<'PY'
import json, os, shutil, sys
chemin, donnees, horodatage = sys.argv[1], sys.argv[2], sys.argv[3]
maison = os.path.expanduser("~")
motif = "~/" + os.path.relpath(donnees, maison) if donnees.startswith(maison + "/") else "/" + donnees
voulues = {"ask": f"Read({motif}/**)", "deny": f"Edit({motif}/**)"}
config = {}
os.makedirs(os.path.dirname(chemin), exist_ok=True)
if os.path.exists(chemin):
    shutil.copy(chemin, f"{chemin}.bak-{horodatage}")
    with open(chemin, encoding="utf-8") as f:
        config = json.load(f)
permissions = config.setdefault("permissions", {})
# v1 interdisait la lecture ; depuis la v2 elle demande une validation à chaque fichier.
if voulues["ask"] in permissions.get("deny", []):
    permissions["deny"].remove(voulues["ask"])
ajoutees = []
for type_regle, regle in voulues.items():
    liste = permissions.setdefault(type_regle, [])
    if regle not in liste:
        liste.append(regle)
        ajoutees.append(f"{type_regle} {regle}")
with open(chemin, "w", encoding="utf-8") as f:
    json.dump(config, f, indent=2, ensure_ascii=False)
    f.write("\n")
print("  ✓ " + (f"règles ajoutées : {', '.join(ajoutees)}" if ajoutees else "règles déjà présentes"))
PY

# 5. Marketplace + plugin ----------------------------------------------------------
if [ "${1:-}" = "--verrou" ]; then
  # Réglages « gérés » : prioritaires sur ceux des projets. Le plugin est alors lu depuis GitHub (main).
  case "$(uname)" in
    Darwin) GERES="/Library/Application Support/ClaudeCode/managed-settings.d" ;;
    *) GERES="/etc/claude-code/managed-settings.d" ;;
  esac
  ADMIN="sudo"; [ "$(id -u)" -eq 0 ] && ADMIN=""
  # La marketplace locale porte le même nom : on la retire pour ne garder qu'une source.
  if command -v claude >/dev/null; then claude plugin marketplace remove cadrage-code-base >/dev/null 2>&1 || true; fi
  $ADMIN mkdir -p "$GERES"
  VERROU="$(mktemp)"
  python3 - "${REPO}/verrou/cadrage.json" "$DONNEES" > "$VERROU" <<'PY'
import os, sys
texte, donnees, maison = open(sys.argv[1], encoding="utf-8").read(), sys.argv[2], os.path.expanduser("~")
if donnees.startswith(maison + "/"):
    texte = texte.replace("~/Donnees-Outils", "~/" + os.path.relpath(donnees, maison))
else:  # règle de permission : « // » pour un chemin absolu ; bac à sable : chemin absolu simple
    texte = texte.replace("(~/Donnees-Outils", "(/" + donnees).replace("~/Donnees-Outils", donnees)
print(texte, end="")
PY
  $ADMIN install -m 644 "$VERROU" "${GERES}/cadrage.json"
  rm -f "$VERROU"
  ok "verrou installé : ${GERES}/cadrage.json (pour l'enlever : supprime ce fichier)"
elif command -v claude >/dev/null; then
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
