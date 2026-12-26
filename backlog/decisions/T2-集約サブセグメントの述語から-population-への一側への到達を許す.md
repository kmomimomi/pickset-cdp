---
updated_date: '2026-12-26T18:37:39Z'
id: decision-20
title: T2 集約サブセグメントの述語から population への一側への到達を許す
date: '2026-12-26T18:35:58Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-18（T2）

fact_orders の述語で dim_members.MEMBERSHIP_TIER を使う形は、intersect で分けても書ける。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
一側へのホップで population やその先の列を参照できる。どちらの形に正規化するかは T14 が判断する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
T29 の Addendum (2026-11-14) で、2 つの書き方が同じ集合を返すのは条件付きになった。条件は次の 2 つである。移す部分が where 全体か最上位の and の子で、population とその一側の先の列だけを参照する。having が 0 行キーで真にならない。条件は segment-spec に書き、tests/test_same_set.py が DuckDB で確かめている。

### 決定の関係

- この決定は decision-7（T1 到達の起点は集約対象と population の両方にする）を前提にする。population への到達を前提にする
- この決定は decision-85（T14 他チケットからの申し送り3件を判断する）に前提にされた。両方の入力を許容する判断を維持した
- この決定は decision-108（T24 T2 決定 5 の 2 通りの書き方は条件付きで案内する）に前提にされた。無条件の記述に反例を見つけ、ガイドでは条件を付けた
- この決定は decision-127（T29 「同じ集合を返す」のは、移す部分と having の条件がそろうときに限る）に一部を更新された。無条件だった「同じ集合を返す」に条件を足した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
population に着いたら落とす: 一側の到達先を population 以降かどうかで分ける規則が要り、仕様が長くなる。
<!-- SECTION:ALTERNATIVES:END -->

