---
updated_date: '2026-12-26T18:37:38Z'
id: decision-18
title: 'T2 述語の右辺 {kind: field} でも到達を許す'
date: '2026-12-26T18:35:57Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-18（T2）

メトリック式は多側の列を参照できない。述語は左辺も右辺も同じ EXISTS の中に入るので、この制約はかからない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
左辺と右辺で規則を分けない。多側の到達先も右辺に書ける。起点側の列は相関参照になる。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
「注文の合計金額より高い単価の商品を含む注文」のような条件を書ける。

### 決定の関係

- この決定は decision-9（T1 EXISTS の境界は到達先だけを参照する最大の部分木にする）を前提にする。粒度を跨ぐ述語を EXISTS に入れる規則を右辺にも使う
- この決定は decision-12（T1 メトリック式は多側の列を参照できない）を前提にする。メトリック式の多側参照の禁止は述語に適用しないと整理
- この決定は decision-64（T11 一側への到達の LEFT JOIN は辿ったスコープの FROM に置く）に前提にされた。到達時のJOINの形を一般化した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
右辺の到達を禁じる: `a > b` は書けて `b < a` は書けない状態になる。
<!-- SECTION:ALTERNATIVES:END -->

