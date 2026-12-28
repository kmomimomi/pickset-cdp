---
updated_date: '2026-12-26T18:38:25Z'
id: decision-122
title: T27 key・メトリック・flag の列名からハッシュを外す
date: '2026-12-26T18:37:03Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-26（T27）

ハッシュの入力は、名前に平文で書かれた物理列名などと同じで、区別できる範囲を広げていない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`key_<物理列名>`、`<集約関数>_<物理列名>`（`DISTINCT` は `_distinct_`、`COUNT(*)` は `_all`）、`flag_<field>`（タグを初出順・重複除去で連結、0 個は `flag`）にする。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
golden 37 件の名前と各ハッシュを再計算した。

### 決定の関係

- この決定は decision-41（T7 到達 JOIN したテーブルの別名は連鎖ハッシュで導く）を一部を更新する。T7 の命名規則表の `key_` と集約列の形を変えた（表は番号付きの決定の外にある）
- この決定は decision-57（T9 having の真偽値列の別名は flag_<hash6> にする）を一部を更新する。真偽値の列の別名を `flag_<field>` に変えた
- この決定は decision-42（T7 全識別子を内容から決定的に名付け、連番は使わない）を一部を更新する。列名からハッシュを外した。
- この決定は decision-94（T19 識別子ハッシュは commit しないスクリプトで計算する）を一部を更新する。T19 が使った `<hash6>` 付きの列名は、この決定で変わった。
- この決定は decision-91（T16 SQL生成の仕様を sql-generation.md 1本のリファレンスにする）を一部を更新する。T16 が仕様に書いた `<hash6>` 付きの列名は、この決定で変わった。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
ハッシュを残す: 衝突回避にも内容の重複排除にも効かない。
<!-- SECTION:ALTERNATIVES:END -->

