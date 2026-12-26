# はじめてのセグメント

このチュートリアルでは、通販の会員から「最近 DVD をよく買う GOLD 会員」を選ぶセグメントを作る。条件を 1 つずつ足し、そのたびに手元の DuckDB で選ばれる会員を確かめる。最後は 6 人の会員から 1 人が残る。

---

## 準備

次の 3 つを使う。

- このリポジトリを clone したディレクトリ
- [uv](https://docs.astral.sh/uv/)
- [DuckDB の CLI](https://duckdb.org/docs/installation/)（`duckdb` コマンド）

以降のコマンドは、すべてリポジトリの直下で実行する。

### 作業用のディレクトリを作る

```sh
mkdir tutorial
```

### semantic model を置く

`tutorial/semantic_model.yaml` を作り、次の内容を貼る。会員・注文・明細・商品の 4 つのデータセットと、2 つのメトリックを宣言している。

```yaml
version: "0.0.1"

semantic_model:
  - name: ec

    datasets:
      - id: dim_members
        name: dim_members
        source: warehouse.dim_members
        population_key: MEMBER_ID
        fields:
          - {name: MEMBER_ID, expression: MEMBER_ID, datatype: String}
          - {name: MEMBERSHIP_TIER, expression: MEMBERSHIP_TIER, datatype: String}

      - id: fact_orders
        name: fact_orders
        source: warehouse.fact_orders
        fields:
          - {name: ORDER_ID, expression: ORDER_ID, datatype: String}
          - {name: MEMBER_ID, expression: MEMBER_ID, datatype: String}
          - {name: ORDER_DATE, expression: ORDER_DATE, datatype: Date}

      - id: fact_order_lines
        name: fact_order_lines
        source: warehouse.fact_order_lines
        fields:
          - {name: LINE_ID, expression: LINE_ID, datatype: String}
          - {name: ORDER_ID, expression: ORDER_ID, datatype: String}
          - {name: PRODUCT_ID, expression: PRODUCT_ID, datatype: String}
          - {name: SALES_DATE, expression: SALES_DATE, datatype: Date}
          - {name: QTY, expression: QTY, datatype: Integer}

      - id: dim_products
        name: dim_products
        source: warehouse.dim_products
        fields:
          - {name: PRODUCT_ID, expression: PRODUCT_ID, datatype: String}
          - {name: CATEGORY, expression: CATEGORY, datatype: String}

    relationships:
      - {name: orders_to_member, from: fact_orders, to: dim_members, cardinality: many_to_one,
         on: [{from: MEMBER_ID, op: eq, to: MEMBER_ID}]}
      - {name: lines_to_order, from: fact_order_lines, to: fact_orders, cardinality: many_to_one,
         on: [{from: ORDER_ID, op: eq, to: ORDER_ID}]}
      - {name: lines_to_product, from: fact_order_lines, to: dim_products, cardinality: many_to_one,
         on: [{from: PRODUCT_ID, op: eq, to: PRODUCT_ID}]}

    metrics:
      - {name: order_count, dataset: fact_orders, datatype: Integer, default_value: 0,
         expression: COUNT(fact_orders.ORDER_ID)}
      - {name: item_count, dataset: fact_order_lines, datatype: Integer, default_value: 0,
         expression: SUM(fact_order_lines.QTY)}
```

### データを入れる

`tutorial/data.sql` を作り、次の内容を貼る。日付は `CURRENT_DATE` からの日数で書いてあるので、いつ実行しても同じ結果になる。

```sql
CREATE SCHEMA warehouse;

CREATE TABLE warehouse.dim_members (MEMBER_ID VARCHAR, MEMBERSHIP_TIER VARCHAR);
INSERT INTO warehouse.dim_members VALUES
  ('M1', 'GOLD'), ('M2', 'GOLD'), ('M3', 'SILVER'),
  ('M4', 'SILVER'), ('M5', 'GOLD'), ('M6', 'GOLD');

CREATE TABLE warehouse.dim_products (PRODUCT_ID VARCHAR, CATEGORY VARCHAR);
INSERT INTO warehouse.dim_products VALUES
  ('P1', 'DVD'), ('P2', 'BOOK'), ('P3', 'DVD');

CREATE TABLE warehouse.fact_orders (ORDER_ID VARCHAR, MEMBER_ID VARCHAR, ORDER_DATE DATE);
INSERT INTO warehouse.fact_orders VALUES
  ('O1', 'M1', CURRENT_DATE - 10),
  ('O2', 'M1', CURRENT_DATE - 20),
  ('O3', 'M2', CURRENT_DATE - 15),
  ('O4', 'M3', CURRENT_DATE - 5),
  ('O5', 'M5', CURRENT_DATE - 30),
  ('O6', 'M6', CURRENT_DATE - 200);

CREATE TABLE warehouse.fact_order_lines (
  LINE_ID VARCHAR, ORDER_ID VARCHAR, PRODUCT_ID VARCHAR, SALES_DATE DATE, QTY INTEGER);
INSERT INTO warehouse.fact_order_lines VALUES
  ('L1', 'O1', 'P1', CURRENT_DATE - 10, 2),
  ('L2', 'O2', 'P3', CURRENT_DATE - 20, 1),
  ('L3', 'O3', 'P2', CURRENT_DATE - 15, 5),
  ('L4', 'O4', 'P1', CURRENT_DATE - 5, 4),
  ('L5', 'O5', 'P1', CURRENT_DATE - 30, 2),
  ('L6', 'O6', 'P3', CURRENT_DATE - 200, 3);
```

DuckDB のデータベースファイルに読み込む。

```sh
duckdb tutorial/shop.duckdb < tutorial/data.sql
```

何も表示されなければ成功である。`Schema with name "warehouse" already exists` と出たら、2 回目の読み込みである。`tutorial/shop.duckdb` を消してからやり直す。

会員が 6 人入ったことを確かめる。

```sh
duckdb tutorial/shop.duckdb -c "SELECT * FROM warehouse.dim_members"
```

```text
┌───────────┬─────────────────┐
│ MEMBER_ID │ MEMBERSHIP_TIER │
│  varchar  │     varchar     │
├───────────┼─────────────────┤
│ M1        │ GOLD            │
│ M2        │ GOLD            │
│ M3        │ SILVER          │
│ M4        │ SILVER          │
│ M5        │ GOLD            │
│ M6        │ GOLD            │
└───────────┴─────────────────┘
```

会員ごとの買い物は次のとおりである。この先の手順で、この表の会員が 1 人ずつ外れていく。

| 会員 | ランク | 買ったもの |
| --- | --- | --- |
| M1 | GOLD | 10 日前に DVD 2 点、20 日前に DVD 1 点 |
| M2 | GOLD | 15 日前に BOOK 5 点 |
| M3 | SILVER | 5 日前に DVD 4 点 |
| M4 | SILVER | 何も買っていない |
| M5 | GOLD | 30 日前に DVD 2 点 |
| M6 | GOLD | 200 日前に DVD 3 点 |

---

## 1. GOLD 会員を選ぶ

`tutorial/segment.yaml` を作り、次の内容を書く。

```yaml
version: "0.0.1"

segment:
  name: GOLD 会員
  population: dim_members
  set_expression:
    kind: attribute_subsegment
    where: {kind: predicate, field: MEMBERSHIP_TIER, op: eq, value: GOLD}
```

SQL にする。

```sh
uv run pickset compile --model tutorial/semantic_model.yaml --segment tutorial/segment.yaml
```

次の SQL が表示される。

```sql
WITH "s_attr_b23a05c3" AS (
  SELECT
    "p"."MEMBER_ID"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    "p"."MEMBERSHIP_TIER" = 'GOLD'
)
SELECT
  "s_attr_b23a05c3"."MEMBER_ID"
FROM "s_attr_b23a05c3"
```

`where` に書いた条件が、`WHERE "p"."MEMBERSHIP_TIER" = 'GOLD'` になっている。

同じコマンドの出力を DuckDB に渡して、実行する。

```sh
uv run pickset compile --model tutorial/semantic_model.yaml --segment tutorial/segment.yaml | duckdb tutorial/shop.duckdb
```

```text
┌───────────┐
│ MEMBER_ID │
│  varchar  │
├───────────┤
│ M1        │
│ M2        │
│ M5        │
│ M6        │
└───────────┘
```

GOLD の 4 人が選ばれた。行の並び順は、実行のたびに変わることがある。

`attribute_subsegment` は、会員自身の列で会員を選ぶ。

---

## 2. 3 点以上買った会員を選ぶ

次は、買った点数で選ぶ。点数を数えるメトリックは `item_count` である。

`tutorial/segment.yaml` を次の内容に書き換える。まずは、注文のデータセット `fact_orders` を `dataset` に書いてみる。

```yaml
version: "0.0.1"

segment:
  name: 3 点以上買った会員
  population: dim_members
  set_expression:
    kind: aggregate_subsegment
    dataset: fact_orders
    having: {kind: metric, name: item_count, op: gte, value: 3}
```

実行する。

```sh
uv run pickset compile --model tutorial/semantic_model.yaml --segment tutorial/segment.yaml | duckdb tutorial/shop.duckdb
```

今度は SQL が作られず、次のエラーが出る。

```text
segment-spec 検査10: set_expression.having.name
  メトリック item_count の dataset fact_order_lines が、サブセグメントの dataset fact_orders と一致しません
```

エラーは、`item_count` が `fact_order_lines` のメトリックだと言っている。`dataset` を `fact_order_lines` に直す。

```yaml
    dataset: fact_order_lines
```

もう一度実行する。

```sh
uv run pickset compile --model tutorial/semantic_model.yaml --segment tutorial/segment.yaml | duckdb tutorial/shop.duckdb
```

```text
┌───────────┐
│ MEMBER_ID │
│  varchar  │
├───────────┤
│ M1        │
│ M2        │
│ M3        │
│ M6        │
└───────────┘
```

M5 が入っていない。M5 は 2 点しか買っていない。M1 は 2 回の注文で合わせて 3 点なので入っている。

`aggregate_subsegment` の `dataset` には、`having` で使うメトリックの `dataset` を書く。

---

## 3. DVD に絞る

商品のカテゴリは、明細ではなく商品のデータセット `dim_products` の列である。`dim_products.CATEGORY` と書けば、明細から商品を辿って使える。

`tutorial/segment.yaml` に `where` を足す。

```yaml
version: "0.0.1"

segment:
  name: DVD を 3 点以上買った会員
  population: dim_members
  set_expression:
    kind: aggregate_subsegment
    dataset: fact_order_lines
    where: {kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}
    having: {kind: metric, name: item_count, op: gte, value: 3}
```

実行する。

```sh
uv run pickset compile --model tutorial/semantic_model.yaml --segment tutorial/segment.yaml | duckdb tutorial/shop.duckdb
```

```text
┌───────────┐
│ MEMBER_ID │
│  varchar  │
├───────────┤
│ M1        │
│ M3        │
│ M6        │
└───────────┘
```

M2 が外れた。M2 が買ったのは BOOK である。

---

## 4. 過去 90 日に絞る

明細の `SALES_DATE` で、過去 90 日の明細だけを数える。`where` を `and` で 2 つの条件にする。

```yaml
version: "0.0.1"

segment:
  name: 過去 90 日に DVD を 3 点以上買った会員
  population: dim_members
  set_expression:
    kind: aggregate_subsegment
    dataset: fact_order_lines
    where:
      kind: and
      nodes:
        - {kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}
        - {kind: predicate, field: SALES_DATE, op: gt,
           value: {kind: relative_date, offset: -90, unit: day}}
    having: {kind: metric, name: item_count, op: gte, value: 3}
```

`SALES_DATE` には `dim_products.` のような接頭辞が無い。`dataset` に書いた `fact_order_lines` 自身の列だからである。

実行する。

```sh
uv run pickset compile --model tutorial/semantic_model.yaml --segment tutorial/segment.yaml | duckdb tutorial/shop.duckdb
```

```text
┌───────────┐
│ MEMBER_ID │
│  varchar  │
├───────────┤
│ M1        │
│ M3        │
└───────────┘
```

M6 が外れた。M6 が DVD を買ったのは 200 日前である。

---

## 5. GOLD 会員と組み合わせる

1 の「GOLD 会員」と 4 の条件を、`intersect` で両方満たす会員にする。`nodes` の 1 つ目が 1 の内容、2 つ目が 4 の内容である。

```yaml
version: "0.0.1"

segment:
  name: DVD 新作案内
  population: dim_members
  set_expression:
    kind: intersect
    nodes:
      - kind: attribute_subsegment
        where: {kind: predicate, field: MEMBERSHIP_TIER, op: eq, value: GOLD}
      - kind: aggregate_subsegment
        dataset: fact_order_lines
        where:
          kind: and
          nodes:
            - {kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}
            - {kind: predicate, field: SALES_DATE, op: gt,
               value: {kind: relative_date, offset: -90, unit: day}}
        having: {kind: metric, name: item_count, op: gte, value: 3}
```

実行する。

```sh
uv run pickset compile --model tutorial/semantic_model.yaml --segment tutorial/segment.yaml | duckdb tutorial/shop.duckdb
```

```text
┌───────────┐
│ MEMBER_ID │
│  varchar  │
├───────────┤
│ M1        │
└───────────┘
```

M3 が外れ、M1 だけが残った。M3 は SILVER 会員である。

---

## 作ったもの

「最近 DVD をよく買う GOLD 会員」のセグメントができた。6 人の会員は、次の手順で外れていった。

| 会員 | 外れた手順 | 理由 |
| --- | --- | --- |
| M4 | 2 | 何も買っていない |
| M5 | 2 | 2 点しか買っていない |
| M2 | 3 | 買ったのが BOOK |
| M6 | 4 | DVD を買ったのが 200 日前 |
| M3 | 5 | SILVER 会員 |
| M1 | ─ | 残った |

作業に使った `tutorial/` ディレクトリは消してよい。

## 次に読むもの

- 自分の問いを書くときは [セグメントの書き方](./authoring.md) を読む。起点の選び方と、書けない形の逃がし方がある
- フィールドの定義は [`segment-spec.md`](../spec/segment-spec.md) にある
- このチュートリアルの semantic model を 1 から組み立てる手順は [はじめての semantic model](./modeling-tutorial.md) にある
