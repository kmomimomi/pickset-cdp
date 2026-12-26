---
updated_date: '2026-12-26T18:38:26Z'
id: decision-124
title: T27 `a_` と `s_` のハッシュ入力を Canonical JSON にする
date: '2026-12-26T18:37:04Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-26（T27）

T7 はこの 2 つのハッシュ入力を規範化していなかった。`a_<hash8>` と `s_agg_<hash8>` は同じ内容を表す。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`dataset`・`where`・`having` のノードを JSON 化する。キーはソート、配列順は保持、区切りに空白なし、非 ASCII はエスケープしない。2 つは入力を共有する。`where`・`having` は YAML に書かれた形のまま使う。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
SQL 文字列のバイト一致を保つ。専用の実装が要るほどコストがかかるなら採らない、という基準を P4 に送った。T19 の使い捨ての正規化とは異なる。

### 決定の関係

- この決定は decision-41（T7 到達 JOIN したテーブルの別名は連鎖ハッシュで導く）を一部を更新する。未規範だった `a_` と `s_` のハッシュ入力を定めた
- この決定は decision-94（T19 識別子ハッシュは commit しないスクリプトで計算する）を一部を更新する。T19 が使い捨てスクリプトで使った正規化を置き換えた
- この決定は decision-42（T7 全識別子を内容から決定的に名付け、連番は使わない）を一部を更新する。ハッシュの入力を定めた。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
起点自身の明示修飾を正規化する: 一度実装したが撤回した。命名は意味の同値を検出する仕組みではなく、実行結果は変わらない。
<!-- SECTION:ALTERNATIVES:END -->

