---
updated_date: '2026-12-26T18:37:44Z'
id: decision-33
title: T5 population への関係の cardinality 整合を検査する
date: '2026-12-26T18:36:06Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-51（T5）

この検査の根拠は「population は基準時刻に 1 行だけ持つ」である。T1 では前提表の外に書かれていた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
前提表に出典と保証の強度を付けて加える。`to` が population で `on` の to 列が population_key なら、cardinality は many_to_one か one_to_one とする (semantic-model 検査 9)。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
この前提は Authoring サブドメインの範囲でだけ成り立つ。

### 決定の関係

- この決定は decision-13（T1 関係に cardinality を必須で宣言させる）を前提にする。関係に cardinality を宣言する決定に依拠
<!-- SECTION:CONSEQUENCES:END -->

