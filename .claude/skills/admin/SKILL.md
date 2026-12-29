---
name: admin
description: Mode admin du projet. Pose les questions utiles, puis complète le dépôt et le .claude/ (CLAUDE.md, réglages, règles, personae, outillage). Utiliser au premier lancement après l'installation du kit, puis pour ajouter ou changer un persona, une règle ou un réglage du cadrage.
argument-hint: [ce que tu veux ajouter ou changer]
---

# Mode admin

Le kit de cadrage est dans `.claude/`. Tu l'adaptes à ce projet et tu complètes ce qui manque, rien de plus. Les
modèles sont dans `.claude/cadrage/modeles/` (`commun/`, `web/`, `tauri/`, `documentaire/`). Tu ne déclares rien
comme fait sans l'avoir vérifié en lançant la commande.

Où va chaque chose :
- **au projet, tu peux écrire** : `CLAUDE.md`, `.claude/cadrage.json`, `.claude/agents/`, `.claude/memory/`,
  `.claude/rules/<nom>.md`, `.claude/skills/<nom>/` ;
- **au kit, tu n'y touches pas** : `.claude/hooks/cadrage/`, `.claude/rules/cadrage/`, `.claude/cadrage/`. Un défaut du
  kit se signale à l'utilisateur, il se corrige dans le dépôt Cadrage-Code-Base.

