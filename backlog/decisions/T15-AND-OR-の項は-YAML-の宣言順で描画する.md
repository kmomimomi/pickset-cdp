---
updated_date: '2026-12-26T18:38:08Z'
id: decision-87
title: T15 AND / OR の項は YAML の宣言順で描画する
date: '2026-12-26T18:36:40Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-13（T15）

qualify は述語の左右入れ替え、項の順序、余分な括弧、CTE名の違いを吸収しない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
これらは不一致として検出する。AND / OR は宣言順のまま描画する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
sql-generation.md に反映する規則になる。

### 決定の関係

- この決定は decision-60（T10 内部ノードのCTE名は演算子と子のCTE名を書かれた順にハッシュする）を前提にする。書かれた順で正規化しない原則を述語にも適用した
<!-- SECTION:CONSEQUENCES:END -->

