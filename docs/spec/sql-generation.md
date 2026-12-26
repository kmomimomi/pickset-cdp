# SQL生成の正規形

**Version:** 0.0.1

生成されるSQLの正規形を定める規範文書。参照する仕様は [`segment-spec.md`](./segment-spec.md) と [`semantic-model.md`](./semantic-model.md)。

## Table of Contents

1. [コンパイル方針](#コンパイル方針)
2. [3層構造](#3層構造)
3. [識別子](#識別子)
4. [属性サブセグメント](#属性サブセグメント)
5. [集約サブセグメント](#集約サブセグメント)
6. [到達グラフとJOIN導出](#到達グラフとjoin導出)
7. [述語とopの対応表](#述語とopの対応表)
8. [時点式と絶対日付](#時点式と絶対日付)
9. [集合式](#集合式)
10. [エスケープハッチの挿入位置](#エスケープハッチの挿入位置)
11. [最適化の許容範囲](#最適化の許容範囲)
12. [Complete Example](#complete-example)

---

## コンパイル方針

生成SQLのテキストを正規形として固定する規範文書である。構造だけでなく、識別子や描画の細部まで一意に定める。実装は、この正規形と一致するSQLを出力すればよい。

論理プランはこの文書の対象外である。最適化の許容範囲は[11. 最適化の許容範囲](#最適化の許容範囲)が定める。

### 不変条件

コンパイルの各ノードは、`population_key`の重複なし集合を表す。属性サブセグメント・集約サブセグメント・集合式の内部ノードは、すべてこの不変条件を満たす。

### Dialect

正規形はANSI（sqlglotの中立dialect）で描画する。sqlglotに`"ansi"`という名前のdialectは無く、コードでは`dialect=""`（空文字）を使う。この文書で「ANSI」と表記する箇所は、すべてこの対応を指す。

識別子の大小規則は[3. 識別子](#識別子)が定める。

---

## 3層構造

生成SQLは`WITH`句を用いた3層構造を持つ。

1. サブセグメントのCTE。属性サブセグメント・集約サブセグメントごとに1つ作る（[4. 属性サブセグメント](#属性サブセグメント)、[5. 集約サブセグメント](#集約サブセグメント)）
2. 集合式の内部ノードのCTE。`intersect`/`union`/`except`ごとに1つ作る（[9. 集合式](#集合式)）
3. 最終`SELECT`。最上位のCTEから`population_key`を選択する

CTEは依存する子から先に定義する。集合式の内部ノードは、子がサブセグメントであっても別の内部ノードであっても、常に子をCTEとして先に定義してから参照する。

populationは各サブセグメントのCTE内に直書きする。共通のCTEには切り出さない。

サブセグメント・内部ノードいずれの`SELECT`にも、`DISTINCT`を付けない。

CTE名の命名規則は[3. 識別子](#識別子)を参照。

### Examples

```sql
-- {kind: except, nodes: [A, B, C]}
WITH
  s_1 AS ( ... ),
  s_2 AS ( ... ),
  s_3 AS ( ... ),
  n_except_3f9a1c02 AS (
    SELECT "MEMBER_ID" FROM s_1
    EXCEPT
    SELECT "MEMBER_ID" FROM s_2
    EXCEPT
    SELECT "MEMBER_ID" FROM s_3
  )
SELECT "MEMBER_ID" FROM n_except_3f9a1c02
```

```sql
-- {kind: except, nodes: [X, {kind: union, nodes: [A, B]}]}
WITH
  s_x AS ( ... ),
  s_a AS ( ... ),
  s_b AS ( ... ),
  n_union_7d21ab90 AS (
    SELECT "MEMBER_ID" FROM s_a
    UNION
    SELECT "MEMBER_ID" FROM s_b
  ),
  n_except_5e6f0134 AS (
    SELECT "MEMBER_ID" FROM s_x
    EXCEPT
    SELECT "MEMBER_ID" FROM n_union_7d21ab90
  )
SELECT "MEMBER_ID" FROM n_except_5e6f0134
```

---

## 識別子

すべての識別子は、ノードの内容から決定的に導出する。連番は使わない。

### Schema

| 対象 | 形 | 例 |
| --- | --- | --- |
| 事前集約サブクエリ | `a_<hash8>` | `a_edb00c07` |
| サブセグメントのCTE | `s_<attr\|agg>_<hash8>` | `s_agg_edb00c07` |
| 集合式の内部ノードのCTE | `n_<演算子>_<hash8>` | `n_intersect_f3b2f6a5` |
| 寄せたキーの列 | `"key_<物理列名>"` | `"key_MEMBER_ID"` |
| メトリックの列 | `"<集約関数>_<物理列名>"` | `"count_RENTAL_ID"` |
| Havingエスケープハッチの真偽値列 | `"flag_<field>"` | `"flag_TITLE_ID"` |
| population | `p`（固定） | `p` |
| `aggregate_subsegment`の起点テーブル | `<サブセグメントのCTE名>_main` | `s_agg_edb00c07_main` |
| 到達でJOINしたテーブル（中間ホップ含む） | `<物理テーブル名>_<hash8>` | `dim_employee_a1b2c3d4` |
| population_keyの出力列 | `population_key`の物理列名そのもの | `member_id` |

ハッシュ関数は`sha256`。`hash8`はハッシュ値先頭8桁の16進数を使う。寄せたキー・メトリック・Havingエスケープハッチの真偽値・population_keyの出力列にはハッシュを付けない（[T27](../wayfinder/tickets/T27-simplify-column-hash.md)決定）。

### Important Notes

- 識別子は常に二重引用符で囲む
- 接頭辞（`a_`/`s_`/`n_`/`key_`等）とハッシュの16進数表記は小文字で固定する。物理名由来の語幹（`MEMBER_ID`等）は元の大小文字をそのまま残す
- 到達でJOINしたテーブルの別名は連鎖ハッシュで計算する。入力は、前のホップの別名（最初のホップはpopulationの別名`p`）・この関係の`on`条件の正規化文字列・到達先の物理テーブル名を、この順に連結した文字列である
- `aggregate_subsegment`内部の多段キー解決（[5. 集約サブセグメント](#集約サブセグメント)）では、起点テーブルの別名`<サブセグメントのCTE名>_main`が連鎖の起点になる
- 同じ名前を得るノードが同一の`WITH`節に複数現れる場合、CTEの定義は1つだけ書く
- population_keyの出力列は、`population_key`が指す物理列名をそのまま使う。全てのCTE・集合式ノード・最終`SELECT`で同じ名前を使い続けることで、`UNION`/`INTERSECT`/`EXCEPT`の列合わせを成立させる。1つのセグメントに`population_key`は1本しか無く、内容が変わることも無いため、ハッシュは付けない

### ハッシュを付けない識別子とその理由

`key_<物理列名>`・`<集約関数>_<物理列名>`・`flag_<field>`にはハッシュを付けない（[T27](../wayfinder/tickets/T27-simplify-column-hash.md)決定）。3つとも、常に`a_<hash8>`の別名で修飾されて参照され（`<alias>."key_MEMBER_ID"`のように、列名だけがSQL中に生の名前空間で出現することが無い）、かつ1つの事前集約サブクエリにはそれぞれ1本しか出現しない（`having`はAND/OR不可・単一オブジェクト、`population_key`は単一列固定）。衝突回避（生の名前空間を共有しない）にも内容同一性による重複排除（包含する`a_<hash8>`がすでに担う）にも、列名レベルのハッシュは効いていない。

| 対象 | 語幹の作り方 | 例 |
| --- | --- | --- |
| 寄せたキーの列 | 物理列名そのもの | `MEMBER_ID` → `key_MEMBER_ID` |
| メトリックの列 | `<集約関数>_<物理列名>`。`DISTINCT`を使う場合は`<集約関数>_distinct_<物理列名>`。列参照が無い場合（`COUNT(*)`）は`<集約関数>_all` | `COUNT(RENTAL_ID)` → `count_RENTAL_ID`。`COUNT(DISTINCT RENTAL_ID)` → `count_distinct_RENTAL_ID`。`COUNT(*)` → `count_all` |
| Havingエスケープハッチの真偽値列 | 式中の`{{ field }}`タグを初出順・重複除去で連結する（`flag_<field1>_<field2>...`）。タグを1つも使わない場合は`flag`固定 | `COUNT(DISTINCT {{ TITLE_ID }}) >= 5` → `flag_TITLE_ID` |

### `a_<hash8>`・`s_<attr\|agg>_<hash8>`のハッシュ入力

事前集約サブクエリ（`a_<hash8>`）とそれを包むサブセグメントのCTE（`s_agg_<hash8>`）は、同じ内容（`dataset`・`where`・`having`）を表す。この2つは意図的にハッシュ入力を共有し、`s_agg_<hash8>`の中に必ず同じ8桁の`a_<hash8>`が入る。

ハッシュ入力は、対象のノードをそのままJSON化した文字列（Canonical JSON）。

- 辞書のキーはソートする。配列（`nodes`等）の要素順は並べ替えない
- 区切り文字（`,`・`:`の後）に空白を入れない
- 非ASCII文字（`"40代"`等）はエスケープせずUTF-8のまま出力する

| 対象 | ハッシュ入力の構造 |
| --- | --- |
| `a_<hash8>` / `s_agg_<hash8>`（`aggregate_subsegment`） | `{"dataset": <データセットid>, "having": <havingノード>}`。`where`があれば`"where"`キーを追加する。無ければキー自体を省く（`null`は入れない） |
| `s_attr_<hash8>`（`attribute_subsegment`） | `{"where": <whereノード>}` |

`where`・`having`ノードは、YAMLで書かれた形をそのままハッシュ入力にする。`field`が起点自身を明示修飾している場合（`segment-spec.md`205行目、例: `dim_members.AGE_GROUP`と`AGE_GROUP`は意味が同じ）でも、修飾を外す正規化はしない。書き方が違えば別のハッシュになることを受け入れる。[T7](../wayfinder/tickets/T7-identifier-naming.md)の命名規則は「同じ入力から同じ名前」を保証する決定的ハッシュであって、意味的な同値性を検出する正規化エンジンではない（集合式ノードの`nodes`の並び順を正規化しない、という既存の決定と同じ立場）。

`n_<演算子>_<hash8>`の子CTE名の連結はパイプ（`|`）区切りとする。演算子文字列と子CTE名を全てパイプ区切りで連結してハッシュする（例: `intersect|s_agg_1f2e3d4c|s_agg_edb00c07`）。

到達JOINの別名（連鎖ハッシュ）の`on`条件の正規化文字列は、`on[]`の各要素を`<from列><op><to列>`の形にし、区切りなしで連結してカンマで並べる（`op`は宣言値をそのまま使う。例: `eq`）。

`a_<hash8>`（事前集約サブクエリ）と `s_<attr|agg>_<hash8>`（サブセグメントのCTE）のハッシュ入力の正規化は、本チケットでは規範化しない。「ノードの内容から決定的に導出する」という要件（同じ入力なら同じ名前になる）を満たせば、正規化の中身自体はどれでもよい。[T19](../wayfinder/tickets/T19-fill-expected-sql.md)のgolden fileは、このセッションで定義した具体的な正規化（各ノードの種類・データセット・`where`・`having`を表す文字列のsha256）を使って生成した。実装がgolden fileと byte 一致させるには、同じ正規化を採用する必要がある。

### Examples

自己参照する関係を複数回たどる場合、経由するホップが増えるたびに別名が変わる。

```sql
FROM warehouse.dim_employee AS "p"
LEFT JOIN warehouse.dim_employee AS "dim_employee_a1b2c3d4"
  ON "p"."manager_id" = "dim_employee_a1b2c3d4"."employee_id"
LEFT JOIN warehouse.dim_employee AS "dim_employee_c3d4e5f6"
  ON "dim_employee_a1b2c3d4"."manager_id" = "dim_employee_c3d4e5f6"."employee_id"
WHERE "dim_employee_a1b2c3d4"."title" = 'VP' AND "dim_employee_c3d4e5f6"."title" = 'CEO'
```

---

## 属性サブセグメント

populationを起点に、population自身の列と到達列で絞り込んだサブセグメント。集約を伴わない。

### 到達なしの正規形

```sql
s_attr_7e2a9f14 AS (
  SELECT "p"."MEMBER_ID"
  FROM warehouse.dim_members AS "p"
  WHERE "p"."AGE_GROUP" = '40代'
)
```

### 一側への到達

一側への到達の`LEFT JOIN`は、辿られたスコープの外側`FROM`に置く。populationを起点にした到達ならサブセグメントCTE直下の`FROM`、`EXISTS`の中で到達するならその`EXISTS`直下の`FROM`に置く。

```yaml
kind: attribute_subsegment
where:
  kind: and
  nodes:
    - {kind: predicate, field: AGE_GROUP, op: eq, value: 40代}
    - {kind: predicate, field: "dim_prefecture.REGION", op: eq, value: 東京}
```

```sql
s_attr_7e2a9f14 AS (
  SELECT "p"."MEMBER_ID"
  FROM warehouse.dim_members AS "p"
  LEFT JOIN warehouse.dim_prefecture AS "dim_prefecture_a1b2c3d4"
    ON "p"."PREFECTURE_ID" = "dim_prefecture_a1b2c3d4"."PREFECTURE_ID"
  WHERE "p"."AGE_GROUP" = '40代'
    AND "dim_prefecture_a1b2c3d4"."REGION" = '東京'
)
```

### 一側への到達と多側への到達の混在

多側への到達は、一側への到達と混在しても常に独立した`EXISTS`になる。

```yaml
kind: attribute_subsegment
where:
  kind: and
  nodes:
    - {kind: predicate, field: "dim_prefecture.REGION", op: eq, value: 東京}
    - {kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}
```

```sql
s_attr_5c3d8e21 AS (
  SELECT "p"."MEMBER_ID"
  FROM warehouse.dim_members AS "p"
  LEFT JOIN warehouse.dim_prefecture AS "dim_prefecture_a1b2c3d4"
    ON "p"."PREFECTURE_ID" = "dim_prefecture_a1b2c3d4"."PREFECTURE_ID"
  WHERE "dim_prefecture_a1b2c3d4"."REGION" = '東京'
    AND EXISTS (
      SELECT 1
      FROM warehouse.fact_orders AS "fact_orders_b2c3d4e5"
      LEFT JOIN warehouse.dim_products AS "dim_products_c3d4e5f6"
        ON "fact_orders_b2c3d4e5"."PRODUCT_ID" = "dim_products_c3d4e5f6"."PRODUCT_ID"
      WHERE "fact_orders_b2c3d4e5"."MEMBER_ID" = "p"."MEMBER_ID"
        AND "dim_products_c3d4e5f6"."CATEGORY" = 'DVD'
    )
)
```

### Important Notes

- 最終`SELECT`に`DISTINCT`は付けない
- populationは`population_key`に対して一意であり、多側への到達（`EXISTS`）は行を増やさない
- 一側への到達の`LEFT JOIN`は、`on`が結合相手を1行に定める前提に乗っている。この前提が破れる場合（有効期間が重複したSCD管理データセットなど）、生成SQLは`population_key`が重複した行を返しうる。責任は宣言側にある

---

## 集約サブセグメント

populationに1:Nで紐づくデータセットの行を述語で絞り込み、集約してpopulation_keyの粒度に寄せたサブセグメント。

### 正規形

正規形は常に「population LEFT JOIN 事前集約サブクエリ」の1テンプレートである。`COALESCE`は`default_value`の宣言があるメトリックにだけ当てる。

```sql
s_agg_edb00c07 AS (
  SELECT "p"."MEMBER_ID"
  FROM warehouse.dim_members AS "p"
  LEFT JOIN (
    SELECT "s_agg_edb00c07_main"."MEMBER_ID" AS "key_MEMBER_ID",
           COUNT("s_agg_edb00c07_main"."RENTAL_ID") AS "count_RENTAL_ID"
    FROM warehouse.fact_rental_progress AS "s_agg_edb00c07_main"
    WHERE "s_agg_edb00c07_main"."RENTAL_DATE" > CURRENT_DATE - INTERVAL '30' DAY
    GROUP BY "s_agg_edb00c07_main"."MEMBER_ID"
  ) AS "a_edb00c07" ON "p"."MEMBER_ID" = "a_edb00c07"."key_MEMBER_ID"
  WHERE COALESCE("a_edb00c07"."count_RENTAL_ID", 0) = 0
)
```

`default_value`を宣言しないメトリックは`COALESCE`を付けない。0行キーは`NULL`のまま比較され、`unknown`として除外される。

```sql
WHERE "a_edb00c07"."count_RENTAL_ID" = 0
```

### 多段キー解決とJOINの共有

`GROUP BY`は最終ホップのto側データセットの列に置く。populationの列は内側で参照しない。中間ホップは`LEFT JOIN`で描く。1ホップの場合と形は分けない。

到達先データセット1つにつきJOINは1本にし、キー解決・属性到達・メトリック列供給の間で共有する。

```yaml
kind: aggregate_subsegment
dataset: fact_order_lines
where:
  {kind: predicate, field: "fact_orders.CHANNEL", op: eq, value: web}
having:
  {kind: metric, name: order_count_by_lines, op: gte, value: 3}
```

`order_count_by_lines`は`dataset: fact_order_lines`、式`COUNT(DISTINCT fact_orders.ORDER_ID)`で、`default_value: 0`を宣言している。

```sql
s_agg_6d7e8f90 AS (
  SELECT "p"."MEMBER_ID"
  FROM warehouse.dim_members AS "p"
  LEFT JOIN (
    SELECT "fact_orders_1a2b3c4d"."MEMBER_ID" AS "key_MEMBER_ID",
           COUNT(DISTINCT "fact_orders_1a2b3c4d"."ORDER_ID") AS "count_distinct_ORDER_ID"
    FROM warehouse.fact_order_lines AS "s_agg_6d7e8f90_main"
    LEFT JOIN warehouse.fact_orders AS "fact_orders_1a2b3c4d"
      ON "s_agg_6d7e8f90_main"."ORDER_ID" = "fact_orders_1a2b3c4d"."ORDER_ID"
    WHERE "fact_orders_1a2b3c4d"."CHANNEL" = 'web'
    GROUP BY "fact_orders_1a2b3c4d"."MEMBER_ID"
  ) AS "a_6d7e8f90" ON "p"."MEMBER_ID" = "a_6d7e8f90"."key_MEMBER_ID"
  WHERE COALESCE("a_6d7e8f90"."count_distinct_ORDER_ID", 0) >= 3
)
```

`fact_orders`へのJOINが、キー解決（`GROUP BY`の元）・属性到達（`WHERE`の`CHANNEL`）・メトリック列供給（`COUNT`の`ORDER_ID`）の3つを兼ねている。`DISTINCT`が無いと、明細の本数だけ`ORDER_ID`が重複計上される。

### メトリック式

メトリック式の`<データセット id>.<field名>`は、生成SQLでは`<エイリアス>.<物理列名>`に書き換える。

```yaml
fields:
  - name: DVD_BLURAY_ITEMS
    expression: DVD_BLURAY_ITEMS_CNT
    datatype: Integer

metrics:
  - name: dvd_bluray_items
    dataset: fact_rental_progress
    expression: SUM(fact_rental_progress.DVD_BLURAY_ITEMS)
```

```sql
SUM("s_agg_9d0e1f2a_main"."DVD_BLURAY_ITEMS_CNT")
```

`COUNT(*)`はデータセット参照を持たないため、書き換えの対象外でそのままSQLに出す。

### Important Notes

- メトリック式は、一側へのホップ（N:1）だけの経路を参照できる
- `default_value`のリテラル描画規則は[8. 時点式と絶対日付](#時点式と絶対日付)の絶対日付と同じ考え方に従う

---

## 到達グラフとJOIN導出

`relationships`を辿ってJOINを積む規則。

### 到達の起点

到達の起点は、集約サブセグメントの`dataset`とpopulationの両方である。集約サブセグメントの述語から、関係を一側へ辿ってpopulationに届く到達も許す。

```yaml
kind: aggregate_subsegment
dataset: fact_orders
where:
  kind: and
  nodes:
    - {kind: predicate, field: AMOUNT, op: gt, value: 10000}
    - {kind: predicate, field: "dim_members.MEMBERSHIP_TIER", op: eq, value: GOLD}
having: {kind: metric, name: order_count, op: gte, value: 3}
```

### 多側への到達は半結合で描く

多側への到達は`JOIN`ではなく`EXISTS`の相関サブクエリで描く。メトリック式は、多側へ辿った先の列を参照できない（[5. 集約サブセグメント](#集約サブセグメント)）。

```yaml
kind: aggregate_subsegment
dataset: fact_orders
where: {kind: predicate, field: "fact_order_lines.CATEGORY", op: eq, value: DVD}
having: {kind: metric, name: order_amount, op: gte, value: 30000}
```

```sql
s_agg_2b3c4d5e AS (
  SELECT "p"."MEMBER_ID"
  FROM warehouse.dim_members AS "p"
  LEFT JOIN (
    SELECT "s_agg_2b3c4d5e_main"."MEMBER_ID" AS "key_MEMBER_ID",
           SUM("s_agg_2b3c4d5e_main"."AMOUNT") AS "sum_AMOUNT"
    FROM warehouse.fact_orders AS "s_agg_2b3c4d5e_main"
    WHERE EXISTS (
      SELECT 1
      FROM warehouse.fact_order_lines AS "fact_order_lines_9a8b7c6d"
      WHERE "fact_order_lines_9a8b7c6d"."ORDER_ID" = "s_agg_2b3c4d5e_main"."ORDER_ID"
        AND "fact_order_lines_9a8b7c6d"."CATEGORY" = 'DVD'
    )
    GROUP BY "s_agg_2b3c4d5e_main"."MEMBER_ID"
  ) AS "a_2b3c4d5e" ON "p"."MEMBER_ID" = "a_2b3c4d5e"."key_MEMBER_ID"
  WHERE COALESCE("a_2b3c4d5e"."sum_AMOUNT", 0) >= 30000
)
```

### 経路の形

辿れる経路の形は`(1:Nを0回以上) → (N:1を0回以上)`に限る。起点から到達先までこの形の経路が無い場合は検査で落ちる（`segment-spec.md`検査15）。

| 形 | 例 | 判定 |
| --- | --- | --- |
| 一側へのホップだけ`(N:1)*` | `fact_order_lines → fact_orders → dim_members` | 通る |
| 多側へ辿ってから一側へ辿る`(1:N)(N:1)` | `fact_orders → fact_order_lines → dim_products` | 通る |
| 多側へ2回辿る`(1:N)(1:N)` | `fact_orders → fact_order_lines → line_events` | 通る |
| 一側へ辿ってから多側へ辿る`(N:1)(1:N)` | `fact_orders → dim_members → fact_payments` | 落ちる |

### EXISTS境界

述語木は、境界を決める前にNNF（否定標準形）に正規化する。De Morganで`not`を原子の位置まで押し下げる。`op`は反転させない。

```yaml
# before
not(and([fact_order_lines.CATEGORY = 'DVD', fact_orders.CHANNEL = 'web']))

# after（NNF）
or([not(fact_order_lines.CATEGORY = 'DVD'), not(fact_orders.CHANNEL = 'web')])
```

正規化した述語木を根から葉へ辿り、次の順で境界を決める。

1. 部分木のすべての原子が、同じ到達先1つを参照するなら、そこを境界にして`EXISTS`で包む
2. 部分木のどの原子も到達先を参照しないなら、`WHERE`にそのまま置く
3. `or`なら、子に降りて1に戻る
4. `and`なら、入れ子の`and`を平らにしたうえで、子を次の組に分ける。組ごとに1に戻る
   - 子のうち、すべての原子が同じ到達先1つを参照するものを、「必須の到達先」を持つ子と呼ぶ。必須の到達先は、登場順に並べる
   - 必須の到達先`h`を持つ子と、参照が`h`と基底側（集約対象と、そこから関係を一側へ辿って届く先）の列だけの兄弟は、`h`の組に入る。組を1つの`and`にまとめ、1つの`EXISTS`で包む
   - どの組にも入らない子は、1つずつの組になる
   - 組の位置は、組の最初の子の位置にする

組の中は、同じ行で判定する。`h`の`EXISTS`の中は、`h`を起点にして1から繰り返す。

```yaml
# 返却済みで、DVDが3点以上のレンタルがある会員。支払いも条件に並ぶ
kind: attribute_subsegment
where:
  kind: and
  nodes:
  - {kind: predicate, field: fact_rental_progress.RETURN_DATE, op: is_not_null}
  - {kind: predicate, field: fact_rental_progress.DVD_BLURAY_ITEMS, op: gte, value: 3}
  - {kind: predicate, field: fact_payments.AMOUNT, op: gte, value: 1}
```

```sql
WHERE EXISTS (
  SELECT 1 FROM warehouse.fact_rental_progress AS "fact_rental_progress_72159461"
  WHERE "fact_rental_progress_72159461"."MEMBER_ID" = "p"."MEMBER_ID"
    AND "fact_rental_progress_72159461"."RETURN_DATE" IS NOT NULL
    AND "fact_rental_progress_72159461"."DVD_BLURAY_ITEMS" >= 3
)
AND EXISTS (
  SELECT 1 FROM warehouse.fact_payments AS "fact_payments_9424a3f4"
  WHERE "fact_payments_9424a3f4"."MEMBER_ID" = "p"."MEMBER_ID"
    AND "fact_payments_9424a3f4"."AMOUNT" >= 1
)
```

レンタルの2条件は、同じレンタルで満たす。別々のレンタルで満たしたいときは、集合式の`intersect`で2つの`attribute_subsegment`を結ぶ。

#### 同じ行にならない式の形

次の形の`and`は、`LEFT JOIN`で描いた場合と同じ集合を返さない。それぞれの`EXISTS`が、別々の行で成り立ってよい。

| 形 | 例 | 別々の行になる条件 |
| --- | --- | --- |
| `and`の兄弟が、必須の到達先とは別の到達先を、`or`の中に含む | `and[A(レンタル), or[B(レンタル), P(支払い)]]` | `B`は`A`と別のレンタルでもよい |
| `and`のどの子も、必須の到達先を持たない | `and[or[A(レンタル), P(支払い)], or[B(レンタル), C(基底側)]]` | `A`と`B`は別のレンタルでもよい |
| 必須の到達先の中で、さらに必須の到達先を持つ子がいない | `and[or[A(レンタル), L1(明細)], or[A(レンタル), L2(明細)]]` | `L1`と`L2`は別の明細でもよい |

```sql
-- NNF後の述語木に境界規則を適用した描画
WHERE EXISTS (
  SELECT 1 FROM warehouse.fact_order_lines AS "fact_order_lines_9a8b7c6d"
  WHERE "fact_order_lines_9a8b7c6d"."ORDER_ID" = "s_agg_2b3c4d5e_main"."ORDER_ID"
    AND NOT ("fact_order_lines_9a8b7c6d"."CATEGORY" = 'DVD')
)
OR NOT ("s_agg_2b3c4d5e_main"."CHANNEL" = 'web')
```

### 述語が2つのデータセットを名指しする場合の制約

述語1個が名指しできるデータセットは最大2つ（左辺の`field`と右辺の`{kind: field}`）である。右辺でも到達を許す。

```yaml
kind: aggregate_subsegment
dataset: fact_orders
where:
  kind: predicate
  field: AMOUNT
  op: lt
  value: {kind: field, name: "dim_products.PRICE"}
having: {kind: metric, name: order_count, op: gte, value: 1}
```

```sql
s_agg_4c5d6e7f AS (
  SELECT "p"."MEMBER_ID"
  FROM warehouse.dim_members AS "p"
  LEFT JOIN (
    SELECT "s_agg_4c5d6e7f_main"."MEMBER_ID" AS "key_MEMBER_ID",
           COUNT("s_agg_4c5d6e7f_main"."ORDER_ID") AS "count_ORDER_ID"
    FROM warehouse.fact_orders AS "s_agg_4c5d6e7f_main"
    WHERE EXISTS (
      SELECT 1
      FROM warehouse.fact_order_lines AS "fact_order_lines_7b8c9d0e"
      LEFT JOIN warehouse.dim_products AS "dim_products_1f2e3d4c"
        ON "fact_order_lines_7b8c9d0e"."PRODUCT_ID" = "dim_products_1f2e3d4c"."PRODUCT_ID"
      WHERE "fact_order_lines_7b8c9d0e"."ORDER_ID" = "s_agg_4c5d6e7f_main"."ORDER_ID"
        AND "s_agg_4c5d6e7f_main"."AMOUNT" < "dim_products_1f2e3d4c"."PRICE"
    )
    GROUP BY "s_agg_4c5d6e7f_main"."MEMBER_ID"
  ) AS "a_4c5d6e7f" ON "p"."MEMBER_ID" = "a_4c5d6e7f"."key_MEMBER_ID"
  WHERE COALESCE("a_4c5d6e7f"."count_ORDER_ID", 0) >= 1
)
```

2つのデータセットへの経路は、起点からの多側へのホップの並びが入れ子でなければならない。一側へのホップ（`LEFT JOIN`）は判定に関係しない。

| 述語（起点`fact_orders`） | 判定 |
| --- | --- |
| `AMOUNT < dim_products.PRICE`（右だけが多側へ辿る） | 通る |
| `fact_order_lines.QTY > dim_products.STOCK`（両方とも同じ多側へのホップ） | 通る |
| `line_events.SEQ > dim_products.PRICE`（左の多側へのホップの並びが右の並びを含む） | 通る |
| `fact_order_lines.QTY > dim_members.QTY_LIMIT`（右は一側へ辿る） | 通る |
| `fact_order_lines.QTY > fact_shipments.WEIGHT`（起点で経路が2本に分かれる） | 落ちる |

起点が`attribute_subsegment`（population）のときも同じ判定を適用する。入れ子でない述語（起点で経路が分かれる述語）は検査で落ちる（`segment-spec.md`検査14）。逃がし先はエスケープハッチ（[10. エスケープハッチの挿入位置](#エスケープハッチの挿入位置)）。

### 一側へのホップ

一側へのホップは`LEFT JOIN`で描く。行を落とす判断は述語だけに持たせ、JOINは列を供給する役に徹する。

```sql
LEFT JOIN warehouse.dim_products AS "dim_products_3c2b1a09"
  ON "s_agg_8f90a1b2_main"."PRODUCT_ID" = "dim_products_3c2b1a09"."PRODUCT_ID"
WHERE "dim_products_3c2b1a09"."CATEGORY" = 'DVD'
```

`INNER JOIN`と結果が一致しない場面が2つある。

| 問い | `LEFT` | `INNER` |
| --- | --- | --- |
| カタログに無い商品を3点以上買った会員（到達先の`CATEGORY`が`NULL`＋`SUM(QTY)`） | 該当する明細を数えられる | 明細が先に落ち、常に空集合 |
| 商品を参照する述語がある状態での`COUNT(*)` | 到達先が無い行も数える | 数え落とす |

一側へのホップの`on`が結合相手を1行に定めない場合、生成SQLは`population_key`が重複した行を返しうる。責任は関係の宣言側にある。

### 時点解決

時点解決（SCD）は`relationships[].on`の期間条件をそのままANDで並べる。役割マーカーは使わない。

```yaml
- name: lines_to_product_version
  from: fact_order_lines
  to: dim_products_history
  cardinality: many_to_one
  on:
    - {from: PRODUCT_ID, op: eq,  to: PRODUCT_ID}
    - {from: SALES_DATE, op: gte, to: VALID_FROM}
    - {from: SALES_DATE, op: lt,  to: VALID_TO}
```

```sql
LEFT JOIN warehouse.dim_products_history AS "dim_products_history_4e5f6a7b"
  ON "fact_order_lines_9a8b7c6d"."PRODUCT_ID" = "dim_products_history_4e5f6a7b"."PRODUCT_ID"
 AND "fact_order_lines_9a8b7c6d"."SALES_DATE" >= "dim_products_history_4e5f6a7b"."VALID_FROM"
 AND "fact_order_lines_9a8b7c6d"."SALES_DATE" <  "dim_products_history_4e5f6a7b"."VALID_TO"
```

時点の選択は関係の宣言が固定する。同じ履歴表を別の時点で見るには、データセットをもう1つ宣言して関係をもう1本張る。`VALID_TO`が`NULL`のとき、コンパイラが`OR IS NULL`を補うことはしない。

---

## 述語とopの対応表

### 対応表

| カテゴリ | op | 正の宣言時の描画 | `not()`で包まれたときの描画 |
| --- | --- | --- | --- |
| 等値 | `eq` | `x = v` | `NOT (x = v)` |
| 等値 | `ne` | `x <> v` | `NOT (x <> v)` |
| 集合 | `in` | `x IN (list)` | `NOT (x IN (list))` |
| 集合 | `not_in` | `NOT x IN (list)` | `NOT (NOT x IN (list))`※ |
| NULL | `is_null` | `x IS NULL` | `NOT (x IS NULL)` |
| NULL | `is_not_null` | `x IS NOT NULL` | `NOT (x IS NOT NULL)` |
| 空文字 | `is_empty` | `x = ''` | `NOT (x = '')` |
| 空文字 | `is_not_empty` | `x <> ''` | `NOT (x <> '')` |
| 順序 | `lt`/`lte`/`gt`/`gte` | `x < v`等（`COLLATE`は付けない） | `NOT (x < v)`等 |
| 部分一致 | `like` | `x LIKE p` | `NOT (x LIKE p)` |
| 部分一致 | `ilike` | `x ILIKE p`（dialectによる書き換えはしない） | `NOT (x ILIKE p)` |

※ `not_in`はそれ自体が1つの正のatomであり、`not()`で包んでも二重否定除去（`not(not(P))` → `P`）の対象にはならない。

`having`の`op`（`eq`/`ne`/`lt`/`lte`/`gt`/`gte`）はこの表の該当行をそのまま使う。`having`に`not`は無い。

`Opaque`型を含め、値の描画はfieldの宣言型ではなく、YAML上のvalue自身の型（`str`/`int`/`float`/`bool`/`date`/`datetime`）に従う。

### Important Notes

- `not()`で包まれた原子は常に`NOT (...)`で統一する。`op`自体は反転させない
- `in`/`not_in`のvalueリストにNULLは含まれない。「値がX、または未設定」は`or([predicate(op: in, ...), predicate(op: is_null, ...)])`と書く
- `is_empty`/`is_not_empty`はNULLを含まない。「未設定」も含めたい場合は`or([is_empty, is_null])`と書く
- Stringの順序比較に`COLLATE`は付けない。照合順序は対象列のDB上の既定に従う。非ASCII文字列の順序比較はDBの既定照合順序に依存する
- `like`/`ilike`のワイルドカードエスケープは提供しない。`value`はLIKEパターンそのものとして直接書く
- `and`/`or`/`not`の括弧は意味的に必要な最小限にする
- `relationships[].on`の非等値条件で`VALID_TO`がNULLのとき、コンパイラは`OR IS NULL`を補わない

### Examples

```yaml
kind: and
nodes:
  - {kind: predicate, field: RETURN_DATE, op: gt, value: {kind: field, name: DUE_DATE}}
  - {kind: not, node: {kind: predicate, field: TITLE, op: ilike, value: "%DVD%"}}
```

```sql
RETURN_DATE > DUE_DATE AND NOT (TITLE ILIKE '%DVD%')
```

---

## 時点式と絶対日付

### 時点式（relative_date）

| 入力 | 描画 |
| --- | --- |
| `offset: 0` | `CURRENT_DATE` |
| `offset: -90` | `CURRENT_DATE - INTERVAL '90' DAY` |
| `offset: 7` | `CURRENT_DATE + INTERVAL '7' DAY` |

`unit`は`day`のみを前提にし、SQL側の単位語は`DAY`で固定する。

`Date`型のfieldと、`offset≠0`の`relative_date`（結果型が`TIMESTAMP`系になる）を比較するとき、`CAST`は挿入しない。暗黙変換に任せる。`Date`型のfieldは時刻を持たないため、暗黙変換しても常に0時になり、比較結果は変わらない。

`DateTime`/`DateTimeTz`型のfieldでは、境界が0時になる。この挙動は`Date`型のfieldには及ばない。

### 絶対日付

絶対日付は常に`CAST('<値>' AS DATE)`で描画する。素の文字列リテラルは描画しない。

```sql
CAST('2026-08-13' AS DATE)
```

YAMLのdate型とISO 8601文字列は、どちらも同じ内部表現（ISO 8601形式の日付）に正規化してから`CAST('<ISO8601>' AS DATE)`として描画する。

---

## 集合式

populationの部分集合を`intersect`/`union`/`except`で組み合わせるノード。描画とCTE化の全体方針は[2. 3層構造](#3層構造)を参照。

### CTE名のハッシュ入力

演算子文字列と、`nodes`配列の各要素（子）のCTE名を、書かれた順序のまま連結してハッシュする。子が末端のサブセグメントであればそのCTE名を、子がさらに別の内部ノードであればそのノードのCTE名を使う（ボトムアップに計算する）。

`intersect`/`union`のような可換な演算子でも、子の並び順を正規化（ソート等）しない。

### `except`の多項

`nodes`が3個以上のときも、`nodes`の並び順のまま`EXCEPT`を連ねる。`except`は左結合と定義されているため、常に「先頭から順に後続を除く」という意味になる。

```sql
-- {kind: except, nodes: [A, B, C]}
SELECT "MEMBER_ID" FROM s_1
EXCEPT
SELECT "MEMBER_ID" FROM s_2
EXCEPT
SELECT "MEMBER_ID" FROM s_3
```

---

## エスケープハッチの挿入位置

この節の規則は、述語エスケープハッチとHavingエスケープハッチの両方に適用する。

コンパイラが組み立てた`FROM`/`JOIN`の列は、タグで書く。タグを使わずに直書きすることは想定しない。タグを経由しない列参照は、コンパイラがその存在を認識できないため、必要な`JOIN`/`EXISTS`が導出されない。直書きした列がその時点の`FROM`/`JOIN`に無ければ実行時エラーになる。静的検査では防がない。

自前の`FROM`を持つサブクエリの中は、物理名で書く。テーブルはデータセットの`source`、列はfieldの`expression`である。fieldの`name`ではない。サブクエリから外側の列を参照するときはタグで書く。

### 述語エスケープハッチ

列参照は`{{ field }}`（起点の列）または`{{ id.field }}`（到達列）のタグで書く。起点は[Reachable Fields](./segment-spec.md#reachable-fields)と同じ規則（`attribute_subsegment`では`population`、`aggregate_subsegment`では`dataset`）に従う。

```yaml
where: {kind: sql, expression: "CAST({{ RENTAL_AT }} AS DATE) >= CURRENT_DATE - 90"}
where: {kind: sql, expression: "{{ RETURN_DATE }} > {{ dim_products.RESTOCK_DATE }}"}
```

タグ展開はsqlglotでのパースより前に行う。展開後の文字列をsqlglotでパースし、得られた式を既存の述語木のASTに組み込む。文字列連結はしない。

複数のタグが複数のデータセットを名指ししたときの判定は、[6. 到達グラフとJOIN導出](#到達グラフとjoin導出)の「述語が2つのデータセットを名指しする場合の制約」を、2つからタグが名指しした全データセットに一般化して適用する。入れ子でなければ落とす。エスケープハッチの式全体は1つの葉として扱い、タグが名指しした到達先を束ねる`EXISTS`の境界の中に、式全体をそのまま置く。

`aggregate_subsegment`の事前集約サブクエリの起点テーブルの別名（`<サブセグメントのCTE名>_main`）は、[3. 識別子](#識別子)が定める到達JOINの連鎖ハッシュの種になる。

### Havingエスケープハッチ

事前集約サブクエリの内側で式全体を真偽値の1列として`SELECT`し、外側`WHERE`で判定する。列の別名は`flag_<field>`。`field`は式中の`{{ field }}`タグ（初出順・重複除去で連結、タグを1つも使わない場合は`flag`固定）。詳細は[3. 識別子](#識別子)を参照。

```yaml
kind: aggregate_subsegment
dataset: fact_rental_progress
having: {kind: sql, expression: "COUNT(DISTINCT {{ TITLE_ID }}) >= 5"}
```

```sql
s_agg_6b2a91f4 AS (
  SELECT "p"."MEMBER_ID"
  FROM warehouse.dim_members AS "p"
  LEFT JOIN (
    SELECT "s_agg_6b2a91f4_main"."MEMBER_ID" AS "key_MEMBER_ID",
           (COUNT(DISTINCT "s_agg_6b2a91f4_main"."TITLE_ID") >= 5) AS "flag_TITLE_ID"
    FROM warehouse.fact_rental_progress AS "s_agg_6b2a91f4_main"
    GROUP BY "s_agg_6b2a91f4_main"."MEMBER_ID"
  ) AS "a_6b2a91f4" ON "p"."MEMBER_ID" = "a_6b2a91f4"."key_MEMBER_ID"
  WHERE "a_6b2a91f4"."flag_TITLE_ID"
)
```

`default_value`を宣言した場合は、外側`WHERE`に`COALESCE`を当てる。型は常にboolean。

```sql
WHERE COALESCE("a_6b2a91f4"."flag_TITLE_ID", FALSE)
```

Havingのタグは起点の列（`{{ field }}`）に限る。到達列（`{{ id.field }}`）は書けない。

---

## 最適化の許容範囲

正規形と集合として等価な書き換えのうち、許可するものと却下するものを定める。

### 許可する書き換え

| 書き換え | 内容 |
| --- | --- |
| count系havingの半結合化 | `having`が「1件でも存在すれば真」の条件（`count`系メトリックに`op: gte, value: 1`など）のとき、集約サブセグメントを`EXISTS`の半結合に置換してよい |
| NULLグループの除去 | キー解決の一側へのホップが外れたときに`GROUP BY`へ生じる`NULL`グループを、事前集約サブクエリに`WHERE <キー> IS NOT NULL`を足して除いてよい |

期待SQLは正規形（書き換え前の形）を固定する。この2件の書き換えは実装の裁量とする。

### 却下する書き換え

| 書き換え | 却下理由 |
| --- | --- |
| サブセグメントが1つだけのときCTEを省略する | 実測でCTE版とインライン版の物理プランが同一。書き換える効果が無い |
| `population EXCEPT サブセグメント`を`NOT EXISTS`に書き換える | 効果の有無がdialectに依存する（DuckDBでは`EXCEPT`が単純、Snowflakeでは逆） |
| 到達JOINの共通部分を別CTEに切り出す | 実装コストに見合う効果の裏付けが無い |
| `default_value`未宣言時に`LEFT JOIN`を省いて`GROUP BY`/`HAVING`にする | 実測でエンジンの最適化器が既に同等の変換を行っており、書き換える効果が無い |
| `DISTINCT`を付けない（[4. 属性サブセグメント](#属性サブセグメント)）から付けるへの切替 | 宣言違反を検知しやすくする目的と矛盾する |

同じ`dataset`と同じ`where`を持つサブセグメント群、および構文的に完全一致する集合式ノードの縮約は、最適化ではなく[3. 識別子](#識別子)の命名規則そのものが要求する必須の処理である。同じ名前を得るノードが同一の`WITH`節に複数現れる場合、CTEの定義は1つだけ書く。

`ASOF JOIN`への置換は0.0.1の対象外とする。正規形がANSI中立で実warehouseが未定のため、適用先が無い。対象dialectが決まった時点で再検討する。

---

## Complete Example

[`segment-spec.md`のComplete Example](./segment-spec.md#complete-example)（休眠リスクセグメント）と同じ入力に対する生成SQL。

```sql
WITH
  s_agg_1f2e3d4c AS (
    SELECT "p"."MEMBER_ID"
    FROM warehouse.dim_members AS "p"
    LEFT JOIN (
      SELECT "s_agg_1f2e3d4c_main"."MEMBER_ID" AS "key_MEMBER_ID",
             COUNT("s_agg_1f2e3d4c_main"."RENTAL_ID") AS "count_RENTAL_ID"
      FROM warehouse.fact_rental_progress AS "s_agg_1f2e3d4c_main"
      WHERE "s_agg_1f2e3d4c_main"."RENTAL_DATE" > CURRENT_DATE - INTERVAL '365' DAY
      GROUP BY "s_agg_1f2e3d4c_main"."MEMBER_ID"
    ) AS "a_1f2e3d4c" ON "p"."MEMBER_ID" = "a_1f2e3d4c"."key_MEMBER_ID"
    WHERE COALESCE("a_1f2e3d4c"."count_RENTAL_ID", 0) >= 20
  ),
  s_agg_edb00c07 AS (
    SELECT "p"."MEMBER_ID"
    FROM warehouse.dim_members AS "p"
    LEFT JOIN (
      SELECT "s_agg_edb00c07_main"."MEMBER_ID" AS "key_MEMBER_ID",
             COUNT("s_agg_edb00c07_main"."RENTAL_ID") AS "count_RENTAL_ID"
      FROM warehouse.fact_rental_progress AS "s_agg_edb00c07_main"
      WHERE "s_agg_edb00c07_main"."RENTAL_DATE" > CURRENT_DATE - INTERVAL '30' DAY
      GROUP BY "s_agg_edb00c07_main"."MEMBER_ID"
    ) AS "a_edb00c07" ON "p"."MEMBER_ID" = "a_edb00c07"."key_MEMBER_ID"
    WHERE COALESCE("a_edb00c07"."count_RENTAL_ID", 0) = 0
  ),
  n_intersect_4d5e6f70 AS (
    SELECT "MEMBER_ID" FROM s_agg_1f2e3d4c
    INTERSECT
    SELECT "MEMBER_ID" FROM s_agg_edb00c07
  )
SELECT "MEMBER_ID" FROM n_intersect_4d5e6f70
```

ハッシュ値（`1f2e3d4c`等）は説明用の仮の値であり、実装が計算する値とは一致しない。
