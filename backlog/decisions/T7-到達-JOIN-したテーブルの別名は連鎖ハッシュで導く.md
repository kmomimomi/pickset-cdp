---
updated_date: '2026-12-26T18:37:47Z'
id: decision-41
title: T7 到達 JOIN したテーブルの別名は連鎖ハッシュで導く
date: '2026-12-26T18:36:11Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-62（T7）

同じ関係を 2 回たどると、そのホップの情報だけのハッシュでは別名が重なる。例は dim_employee の上司と、上司の上司である。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
別名は `<物理テーブル名>_<hash8>` とする。ハッシュの入力は、前のホップの別名、on 条件の正規化文字列、到達先の物理テーブル名である。最初のホップは p を使う。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
経路が違えば別名も違う。T8 の Addendum で、aggregate_subsegment 内の連鎖の起点を `<CTE 名>_main` と定めた。

### 決定の関係

- この決定は decision-26（T3 中間テーブルの別名は T7 で決める）を前提にする。複数ホップで区別できる別名という要件を受けた
- この決定は decision-49（T8 aggregate_subsegment の起点テーブルの別名は <CTE 名>_main にする）に一部を更新された。集約内の連鎖ハッシュの種を定めた
- この決定は decision-60（T10 内部ノードのCTE名は演算子と子のCTE名を書かれた順にハッシュする）に前提にされた。T7の命名規則と、正規化せず連結する連鎖ハッシュの方針を引き継いだ
- この決定は decision-91（T16 SQL生成の仕様を sql-generation.md 1本のリファレンスにする）に前提にされた。T7の命名規則を反映し、不足していたハッシュ入力を追記した
- この決定は decision-122（T27 key・メトリック・flag の列名からハッシュを外す）に一部を更新された。T7 の命名規則表の `key_` と集約列の形を変えた（表は番号付きの決定の外にある）
- この決定は decision-123（T27 ハッシュの要否は 2 つのテストで判定する）に前提にされた。到達 JOIN の別名は T7 の規範のまま残した
- この決定は decision-124（T27 `a_` と `s_` のハッシュ入力を Canonical JSON にする）に一部を更新された。未規範だった `a_` と `s_` のハッシュ入力を定めた
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
このホップの on 条件とデータセット id だけをハッシュする: 同じ別名が 2 回現れ、SQL が成立しない。
<!-- SECTION:ALTERNATIVES:END -->

