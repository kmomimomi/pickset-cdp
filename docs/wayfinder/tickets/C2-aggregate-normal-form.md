# C2 集約サブセグメントの正規形と 0 行キーの既定値規則を決める

- label: `wayfinder:grilling`
- parent: [SQL 生成規則の確定と期待 SQL の反映](../map-sql-generation.md)
- status: **closed**
- blocked-by: —

## Question

`aggregate_subsegment` の正規形を決める。あわせて、0 行キー（population には存在するが `dataset` 側に対応行が 1 つも無いキー）が `having` の判定に参加できるかの規則も決める。`test-cases.md` が「軸 H が最重要」と書いている論点である。

## Resolution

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

**帰結**: `test-cases.md` のテスト用 semantic model は `rental_count` に `default_value` を持たない。そのため現状のままでは、G7（過去 30 日のレンタルが 0 回）が空集合になる。[T17 テスト用 semantic model を改訂する](./T17-revise-test-model.md) で直す。

サブクエリ内部の形（多段キー解決、到達 JOIN）はこの決定の範囲外である。[T3 多段キー解決の正規形を決める](./T3-multi-hop-key-resolution.md) が決める。
