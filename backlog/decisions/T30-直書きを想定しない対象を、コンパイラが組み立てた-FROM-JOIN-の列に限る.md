---
updated_date: '2026-12-26T18:38:28Z'
id: decision-129
title: T30 直書きを想定しない対象を、コンパイラが組み立てた FROM / JOIN の列に限る
date: '2026-12-26T18:37:07Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-30（T30）

仕様は「地の文で列名を直書きすることは想定しない」と書いていた。一方、書けない形を逃がすサブクエリは、中で列名を直書きする。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
コンパイラが組み立てた FROM / JOIN の列はタグで書く。自前の FROM を持つサブクエリの中は物理名で書く。サブクエリから外側の列を参照するときはタグで書く。「地の文」という語は外す。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
segment-spec.md の Escape Hatches の Important Notes が 1 行から 2 行になった。

### 決定の関係

- この決定は decision-51（T8 タグ外の列名の直書きは誤用とし、検査しない）を一部を更新する。直書きを想定しない対象を、サブクエリの外の列に限った
- この決定は decision-56（T9 Having でも地の文の列名直書きは想定しない）を一部を更新する。having でも、対象をサブクエリの外の列に限った
- この決定は decision-130（T30 サブクエリ内は source と expression を使うと新しい行に書く）に前提にされた。書き分けた 2 行目の内容を定めた
- この決定は decision-131（T30 having のサブクエリにも同じ規則を適用する）に前提にされた。書き分けた規則の適用範囲を定めた
- この決定は decision-132（T30 sql-generation.md の JOIN の文は残す）に前提にされた。対象の書き分けを揃えた
- この決定は decision-133（T30 golden と DuckDB テストの両方を足す）に前提にされた。書き分けた規則をテストで固定した
<!-- SECTION:CONSEQUENCES:END -->

