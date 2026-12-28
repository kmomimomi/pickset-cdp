---
updated_date: '2026-12-26T18:38:41Z'
id: decision-154
title: T55 path はモデルに持たせず resolver が組む
date: '2026-12-26T18:37:23Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-57（T55）

`path` を使うのは、Stage 2 のエラーメッセージだけだった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Stage 1 の位置は pydantic の `loc` から作る。Stage 2 は `resolver.py` が `set_expression` から再帰しながら位置を足して渡す。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
モデルから `path` が無くなる。
<!-- SECTION:CONSEQUENCES:END -->

