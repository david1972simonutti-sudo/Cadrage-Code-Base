# Cadrage-Code-Base

Socle Claude Code personnel et réutilisable : règles de code, garde-fous, porte qualité (tests et
couverture) et démarrage de projet guidé. Une seule source de vérité, installée sur chaque poste.

## Ce que fait le socle

| Mécanisme | Où | Effet |
|---|---|---|
| **Règles** | `user/rules/cadrage/` → `~/.claude/rules/cadrage/` | Conduite, données locales et qualité chargées à chaque session ; règles tests, TypeScript et Rust chargées seulement quand Claude touche ces fichiers (`paths:`) |
| **Garde-fou données** | hook `PreToolUse` | Claude ne lit, n'écrit ni ne cherche jamais dans `~/Donnees-Outils` (et autres dossiers déclarés), ni dans un export `.xlsx`, `.msg`… hors `fixtures/`, y compris par une commande shell |
| **Garde-fou commandes** | hook `PreToolUse(Bash)` | Refuse `rm -rf ~`, `git push --force`, `git reset --hard`, `--no-verify`, `curl … \| sh`, `sudo`, lecture du trousseau, `~/.ssh`, `.env` |
| **Garde-fou écriture** | hook `PreToolUse(Write/Edit)` | Refuse les secrets en clair, les marqueurs d'exclusion de couverture, et (projet cadré) toute modification des seuils, hooks ou CI |
| **Contrôle après édition** | hook `PostToolUse` | Lint du fichier modifié ; l'erreur revient tout de suite à Claude |
| **Porte qualité** | hook `Stop` | Claude ne peut pas terminer tant que : chaque fichier modifié a son test, lint/types/tests passent, **100 % des lignes, branches et fonctions ajoutées** sont couvertes, la couverture globale est ≥ **80 %**, et (app Mac) aucun accès réseau n'apparaît |
| **Skills** | plugin `cadrage` | `/cadrage:demarrer-projet`, `clarifier`, `ecrire-tests`, `revue`, `adr`, `mutation` |
| **Relecteur** | agent `cadrage:relecteur` | Revue indépendante, sans le contexte de la conversation |

## Installer sur un Mac (une fois par poste)

```bash
mkdir -p ~/Projets && cd ~/Projets
git clone https://github.com/david1972simonutti-sudo/Cadrage-Code-Base.git
cd Cadrage-Code-Base && ./install.sh
```

Le script :
1. vérifie `python3` et `git` (Command Line Tools d'Apple), lance les tests des hooks et refuse d'installer s'ils échouent ;
2. copie les règles dans `~/.claude/rules/cadrage/` ;
3. ajoute une ligne d'import dans `~/.claude/CLAUDE.md` (sans rien écraser, sauvegarde `.bak-…`) ;
4. crée `~/Donnees-Outils` (droits 700) et ajoute les interdictions de lecture dans `~/.claude/settings.json` (sauvegarde `.bak-…`) ;
5. déclare la marketplace **en place** depuis ce dossier et installe le plugin `cadrage`.

Autre dossier de vraies données : `CADRAGE_DONNEES_DIR=~/MonDossier ./install.sh`.

## Mettre à jour

```bash
cd ~/Projets/Cadrage-Code-Base && git pull && ./install.sh
```
Les hooks et skills sont lus directement depuis ce dossier : la mise à jour s'applique à la session
Claude Code suivante (ou `/reload-plugins`). Le script recopie les règles.

## Démarrer un projet

Dans Claude Code, depuis le dossier parent du futur projet : `/cadrage:demarrer-projet`.
Un questionnaire fixe le type (app Mac Tauri 2 ou web React/TS), le dossier de vraies données et la
structure des données. Le skill crée ensuite le squelette, l'outillage de test, les fausses données, la CI
et, **en dernier**, `.claude/cadrage.json`, qui active les verrous.

Pour un projet existant : même commande, choix « cadrer un projet existant ».

## Réglages d'un projet : `.claude/cadrage.json`

| Clé | Rôle | Défaut |
|---|---|---|
| `donnees.dossiers` | Dossiers de vraies données interdits | `["~/Donnees-Outils"]` |
| `sources` / `tests` | Globs des fichiers de code et de test | `src/**/*.ts(x)`, `src-tauri/src/**/*.rs` |
| `sans_test_requis` | Fichiers dispensés de test (points d'entrée) | `src/main.tsx`, `main.rs`… |
| `commandes_porte` | Commandes lancées par la porte, dans l'ordre | lint, types, tests + couverture |
| `couverture.*` | Rapports lcov et seuils | 100 % modifié, 80 % global |
| `interdire_reseau` | Bloque `fetch`, `reqwest`, plugins réseau… | `true` pour Tauri |
| `chemins_proteges` | Fichiers que Claude ne modifie jamais | `[]` |

Ce fichier, `.claude/settings.json`, `vitest.config.*` et `.github/workflows/*` sont verrouillés pour Claude
une fois le projet cadré : il propose, tu appliques.

## Limites connues (à garder en tête)

- **Les garde-fous réduisent le risque, ils ne l'annulent pas.** Une commande qui fabrique un chemin à la
  volée peut échapper au filtre. Et tout ce que tu colles dans la conversation part chez Anthropic : ne
  montre jamais de vraies données.
- **Couverture des branches Rust** : `cargo llvm-cov` ne mesure les branches qu'avec la toolchain nightly ;
  en stable, la porte contrôle les lignes et les fonctions Rust, et les branches côté TypeScript.
- **CI** : elle applique les seuils globaux (80 %). Le 100 % sur le code modifié est imposé en local par la
  porte, pas en CI.
- **Échappatoire** (toi seul) : `CADRAGE_PORTE=off claude` désactive la porte pour une session.
- Si Claude échoue trois fois de suite sur le même point, la porte le laisse terminer, et il doit te lister
  ce qui reste.

## Développer le socle

```bash
python3 -m unittest discover tests -v     # tests des hooks (bibliothèque standard, Python 3.7+)
claude plugin validate .                  # validation de la marketplace et du plugin
```

## Sources

- Claude Code — [Plugins](https://code.claude.com/docs/en/plugins), [Composants d'un plugin](https://code.claude.com/docs/en/plugins/components.md), [Créer une marketplace](https://code.claude.com/docs/en/plugins/create-marketplace)
- Claude Code — [Hooks](https://code.claude.com/docs/en/hooks), [Mémoire, CLAUDE.md et `.claude/rules/`](https://code.claude.com/docs/en/memory), [Permissions](https://code.claude.com/docs/en/permissions), [Settings](https://code.claude.com/docs/en/settings)
- Tauri 2 — [Content Security Policy](https://v2.tauri.app/security/csp/)
- ADR : Michael Nygard, *Documenting Architecture Decisions* (2011)