**Si `.claude/cadrage.json` existe déjà**, le projet est cadré : lis-le avec `CLAUDE.md`, fais seulement le changement
demandé (l'utilisateur valide les réglages protégés), vérifie avec `/check-env`, et arrête-toi là.

**Persona** : un fichier par métier, `.claude/agents/<nom>.md`, avec `name` et `description` en tête, puis sa mission,
ses limites et ses sources. N'y recopie aucune règle du kit : chaque persona les reçoit déjà.

## 1. Questionnaire (AskUserQuestion, une seule fois, avant d'écrire quoi que ce soit)

Lis d'abord ce qui existe (`ls`, `README.md`, `CLAUDE.md`, `package.json`) et ne demande pas ce que tu y trouves :
1. **Type** : dépôt documentaire · application web (React/TS, Vite) · application Mac (Tauri 2) · autre.
2. **Nom et but**, en une phrase.
3. **Données** : le projet touche-t-il de vraies données (clients, contacts, mails) ? Si oui, dans quel dossier
   (défaut `~/Donnees-Outils`) ?
4. **Personae** : quels métiers (sales, support…) ? Aucun est une bonne réponse.

S'il y a de vraies données, demande ensuite en texte leur **structure** (colonnes, types, exemples inventés) : elle
sert à fabriquer les fausses données.

**Puis annonce la liste de ce que tu vas créer ou installer, et attends l'accord.** N'y mets que ce qui découle des
réponses : ni écran, ni menu, ni fonction, ni persona en plus. Une idée se propose en une ligne.

## 2. Créer le squelette

- Vérifie d'abord les outils : `node -v`, `npm -v`, `git --version` ; pour Tauri aussi `rustc -V`, `cargo -V`.
  S'il en manque, dis à l'utilisateur quoi installer (Node via nodejs.org, Rust via rustup.rs) et arrête-toi là.
- Le dossier contient déjà `.claude/` : crée le squelette dans un sous-dossier temporaire, puis déplace son contenu à
  la racine sans rien écraser.
- **Web** : `npm create vite@latest <nom> -- --template react-ts`.
- **Tauri** : lance d'abord `npm create tauri-app@latest -- --help` pour connaître les options de la version
  installée, puis crée le projet avec le gabarit React + TypeScript et npm, sans mode interactif.
- **Documentaire ou autre** : aucun squelette ni outillage de code ; passe l'étape 3 et utilise `modeles/documentaire/`.
  Sans commande de contrôle des documents, `commandes_porte` vaut `[]`. Pour un autre langage, adapte `sources`,
  `tests` et `commandes_porte` au projet.
- **Projet existant** : ne crée rien, lis `package.json`, la structure et les tests existants, et adapte
  les étapes suivantes au lieu d'écraser.
- `git init` si besoin.

## 3. Outillage de test et de qualité

- `npm install -D vitest @vitest/coverage-v8 jsdom @testing-library/react @testing-library/dom @testing-library/jest-dom @testing-library/user-event`
- Copie `modeles/<stack>/vitest.config.ts` à la racine (adapte le plugin React à celui du gabarit :
  `@vitejs/plugin-react` ou `@vitejs/plugin-react-swc`) et `modeles/commun/setup.ts` vers `src/test/setup.ts`.
  `globals` est à `false` : chaque test importe `describe`, `test`, `expect` depuis `vitest`.
- Ajoute à `package.json` les scripts de `modeles/commun/scripts-package.json` (ne remplace pas `dev`/`build`).
- **Linter** : garde celui du gabarit et rends les avertissements bloquants. oxlint (gabarit Vite actuel) :
  script `"lint": "oxlint --deny-warnings"`, contrôle par fichier `npx oxlint --deny-warnings {fichier}`.
  ESLint : `"lint": "eslint . --max-warnings=0"`, contrôle `npx eslint --max-warnings=0 {fichier}`.
  Ce contrôle par fichier remplace `{{LINT_FICHIER}}` dans `cadrage.json`.
- **Tauri** en plus :
  - `rustup component add llvm-tools-preview` puis `cargo install cargo-llvm-cov --locked` (demande à
    l'utilisateur avant, c'est long) ;
  - applique `modeles/tauri/securite.md` : CSP stricte, capacités minimales, aucun plugin réseau ;
  - range la logique Rust dans des modules testables (`src-tauri/src/logique/`), `lib.rs` ne fait que brancher.

## 4. Cadrage

Remplace chaque `{{…}}`, ne laisse aucun marqueur, n'écrase jamais un fichier existant (complète-le) :
- `CLAUDE.md` : moins de 60 lignes, d'après `modeles/commun/CLAUDE.md.modele`. Garde seulement les parties utiles ;
- `.gitignore` : ajoute les lignes de `modeles/commun/gitignore` ;
- **personae** demandés, dans `.claude/agents/` ;
- **code seulement** : `modeles/<type>/ci.yml` → `.github/workflows/ci.yml` ;
- **vraies données seulement** : `modeles/commun/fixtures-README.md` → `fixtures/README.md`, avec 1 à 3 fichiers de
  fausses données. Crée le dossier réel (`mkdir -p`) sans jamais y lire ni y écrire. Dans `.claude/settings.json`,
  active le bac à sable, qui ferme ce dossier aux commandes détournées. Dis à l'utilisateur qu'une commande
  incompatible avec le bac à sable échouera :

```json
"sandbox": { "enabled": true, "allowUnsandboxedCommands": false, "filesystem": { "denyRead": ["~/Donnees-Outils"] } }
```

  Autre dossier que `~/Donnees-Outils` : mets-le ici, dans `permissions` et dans `donnees.dossiers`.

**En dernier**, copie `modeles/<type>/cadrage.json` → `.claude/cadrage.json` et adapte-le. Ce fichier active les
contrôles de qualité ; ensuite, toute modification des réglages demande l'accord de l'utilisateur. Si Supabase est
utilisé, ajoute `supabase/functions/**/*.ts` aux `sources`.

## 5. Preuve que tout marche

Lance `/check-env` dans tous les cas. Pour une application, en plus :

1. Retire le composant et les pages de démonstration du gabarit. N'écris aucun écran ni module d'exemple.
2. Lance une à une les `commandes_porte` de `.claude/cadrage.json` ; corrige jusqu'à ce que tout passe.
3. Propose le premier commit. N'envoie rien vers GitHub sans l'accord de l'utilisateur.

Termine par ce qui a été créé, ce qui reste à décider, et ce rappel : **ne jamais coller de vraies données dans la
conversation**, elles partent chez Anthropic.
