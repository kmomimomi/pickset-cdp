---
updated_date: '2026-12-26T18:37:58Z'
id: decision-64
title: T11 一側への到達の LEFT JOIN は辿ったスコープの FROM に置く
date: '2026-12-26T18:36:26Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-9（T11）

population 起点の到達を許したため、JOINの位置を決める必要がある。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
population 起点ならサブセグメントCTEの FROM に積む。EXISTS 内で到達する場合は EXISTS の FROM に積む。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
T3とT2決定3の形の一般化であり、新しい規則ではない。

### 決定の関係

- この決定は decision-18（T2 述語の右辺 {kind: field} でも到達を許す）を前提にする。到達時のJOINの形を一般化した
<!-- SECTION:CONSEQUENCES:END -->

