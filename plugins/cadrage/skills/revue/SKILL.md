---
name: revue
description: Fait relire le code modifié par un relecteur indépendant (sous-agent) qui n'a pas vu la conversation, puis traite ses remarques. Utiliser avant un commit important, à la fin d'une fonctionnalité, ou quand l'utilisateur demande une revue de code.
---

# Revue indépendante

1. Récupère le périmètre : `git diff --stat` puis la liste des fichiers modifiés depuis la base.
2. Lance le sous-agent `cadrage:relecteur` avec **uniquement** : la liste des fichiers, l'intention de la
   modification en deux phrases, et les oracles validés. Ne lui donne pas ton raisonnement : il doit juger le
   code, pas ta justification.
3. Classe ses remarques : **bloquant** (bug, faille, donnée exposée, test qui ne teste rien) · **à corriger**
   (lisibilité, duplication, cas limite non testé) · **discutable**.
4. Corrige les bloquants et les « à corriger », relance les tests. Présente les « discutables » à
   l'utilisateur avec ta recommandation, sans les appliquer d'office.
