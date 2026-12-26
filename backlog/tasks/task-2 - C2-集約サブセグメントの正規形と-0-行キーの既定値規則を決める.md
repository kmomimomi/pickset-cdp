---
id: TASK-2
title: C2 集約サブセグメントの正規形と 0 行キーの既定値規則を決める
status: Done
assignee: []
created_date: '2026-12-26T18:16:11Z'
updated_date: '2026-12-26T18:41:58Z'
field_updated_at:
  labels: '2026-12-26T18:38:48.184Z'
  content: '2026-12-26T18:41:58.747Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies: []
references:
  - 仕様書
  - テストケースと-golden
decisions:
  - decision-2
ordinal: 2000
workflow_history:
  - at: '2026-12-26T18:16:11Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`aggregate_subsegment` の正規形を決める。あわせて、0 行キー（population には存在するが `dataset` 側に対応行が 1 つも無いキー）が `having` の判定に参加できるかの規則も決める。`test-cases.md` が「軸 H が最重要」と書いている論点である。

---
元ファイル: `docs/wayfinder/tickets/C2-aggregate-normal-form.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 aggregate_subsegment の正規形を決める
- [x] #2 0 行キーが having の判定に参加できるかの規則を決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

正規形は「population を事前集約サブクエリに `LEFT JOIN` する」1 テンプレートにする。

- `COALESCE` は、メトリックが `default_value` を宣言したときだけ付ける。
- 未宣言なら、0 行キーは NULL との比較になって除外される。
- 集約関数の種類から既定値を推論する案は採らない。式が `CASE` 包みや `FILTER` 付きだと推論が崩れる。
- サブクエリ内側の形は T3 で決める。

### Resolution

**正規形は常に「population `LEFT JOIN` 事前集約サブクエリ」の 1 テンプレート。** `COALESCE` は `default_value` の**宣言駆動**で当てる。

```sql
-- default_value: 0 を宣言したメトリック
sub_1 AS (
  SELECT p.MEMBER_ID
  FROM warehouse.dim_members AS p
  LEFT JOIN (
    SELECT MEMBER_ID AS k0,
           COUNT(RENTAL_ID) AS m0
    FROM warehouse.fact_rental_progress
    WHERE RENTAL_DATE > CURRENT_DATE - INTERVAL '30' DAY
    GROUP BY MEMBER_ID
  ) AS a0 ON p.MEMBER_ID = a0.k0
  WHERE COALESCE(a0.m0, 0) = 0
)

-- default_value 未宣言なら COALESCE を付けない
--   WHERE a0.m0 = 0   ← 0 行キーは NULL で unknown になり除外される
```

0 行キーが候補に残るかは、semantic model の `default_value` 宣言だけで決まる。集約関数の種類からの推論（`COUNT` / `SUM` なら 0）は採らない。式が `CASE` 包みや `FILTER` 付きだと推論が崩れ、規範として書き切れないためである。

**帰結**: `test-cases.md` のテスト用 semantic model は `rental_count` に `default_value` を持たない。そのため現状のままでは、G7（過去 30 日のレンタルが 0 回）が空集合になる。T17 テスト用 semantic model を改訂する（TASK-15） で直す。

サブクエリ内部の形（多段キー解決、到達 JOIN）はこの決定の範囲外である。T3 多段キー解決の正規形を決める（TASK-29） が決める。
<!-- SECTION:FINAL_SUMMARY:END -->
