---
updated_date: '2026-12-26T18:37:31Z'
id: decision-2
title: C2 集約サブセグメントは LEFT JOIN の 1 テンプレートにし、0 行キーは default_value の宣言で扱う
date: '2026-12-26T18:35:47Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-2（C2）

population には存在するが `dataset` 側に対応行が無いキーがある。このキーが `having` の判定に参加できるかを決める必要があった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
正規形は常に「population `LEFT JOIN` 事前集約サブクエリ」にする。`default_value` を宣言したメトリックだけ `COALESCE` を付ける。未宣言なら付けない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
0 行キーが候補に残るかは semantic model の宣言だけで決まる。テスト用 semantic model の `rental_count` は `default_value` を持たない。そのため G7（過去 30 日のレンタルが 0 回）が空集合になるので、T17 で直す。

### 決定の関係

- この決定は decision-11（T1 一側へのホップは LEFT JOIN にする）に前提にされた。到達先が無いキーは、C2 の 0 行キーの既定値規則でそのまま扱える。
- この決定は decision-23（T3 事前集約は最終ホップの to 側の列で GROUP BY する）に前提にされた。population への LEFT JOIN という外側の形を前提に、内側を決めた
- この決定は decision-32（T4 default_value はメトリックの datatype と同じ型にする）に前提にされた。C2 で COALESCE に使う default_value の型を定めた。
- この決定は decision-53（T9 having の SQL 式は真偽値列として SELECT し、外側 WHERE で判定する）に前提にされた。事前集約と LEFT JOIN の正規形に合わせる
- この決定は decision-54（T9 kind: sql の having に boolean の default_value を追加する）に前提にされた。宣言駆動の COALESCE を式全体に適用
- この決定は decision-83（T14 最適化は実行計画への効果で候補ごとに判断する）に前提にされた。LEFT JOIN 事前集約の正規形を書き換えの対象にした
- この決定は decision-92（T17 テスト用 semantic model は単一のまま拡張する）に前提にされた。default_value 宣言の規則に合わせて rental_count を直した
- この決定は decision-93（T18 観点軸を3本足し、経路の形とは分けて管理する）に前提にされた。軸Hの説明を既定値規則に合わせた
- この決定は decision-100（T21 重複期間の影響は 3 場面で整理する）に前提にされた。集約の正規形に依拠する
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
集約関数の種類から推論する案（`COUNT` / `SUM` なら 0）は採らない。式が `CASE` 包みや `FILTER` 付きだと推論が崩れ、規範として書き切れない。
<!-- SECTION:ALTERNATIVES:END -->

