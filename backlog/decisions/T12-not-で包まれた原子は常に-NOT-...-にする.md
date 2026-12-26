---
updated_date: '2026-12-26T18:37:59Z'
id: decision-67
title: T12 not() で包まれた原子は常に NOT (...) にする
date: '2026-12-26T18:36:28Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-10（T12）

NNFで not は原子まで押し下げる。op の一覧に not_like はない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
op を反転せず NOT (...) で包む。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
not(not_in) は NOT (NOT x IN (list)) になる。

### 決定の関係

- この決定は decision-10（T1 EXISTS の境界を置く前に述語木を NNF に正規化する）を前提にする。NNFで op を反転しない決定をSQL生成にも適用した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
is_null や like だけ IS NOT NULL / NOT LIKE にする案。op ごとに規則が分かれ、表が複雑になる。
<!-- SECTION:ALTERNATIVES:END -->

