---
updated_date: '2026-12-26T18:38:19Z'
id: decision-109
title: T24 多側への到達を `not` で包む形の注意をガイドに足す
date: '2026-12-26T18:36:55Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-23（T24）

NNF の後、`not(fact_orders.AMOUNT > 10000)` は `EXISTS(... NOT (...))` になる。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
「1 万円超でない注文を 1 件以上した会員」の意味であり、「1 万円超の注文が無い会員」ではないと書く。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
チケットの「書く内容」に無い小節が 1 つ増えた。

### 決定の関係

- この決定は decision-10（T1 EXISTS の境界を置く前に述語木を NNF に正規化する）を前提にする。NNF 正規化の結果を説明した
<!-- SECTION:CONSEQUENCES:END -->

