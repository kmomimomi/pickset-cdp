---
updated_date: '2026-12-26T18:38:30Z'
id: decision-132
title: T30 sql-generation.md の JOIN の文は残す
date: '2026-12-26T18:37:09Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-30（T30）

sql-generation.md は「タグを経由しない列参照には、必要な JOIN / EXISTS が導出されない」と書いている。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
この文はコンパイラの振る舞いの記述として残す。対象の書き分けだけを決定 1 に揃える。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
### 決定の関係

- この決定は decision-129（T30 直書きを想定しない対象を、コンパイラが組み立てた FROM / JOIN の列に限る）を前提にする。対象の書き分けを揃えた
<!-- SECTION:CONSEQUENCES:END -->

