---
updated_date: '2026-12-26T18:38:27Z'
id: decision-127
title: T29 「同じ集合を返す」のは、移す部分と having の条件がそろうときに限る
date: '2026-12-26T18:37:06Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-28（T29）

segment-spec.md と T2 決定 5 は、集約の where から population へ一側に辿る形と intersect の形が同じ集合を返す、と条件なしで書いていた。having が eq 0 のときは、別の集合を返す。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
次の 2 つがそろうときに限り同じ集合を返す、と segment-spec.md に書く。(1) 移す部分が where 全体か最上位の and の子で、population の列とそこから一側へ辿った先の列だけを参照する。or や not を含んでよい。(2) having が 0 行キーで真にならない。0 行キーの値は、kind: metric ではメトリックの default_value（無ければ NULL）、kind: sql では default_value（無ければ除外）である。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
having が 0 行キーで真になるとき、集約の where で絞る形は「移した部分が真にならない会員すべて」も返す。tests/test_same_set.py で突き合わせる。T2 と T14 に Addendum を足した。

### 決定の関係

- この決定は decision-20（T2 集約サブセグメントの述語から population への一側への到達を許す）を一部を更新する。無条件だった「同じ集合を返す」に条件を足した
- この決定は decision-85（T14 他チケットからの申し送り3件を判断する）を一部を更新する。同じ集合を返す 2 通りの入力という扱いに、条件を足した
- この決定は decision-108（T24 T2 決定 5 の 2 通りの書き方は条件付きで案内する）を前提にする。T24 が DuckDB で確かめた反例と条件に基づく
- この決定は decision-128（T29 having の value に {kind: field} を書けないことを仕様にする）を前提にする。having の右辺が定数であることを導出に使う
<!-- SECTION:CONSEQUENCES:END -->

