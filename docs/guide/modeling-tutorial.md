# はじめての semantic model

このチュートリアルでは、通販の会員・注文・明細・商品を宣言した semantic model を、1 データセットずつ組み立てる。データセットを足すたびに、マーケターが書くセグメントを 1 つ実行し、選ばれる会員を確かめる。

最後にできるモデルは、[はじめてのセグメント](./authoring-tutorial.md) で使うモデルと同じものになる。

---

## 準備

次の 3 つを使う。

- このリポジトリを clone したディレクトリ
- [uv](https://docs.astral.sh/uv/)
- [DuckDB の CLI](https://duckdb.org/docs/installation/)（`duckdb` コマンド）

以降のコマンドは、すべてリポジトリの直下で実行する。

### 作業用のディレクトリを作る

```sh
mkdir tutorial-model
```

### データを入れる

`tutorial-model/data.sql` を作り、次の内容を貼る。会員 6 人と、その注文・明細・商品のデータである。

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
duckdb tutorial-model/shop.duckdb < tutorial-model/data.sql
```

何も表示されなければ成功である。`Schema with name "warehouse" already exists` と出たら、2 回目の読み込みである。`tutorial-model/shop.duckdb` を消してからやり直す。

会員ごとの買い物は次のとおりである。

| 会員 | ランク | 買ったもの |
| --- | --- | --- |
| M1 | GOLD | 10 日前に DVD 2 点、20 日前に DVD 1 点 |
| M2 | GOLD | 15 日前に BOOK 5 点 |
| M3 | SILVER | 5 日前に DVD 4 点 |
| M4 | SILVER | 何も買っていない |
| M5 | GOLD | 30 日前に DVD 2 点 |
| M6 | GOLD | 200 日前に DVD 3 点 |

---

## 1. 会員だけのモデルを作る

`tutorial-model/semantic_model.yaml` を作り、次の内容を書く。データセットは会員の `dim_members` だけである。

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
```

`population_key: MEMBER_ID` が、このデータセットの 1 行が配信先の 1 人だという宣言である。

マーケターが書くセグメントとして、`tutorial-model/segment.yaml` を作る。

```yaml
version: "0.0.1"

segment:
  name: GOLD 会員
  population: dim_members
  set_expression:
    kind: attribute_subsegment
    where: {kind: predicate, field: MEMBERSHIP_TIER, op: eq, value: GOLD}
```

SQL にして、DuckDB で実行する。

```sh
uv run pickset compile --model tutorial-model/semantic_model.yaml --segment tutorial-model/segment.yaml | duckdb tutorial-model/shop.duckdb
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

会員の列だけを使う問いなら、このモデルで書ける。

---

## 2. 注文を足す

`tutorial-model/semantic_model.yaml` を次の内容に書き換える。3 つ足している。

- データセット `fact_orders`
- 注文から会員への関係 `orders_to_member`
- 注文の件数を数えるメトリック `order_count`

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

    relationships:
      - {name: orders_to_member, from: fact_orders, to: dim_members, cardinality: many_to_one,
         on: [{from: MEMBER_ID, op: eq, to: MEMBER_ID}]}

    metrics:
      - {name: order_count, dataset: fact_orders, datatype: Integer,
         expression: COUNT(fact_orders.ORDER_ID)}
```

`cardinality: many_to_one` は、注文が多側、会員が一側だという宣言である。

`tutorial-model/segment.yaml` を、注文したことがある会員を選ぶ形に書き換える。

```yaml
version: "0.0.1"

segment:
  name: 注文したことがある会員
  population: dim_members
  set_expression:
    kind: aggregate_subsegment
    dataset: fact_orders
    having: {kind: metric, name: order_count, op: gte, value: 1}
```

実行する。

```sh
uv run pickset compile --model tutorial-model/semantic_model.yaml --segment tutorial-model/segment.yaml | duckdb tutorial-model/shop.duckdb
```

```text
┌───────────┐
│ MEMBER_ID │
│  varchar  │
├───────────┤
│ M1        │
│ M2        │
│ M3        │
│ M5        │
│ M6        │
└───────────┘
```

注文の無い M4 以外の 5 人が選ばれた。

---

## 3. 注文したことがない会員を選ぶ

`tutorial-model/segment.yaml` の `having` を、件数が 0 の会員を選ぶ形に変える。

```yaml
version: "0.0.1"

segment:
  name: 注文したことがない会員
  population: dim_members
  set_expression:
    kind: aggregate_subsegment
    dataset: fact_orders
    having: {kind: metric, name: order_count, op: eq, value: 0}
```

実行する。

```sh
uv run pickset compile --model tutorial-model/semantic_model.yaml --segment tutorial-model/segment.yaml | duckdb tutorial-model/shop.duckdb
```

```text
┌───────────┐
│ MEMBER_ID │
│  varchar  │
├───────────┤
│  0 rows   │
└───────────┘
```

M4 が選ばれるはずだが、1 人も選ばれない。M4 は `fact_orders` に行を持たない。そのため `order_count` の値が 0 ではなく NULL になる。

`tutorial-model/semantic_model.yaml` の `order_count` に、`default_value: 0` を足す。

```yaml
    metrics:
      - {name: order_count, dataset: fact_orders, datatype: Integer, default_value: 0,
         expression: COUNT(fact_orders.ORDER_ID)}
```

もう一度実行する。

```sh
uv run pickset compile --model tutorial-model/semantic_model.yaml --segment tutorial-model/segment.yaml | duckdb tutorial-model/shop.duckdb
```

```text
┌───────────┐
│ MEMBER_ID │
│  varchar  │
├───────────┤
│ M4        │
└───────────┘
```

M4 が選ばれた。

`default_value` は、行を 1 つも持たない会員に当てる値である。

---

## 4. 明細と点数を足す

次は、買った点数を数えられるようにする。点数 `QTY` は明細 `fact_order_lines` の列である。

まず、点数のメトリックを注文の `fact_orders` に置いてみる。`tutorial-model/semantic_model.yaml` を次の内容に書き換える。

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

    relationships:
      - {name: orders_to_member, from: fact_orders, to: dim_members, cardinality: many_to_one,
         on: [{from: MEMBER_ID, op: eq, to: MEMBER_ID}]}
      - {name: lines_to_order, from: fact_order_lines, to: fact_orders, cardinality: many_to_one,
         on: [{from: ORDER_ID, op: eq, to: ORDER_ID}]}

    metrics:
      - {name: order_count, dataset: fact_orders, datatype: Integer, default_value: 0,
         expression: COUNT(fact_orders.ORDER_ID)}
      - {name: item_count, dataset: fact_orders, datatype: Integer, default_value: 0,
         expression: SUM(fact_order_lines.QTY)}
```

`tutorial-model/segment.yaml` を、3 点以上買った会員を選ぶ形に書き換える。

```yaml
version: "0.0.1"

segment:
  name: 3 点以上買った会員
  population: dim_members
  set_expression:
    kind: aggregate_subsegment
    dataset: fact_order_lines
    having: {kind: metric, name: item_count, op: gte, value: 3}
```

実行する。

```sh
uv run pickset compile --model tutorial-model/semantic_model.yaml --segment tutorial-model/segment.yaml | duckdb tutorial-model/shop.duckdb
```

今度は SQL が作られず、次のエラーが出る。

```text
semantic-model 検査12: semantic_model[0].metrics[1].expression
  fact_orders から fact_order_lines.QTY への経路に多側へのホップ（1:N）が含まれる
```

注文から明細へは、1 件の注文に複数の明細がある向きである。この向きに辿って数えると、注文の行が明細の数だけ増える。

`item_count` の `dataset` を、`QTY` を持つ `fact_order_lines` に直す。

```yaml
      - {name: item_count, dataset: fact_order_lines, datatype: Integer, default_value: 0,
         expression: SUM(fact_order_lines.QTY)}
```

もう一度実行する。

```sh
uv run pickset compile --model tutorial-model/semantic_model.yaml --segment tutorial-model/segment.yaml | duckdb tutorial-model/shop.duckdb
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

2 点しか買っていない M5 と、何も買っていない M4 以外が選ばれた。

メトリックの `dataset` には、式が使う列を持つデータセットを書く。セグメントの `dataset` も、この `fact_order_lines` に合わせている。

---

## 5. マーケターの頼みに応えて商品を足す

マーケターから「DVD を 3 点以上買った会員を選びたい」と頼まれた。マーケターは次のセグメントを書いた。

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

今のモデルで実行する。

```sh
uv run pickset compile --model tutorial-model/semantic_model.yaml --segment tutorial-model/segment.yaml | duckdb tutorial-model/shop.duckdb
```

```text
segment-spec 検査8: set_expression.where.field
  fact_order_lines から参照できる field に 'dim_products.CATEGORY' がありません
```

モデルに商品のデータセットが無いので、`dim_products.CATEGORY` が見つからない。

`tutorial-model/semantic_model.yaml` に、商品の `dim_products` と、明細から商品への関係 `lines_to_product` を足す。全文は次のとおりになる。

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

もう一度実行する。

```sh
uv run pickset compile --model tutorial-model/semantic_model.yaml --segment tutorial-model/segment.yaml | duckdb tutorial-model/shop.duckdb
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

BOOK を買った M2 が外れ、DVD を 3 点以上買った 3 人が選ばれた。

関係を張ると、マーケターは `dim_products.CATEGORY` のように、別のデータセットの列をセグメントに書けるようになる。

---

## 作ったもの

会員・注文・明細・商品の 4 データセットを持つ semantic model ができた。手順ごとに、マーケターが書けるようになったことは次のとおりである。

| 手順 | 足したもの | マーケターが書けるようになったこと |
| --- | --- | --- |
| 1 | `dim_members`（population） | 会員ランクで選ぶ |
| 2 | `fact_orders`、`orders_to_member`、`order_count` | 注文の件数で選ぶ |
| 3 | `order_count` の `default_value: 0` | 注文したことがない会員を選ぶ |
| 4 | `fact_order_lines`、`lines_to_order`、`item_count` | 買った点数で選ぶ |
| 5 | `dim_products`、`lines_to_product` | 商品のカテゴリで絞る |

作業に使った `tutorial-model/` ディレクトリは消してよい。

## 次に読むもの

- このモデルでセグメントを書く練習は [はじめてのセグメント](./authoring-tutorial.md) にある
- 自分のテーブルを宣言するときは [semantic model の書き方](./modeling.md) を読む。経路が 2 本になるとき、履歴を結合するとき、population に列を寄せるか決めるときの手順がある
- フィールドの定義は [`semantic-model.md`](../spec/semantic-model.md) にある
