# Sécurité d'une app Tauri 2 « données 100 % locales »

À appliquer juste après la création du projet, puis à ne plus relâcher.

## 1. CSP stricte (`src-tauri/tauri.conf.json`)
Dans `app.security`, mets une CSP qui n'autorise que l'app elle-même et le canal IPC de Tauri :

```json
"csp": {
  "default-src": "'self'",
  "connect-src": "ipc: http://ipc.localhost",
  "img-src": "'self' asset: data:",
  "style-src": "'self' 'unsafe-inline'",
  "script-src": "'self'"
}
```
Aucun domaine externe dans `connect-src` : le webview ne peut alors appeler aucun serveur.
La CSP n'est active que si elle est écrite dans la config (doc Tauri, « Content Security Policy »).

## 2. Capacités minimales (`src-tauri/capabilities/default.json`)
Ne garde que `core:default` et les permissions dont l'app a réellement besoin (ex. lecture d'un fichier
choisi par l'utilisateur via `dialog`). Chaque permission ajoutée se justifie dans un commentaire de PR.

## 3. Pas de plugin réseau
N'ajoute jamais `tauri-plugin-http`, `-websocket`, `-upload`, ni `reqwest`/`ureq` côté Rust. La porte
qualité (`interdire_reseau: true`) bloque le code modifié qui en contient.

## 4. Où vivent les données
L'app lit et écrit dans le dossier déclaré dans `.claude/cadrage.json` (par défaut `~/Donnees-Outils/<app>`).
Le chemin est configurable dans l'app, jamais en dur. Les tests utilisent `fixtures/` ou un dossier temporaire.

## 5. Organisation Rust testable
- `src-tauri/src/lib.rs` : branche les commandes et lance l'app, rien d'autre (exclu de la couverture).
- `src-tauri/src/logique/*.rs` : fonctions pures, testées par `#[cfg(test)] mod tests`.
- Chaque `#[tauri::command]` est une fine enveloppe qui appelle une fonction de `logique/`.
