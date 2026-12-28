---
updated_date: '2026-12-26T18:37:32Z'
id: decision-4
title: 'R2 調査結論: 時点解決は on の範囲条件で妥当であり、ASOF JOIN は正規形にしない'
date: '2026-12-26T18:35:48Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-4（R2）

SCD Type 2 の期間結合を関係の宣言に埋める方式を、先行事例と 7 つの warehouse の `ASOF JOIN` と比べた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
正規形は `on` をそのまま AND で並べた範囲条件 JOIN とする。`ASOF JOIN` は正規形にしない。時点の選択を関係の宣言が固定することを spec に明記する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
同じ履歴表を別の時点で見るには、データセットをもう 1 つ宣言する。有効期間の重複は属性到達の結果を壊さないが、集約サブセグメントでは二重計上になる。重複はデータに依存するので静的検査できない。`VALID_TO` の NULL は、番兵値を宣言者に求める案が既存の方針と一貫する。

### 決定の関係

- この決定は decision-14（T1 時点解決は on の条件を AND で並べ、役割マーカーは足さない）に前提にされた。R2 の調査結論に沿って範囲条件 JOIN を採った。
- この決定は decision-101（T21 重複期間は検知しないを既定にする）に前提にされた。重複を検知する先行事例が 1 つも無いという調査に依拠する
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
`ASOF JOIN` は次の理由で採れない。BigQuery / PostgreSQL / Trino に無い。`gte` と `lt` の 2 本を表現できない。直前の 1 行だけを返すので意味が変わる。tie が非決定的である。
<!-- SECTION:ALTERNATIVES:END -->

