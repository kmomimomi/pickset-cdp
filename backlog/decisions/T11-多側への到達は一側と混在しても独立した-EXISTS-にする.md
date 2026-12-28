---
updated_date: '2026-12-26T18:37:58Z'
id: decision-65
title: T11 多側への到達は一側と混在しても独立した EXISTS にする
date: '2026-12-26T18:36:26Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-9（T11）

同じ述語木に一側への到達と多側への到達が混ざる。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
一側は LEFT JOIN、多側は EXISTS にする。境界の判定はT1決定4のままにする。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
起点が population でも手順は変わらない。

### 決定の関係

- この決定は decision-9（T1 EXISTS の境界は到達先だけを参照する最大の部分木にする）を前提にする。EXISTS境界の判定規則をそのまま使う
<!-- SECTION:CONSEQUENCES:END -->

