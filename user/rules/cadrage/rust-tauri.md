---
paths:
  - "src-tauri/**/*.rs"
  - "src-tauri/Cargo.toml"
  - "src-tauri/tauri.conf.json"
  - "src-tauri/capabilities/**"
---

# Rust et Tauri 2

- `lib.rs` branche les commandes et lance l'app ; la logique vit dans `src/logique/*.rs`, en fonctions
  pures testées par `#[cfg(test)] mod tests`.
- Chaque `#[tauri::command]` est une fine enveloppe : elle valide l'entrée, appelle la logique, convertit
  l'erreur en message lisible (`Result<T, String>` ou type d'erreur sérialisable).
- Pas d'`unwrap()`/`expect()` hors tests ; erreurs avec `thiserror` ou `?`, jamais de `panic!` sur une
  entrée utilisateur.
- Aucune dépendance réseau (`reqwest`, `ureq`, `hyper`, plugins http/websocket) : l'app est locale.
- CSP stricte et capacités minimales (voir le modèle `securite.md` du plugin) ; toute permission ajoutée
  se justifie.
- Chemins de fichiers : jamais en dur ; dossier configurable, accès via les API de chemins de Tauri.
- `cargo clippy -- -D warnings` et `cargo fmt` propres avant de terminer.
