---
updated_date: '2026-12-26T18:37:59Z'
id: decision-66
title: T11 属性サブセグメントに DISTINCT を付けない
date: '2026-12-26T18:36:27Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-9（T11）

有効期間が重複したSCDなどでは、一側への LEFT JOIN が行を増やす。多側への EXISTS は行を増やさない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
最終SELECTに DISTINCT を付けない。宣言違反は放置し、責任は宣言側に置く。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
宣言違反のデータでは population_key が重複した行を返しうる。後から DISTINCT を足すのは既存の挙動を壊さない。

### 決定の関係

- この決定は decision-61（T10 集合演算の各SELECTに DISTINCT を付けない）を前提にする。T10が残した到達JOINの重複の扱いを決めた
- この決定は decision-13（T1 関係に cardinality を必須で宣言させる）を前提にする。cardinality: many_to_one の宣言を前提にする
- この決定は decision-85（T14 他チケットからの申し送り3件を判断する）に前提にされた。DISTINCT を付けない理由を根拠に却下した
- この決定は decision-99（T21 「属性到達では壊れない」は多側への到達に限る）に前提にされた。一側への到達で行が増える指摘に依拠して前提を直した
- この決定は decision-102（T21 `sql-generation.md` に宣言側の責任を 3 場面で明記する）に一部を更新された。申し送り文言を 3 場面の文言に統合した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
SELECT DISTINCT にする案。値を歪めないという根拠はある。ただし後から外すと、隠れていた重複が利用者に露出する退行になる。
<!-- SECTION:ALTERNATIVES:END -->

