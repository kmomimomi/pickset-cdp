---
updated_date: '2026-12-26T18:38:23Z'
id: decision-118
title: T26 op の対応表は 1 列のままにし、dialect 依存の論点を注記する
date: '2026-12-26T18:37:00Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-25（T26）

T10・T12・T13 の対応表を 2 次元に広げるかを検討した。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
ANSI の 1 列だけを埋める。`INTERVAL`、`INTERSECT`、`ILIKE`、識別子、`NOT IN`、`EXCEPT` / `MINUS`、`FILTER`、`ASOF JOIN` の差を `sql-generation.md` に注記する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
反映は T16 が行う。

### 決定の関係

- この決定は decision-70（T12 not_in は NOT x IN (list) と描画する）を前提にする。`NOT IN` の語順の論点を注記に含めた
- この決定は decision-5（R3 調査結論: golden 比較は sqlglot で正規化した文字列の一致にする）を前提にする。dialect ごとの描画差の実測に依拠する
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
空列を持つ 2 次元の表: 埋まる保証が無い。対象 dialect が決まってから作れば足りる。
<!-- SECTION:ALTERNATIVES:END -->

