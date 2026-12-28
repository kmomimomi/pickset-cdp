---
updated_date: '2026-12-26T18:37:51Z'
id: decision-49
title: T8 aggregate_subsegment の起点テーブルの別名は <CTE 名>_main にする
date: '2026-12-26T18:36:16Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-63（T8）

T7 は到達で JOIN したテーブルの別名しか決めていなかった。事前集約の起点テーブルの別名が未定だった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
サブセグメント CTE が s_agg_edb00c07 なら、起点テーブルは s_agg_edb00c07_main とする。この別名を内部の連鎖ハッシュの種にする。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
起点テーブルがどのサブセグメントのものか名前で分かる。

### 決定の関係

- この決定は decision-42（T7 全識別子を内容から決定的に名付け、連番は使わない）を一部を更新する。命名規則表に起点テーブルの別名を追加
- この決定は decision-41（T7 到達 JOIN したテーブルの別名は連鎖ハッシュで導く）を一部を更新する。集約内の連鎖ハッシュの種を定めた
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
固定名 (例: d): aggregate サブクエリが複数並ぶと区別できない。
<!-- SECTION:ALTERNATIVES:END -->

