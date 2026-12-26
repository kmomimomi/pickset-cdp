---
updated_date: '2026-12-26T18:37:37Z'
id: decision-16
title: T2 到達列は 2 部ドット <データセット id>.<field 名> で参照する
date: '2026-12-26T18:35:56Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-18（T2）

semantic-model は期間条件付きの結合を宣言できる。segment-spec の述語は自分のデータセットの列しか参照できなかった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
field は `dim_products.CATEGORY` の形で書く。3 部以上は書けない。SCD の時点は関係の宣言側で固定し、セグメント仕様には書かない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
segment-spec に Reachable Fields 節を新設した。CONTEXT.md に用語「到達列」を足し、「属性サブセグメント」の定義を到達込みに直した。

### 決定の関係

- この決定は decision-14（T1 時点解決は on の条件を AND で並べ、役割マーカーは足さない）を前提にする。時点解決を on に書く決定に依拠し、仕様側に時点を書かない
- この決定は decision-47（T8 エスケープハッチの列参照は {{ }} タグで書く）に前提にされた。2 部ドット記法をタグ内で使う
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
構造化参照 {dataset, field}: 省けるのは参照を分割する工程だけである。
via で経路を明示: 経路の探索が検証に変わるだけで、検査が 1 本増える。1 ホップでも毎回経路を書くことになる。
<!-- SECTION:ALTERNATIVES:END -->

