---
name: demarrer-projet
description: Crée un nouveau projet cadré (app web React/TS, app Mac Tauri 2 ou dépôt documentaire) avec questionnaire, règles, hooks qualité, configuration de couverture, fausses données et CI. Utiliser quand l'utilisateur veut démarrer, initialiser ou cadrer un projet, ou ajouter le cadrage à un projet existant.
---

# Démarrer un projet cadré

Tu mets en place un projet qui respecte le socle « cadrage ». Les modèles sont dans
`${CLAUDE_PLUGIN_ROOT}/templates/` (`commun/`, `web/`, `tauri/`). Tu ne déclares rien comme
fait sans l'avoir vérifié en lançant la commande.

## 1. Questionnaire (AskUserQuestion, une seule fois, avant d'écrire quoi que ce soit)

Pose ces questions en un seul appel ; ne repose pas une question dont la réponse est déjà dans la conversation :
1. **Type** : app Mac de bureau (Tauri 2, recommandé pour les outils de poste) · app web (React/TS, Vite) · dépôt documentaire · cadrer un projet existant.
2. **Nom et but** du projet, en une phrase (sert au `CLAUDE.md`).
3. **Données** : l'outil manipule-t-il de vraies données (clients, pipeline, mails) ? Si oui, dans quel dossier
   du Mac (défaut `~/Donnees-Outils/<nom-du-projet>`) ? Ces données ne doivent jamais être lues par toi.
4. **Spécificités** (multi-choix) : backend Supabase (web seulement) · personae métier (sales, support…) ·
   chemins à ne jamais modifier · aucune.

Puis demande, en texte, une description de la **structure** des données réelles (colonnes, types, exemples
inventés) : c'est avec elle que tu fabriqueras les fausses données.

## 2. Créer le squelette

- Vérifie d'abord les outils : `node -v`, `npm -v`, `git --version` ; pour Tauri aussi `rustc -V`, `cargo -V`.
  S'il en manque, dis à l'utilisateur quoi installer (Node via nodejs.org, Rust via rustup.rs) et arrête-toi là.
- **Web** : `npm create vite@latest <nom> -- --template react-ts`.
- **Tauri** : lance d'abord `npm create tauri-app@latest -- --help` pour connaître les options de la version
  installée, puis crée le projet avec le gabarit React + TypeScript et npm, sans mode interactif.
- **Documentaire** : aucun squelette ni outillage de code ; passe l'étape 3 et utilise `templates/documentaire/`.
- **Projet existant** : ne crée rien, lis `package.json`, la structure et les tests existants, et adapte
  les étapes suivantes au lieu d'écraser.
- `git init` si besoin.

## 3. Outillage de test et de qualité

- `npm install -D vitest @vitest/coverage-v8 jsdom @testing-library/react @testing-library/dom @testing-library/jest-dom @testing-library/user-event`
- Copie `templates/<stack>/vitest.config.ts` à la racine (adapte le plugin React à celui du gabarit :
  `@vitejs/plugin-react` ou `@vitejs/plugin-react-swc`) et `templates/commun/setup.ts` vers `src/test/setup.ts`.
  `globals` est à `false` : chaque test importe `describe`, `test`, `expect` depuis `vitest`.
- Ajoute à `package.json` les scripts de `templates/commun/scripts-package.json` (ne remplace pas `dev`/`build`).
- **Linter** : garde celui du gabarit et rends les avertissements bloquants. oxlint (gabarit Vite actuel) :
  script `"lint": "oxlint --deny-warnings"`, contrôle par fichier `npx oxlint --deny-warnings {fichier}`.
  ESLint : `"lint": "eslint . --max-warnings=0"`, contrôle `npx eslint --max-warnings=0 {fichier}`.
  Ce contrôle par fichier remplace `{{LINT_FICHIER}}` dans `cadrage.json`.
- **Tauri** en plus :
  - `rustup component add llvm-tools-preview` puis `cargo install cargo-llvm-cov --locked` (demande à
    l'utilisateur avant, c'est long) ;
  - applique `templates/tauri/securite.md` : CSP stricte, capacités minimales, aucun plugin réseau ;
  - range la logique Rust dans des modules testables (`src-tauri/src/logique/`), `lib.rs` ne fait que brancher.

## 4. Cadrage

Copie et remplis (remplace chaque `{{…}}`, ne laisse aucun marqueur) :
- `templates/commun/CLAUDE.md.modele` → `CLAUDE.md` (moins de 60 lignes) ;
- `templates/commun/settings.json` → `.claude/settings.json` (remplace `{{DOSSIER_DONNEES}}`) ;
- `templates/commun/gitignore` → ajoute ses lignes à `.gitignore` ;
- `templates/commun/fixtures-README.md` → `fixtures/README.md`, puis crée 1 à 3 fichiers de **fausses**
  données qui suivent la structure décrite (noms, montants et adresses inventés) ;
- `templates/<stack>/ci.yml` → `.github/workflows/ci.yml` ;
- `templates/commun/memory/` → `.claude/memory/`, sans écraser un fichier existant ;
- **personae** : un fichier par métier dans `.claude/agents/<nom>.md`, avec sa mission, ses limites et ses
  sources. N'y recopie aucune règle du cadre : le plugin les donne déjà à chaque persona ;
- crée le dossier de vraies données (`mkdir -p`) sans jamais y écrire ni y lire.

**En dernier**, copie `templates/<stack>/cadrage.json` → `.claude/cadrage.json` et renseigne
`donnees.dossiers`. Son existence active les verrous : après, tu ne peux plus modifier les seuils, la CI
ni les configs de test. Si Supabase est demandé, ajoute `supabase/functions/**/*.ts` aux `sources`.

## 5. Preuve que tout marche

1. Écris un premier module minimal (`src/lib/exemple.ts`) et son test qui couvre chaque branche. Teste aussi
   le composant de démonstration du gabarit (`App.tsx`) ou remplace-le par le vrai écran, testé : sinon la
   couverture globale démarre sous 80 %.
2. Lance une à une les `commandes_porte` de `.claude/cadrage.json` ; corrige jusqu'à ce que tout passe.
3. Premier commit : `git add -A && git commit -m "Démarrage du projet cadré"`.
4. Donne à l'utilisateur : la commande pour créer le repo GitHub privé (il la lance lui-même), le chemin du
   dossier de vraies données, et un rappel : **ne jamais coller de vraies données dans la conversation**.
