# セグメントの書き方

問いからセグメント仕様の YAML を組み立てる手順を、例で示す。

各フィールドの定義は [`segment-spec.md`](../spec/segment-spec.md) にある。このガイドは定義を繰り返さない。

## Table of Contents

1. [例に使うモデル](#例に使うモデル)
2. [起点を選ぶ](#起点を選ぶ)
3. [別のデータセットの列で絞る](#別のデータセットの列で絞る)
4. [配信してはいけない人を外す](#配信してはいけない人を外す)
5. [書けない形と逃がし方](#書けない形と逃がし方)
6. [同じ集合を 2 通りに書ける場面](#同じ集合を-2-通りに書ける場面)
7. [dialect を移すとき](#dialect-を移すとき)

書いた YAML は、次のコマンドで SQL にできる。検査で落ちたときは、検査の番号と理由が標準エラーに出る。

```sh
pickset compile --model semantic_model.yaml --segment segment.yaml
```

---

## 例に使うモデル

通販の会員・注文・明細・商品・配送を宣言した semantic model を使う。

```mermaid
flowchart LR
    DM["dim_members<br/>会員（population）"]
    FO["fact_orders<br/>注文"]
    FOL["fact_order_lines<br/>明細"]
    DP["dim_products<br/>商品"]
    FS["fact_shipments<br/>配送"]
    FO -->|"N:1"| DM
    FOL -->|"N:1"| FO
    FOL -->|"N:1"| DP
    FS -->|"N:1"| FO
```

| データセット | 1 行が表すもの | 主な列 |
| --- | --- | --- |
| `dim_members` | 会員 1 人 | `MEMBER_ID`、`MEMBERSHIP_TIER` |
| `fact_orders` | 注文 1 件 | `ORDER_ID`、`MEMBER_ID`、`ORDER_DATE`、`CHANNEL`、`AMOUNT`（注文の合計金額） |
| `fact_order_lines` | 注文の中の商品 1 種類 | `ORDER_ID`、`PRODUCT_ID`、`SALES_DATE`、`QTY`（点数）、`AMOUNT`（明細の金額） |
| `dim_products` | 商品 1 つ | `PRODUCT_ID`、`CATEGORY`、`PRICE` |
| `fact_shipments` | 配送 1 回 | `ORDER_ID`、`STATUS`、`SHIPPED_DATE` |

メトリックは次の 5 つを宣言している。どれも `default_value: 0` を持つ。

| メトリック | `dataset` | 式 | 意味 |
| --- | --- | --- | --- |
| `order_count` | `fact_orders` | `COUNT(fact_orders.ORDER_ID)` | 注文の件数 |
| `order_amount` | `fact_orders` | `SUM(fact_orders.AMOUNT)` | 注文の合計金額 |
| `item_count` | `fact_order_lines` | `SUM(fact_order_lines.QTY)` | 買った点数 |
| `line_amount` | `fact_order_lines` | `SUM(fact_order_lines.AMOUNT)` | 明細の合計金額 |
| `list_price_total` | `fact_order_lines` | `SUM(dim_products.PRICE * fact_order_lines.QTY)` | 商品単価 × 点数の合計 |

<details>
<summary>semantic model の全文</summary>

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
          - {name: CHANNEL, expression: CHANNEL, datatype: String}
          - {name: AMOUNT, expression: AMOUNT, datatype: Integer}

      - id: fact_order_lines
        name: fact_order_lines
        source: warehouse.fact_order_lines
        fields:
          - {name: LINE_ID, expression: LINE_ID, datatype: String}
          - {name: ORDER_ID, expression: ORDER_ID, datatype: String}
          - {name: PRODUCT_ID, expression: PRODUCT_ID, datatype: String}
          - {name: SALES_DATE, expression: SALES_DATE, datatype: Date}
          - {name: QTY, expression: QTY, datatype: Integer}
          - {name: AMOUNT, expression: AMOUNT, datatype: Integer}

      - id: dim_products
        name: dim_products
        source: warehouse.dim_products
        fields:
          - {name: PRODUCT_ID, expression: PRODUCT_ID, datatype: String}
          - {name: CATEGORY, expression: CATEGORY, datatype: String}
          - {name: PRICE, expression: PRICE, datatype: Integer}

      - id: fact_shipments
        name: fact_shipments
        source: warehouse.fact_shipments
        fields:
          - {name: SHIPMENT_ID, expression: SHIPMENT_ID, datatype: String}
          - {name: ORDER_ID, expression: ORDER_ID, datatype: String}
          - {name: STATUS, expression: STATUS, datatype: String}
          - {name: SHIPPED_DATE, expression: SHIPPED_DATE, datatype: Date}

    relationships:
      - {name: orders_to_member, from: fact_orders, to: dim_members, cardinality: many_to_one,
         on: [{from: MEMBER_ID, op: eq, to: MEMBER_ID}]}
      - {name: lines_to_order, from: fact_order_lines, to: fact_orders, cardinality: many_to_one,
         on: [{from: ORDER_ID, op: eq, to: ORDER_ID}]}
      - {name: lines_to_product, from: fact_order_lines, to: dim_products, cardinality: many_to_one,
         on: [{from: PRODUCT_ID, op: eq, to: PRODUCT_ID}]}
      - {name: shipments_to_order, from: fact_shipments, to: fact_orders, cardinality: many_to_one,
         on: [{from: ORDER_ID, op: eq, to: ORDER_ID}]}

    metrics:
      - {name: order_count, dataset: fact_orders, datatype: Integer, default_value: 0,
         expression: COUNT(fact_orders.ORDER_ID)}
      - {name: order_amount, dataset: fact_orders, datatype: Integer, default_value: 0,
         expression: SUM(fact_orders.AMOUNT)}
      - {name: item_count, dataset: fact_order_lines, datatype: Integer, default_value: 0,
         expression: SUM(fact_order_lines.QTY)}
      - {name: line_amount, dataset: fact_order_lines, datatype: Integer, default_value: 0,
         expression: SUM(fact_order_lines.AMOUNT)}
      - {name: list_price_total, dataset: fact_order_lines, datatype: Integer, default_value: 0,
         expression: SUM(dim_products.PRICE * fact_order_lines.QTY)}
```

</details>

以降の YAML は `set_expression` の中身だけを示す。前後は次の形で共通である。

```yaml
version: "0.0.1"

segment:
  name: <セグメント名>
  population: dim_members
  set_expression:
    <ここに入る>
```

---

## 起点を選ぶ

**`aggregate_subsegment` の `dataset` には、`having` で使うメトリックの `dataset` を書く**。起点はメトリックを選んだ時点で決まる。

起点とは、述語の列を探し始めるデータセットである。`aggregate_subsegment` では `dataset` が起点になる。修飾を省いた `field: AMOUNT` は起点の列を指す。

メトリックと違う `dataset` を書くと、検査 10 で落ちる。

```text
segment-spec 検査10: set_expression.having.name
  メトリック item_count の dataset fact_order_lines が、サブセグメントの dataset fact_orders と一致しません
```

### メトリックは「何を数えるか」で選ぶ

似た問いでも、数えるものが違えばメトリックが変わる。メトリックが変われば起点も変わる。

| 問い | 数えるもの | メトリック | 起点 |
| --- | --- | --- | --- |
| 過去 90 日に DVD カテゴリの商品を 3 点以上買った会員 | 点数 | `item_count` | `fact_order_lines` |
| 過去 90 日に 1 万円超の注文を 3 件した会員 | 注文の件数 | `order_count` | `fact_orders` |

「過去 90 日に DVD カテゴリの商品を 3 点以上買った会員」。

```yaml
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

「過去 90 日に 1 万円超の注文を 3 件した会員」。

```yaml
kind: aggregate_subsegment
dataset: fact_orders
where:
  kind: and
  nodes:
    - {kind: predicate, field: AMOUNT, op: gt, value: 10000}
    - {kind: predicate, field: ORDER_DATE, op: gt,
       value: {kind: relative_date, offset: -90, unit: day}}
having: {kind: metric, name: order_count, op: gte, value: 3}
```

### 起点を決めたあとの `where`

`where` には、起点と別のデータセットの列も書ける。書き方は[別のデータセットの列で絞る](#別のデータセットの列で絞る)にある。

5 つの問いで、起点と `where` の組み合わせを示す。

| # | 問い | メトリック | 起点 | `where` で使う別のデータセット |
| --- | --- | --- | --- | --- |
| 1 | DVD カテゴリの購入金額が 5 万円超 | `line_amount` | `fact_order_lines` | `dim_products` |
| 2 | 商品単価 × 点数の合計が 5 万円超 | `list_price_total` | `fact_order_lines` | なし |
| 3 | 買った点数の合計が 3 以上 | `item_count` | `fact_order_lines` | なし |
| 4 | DVD を含む注文の合計金額が 10 万円超 | `order_amount` | `fact_orders` | `dim_products`（明細を経由する） |
| 5 | Web 注文での DVD 購入金額が 5 万円超 | `line_amount` | `fact_order_lines` | `fact_orders` と `dim_products` |

4 は、`where` が明細の先の商品を見ていても書ける。メトリック `order_amount` が起点 `fact_orders` の列だけを集計するためである。

```yaml
# 1. DVD カテゴリの購入金額が 5 万円超
kind: aggregate_subsegment
dataset: fact_order_lines
where: {kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}
having: {kind: metric, name: line_amount, op: gt, value: 50000}
```

```yaml
# 2. 商品単価 × 点数の合計が 5 万円超
kind: aggregate_subsegment
dataset: fact_order_lines
having: {kind: metric, name: list_price_total, op: gt, value: 50000}
```

```yaml
# 3. 買った点数の合計が 3 以上
kind: aggregate_subsegment
dataset: fact_order_lines
having: {kind: metric, name: item_count, op: gte, value: 3}
```

```yaml
# 4. DVD を含む注文の合計金額が 10 万円超
kind: aggregate_subsegment
dataset: fact_orders
where: {kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}
having: {kind: metric, name: order_amount, op: gt, value: 100000}
```

```yaml
# 5. Web 注文での DVD 購入金額が 5 万円超
kind: aggregate_subsegment
dataset: fact_order_lines
where:
  kind: and
  nodes:
    - {kind: predicate, field: "fact_orders.CHANNEL", op: eq, value: web}
    - {kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}
having: {kind: metric, name: line_amount, op: gt, value: 50000}
```

### 使いたいメトリックが無いとき

データチームにメトリックの宣言を頼む。セグメント仕様の側でメトリックを宣言する場所は無い。データチーム側の手順は [semantic model の書き方](./modeling.md#メトリックを宣言する) にある。

急ぐときは `having` のエスケープハッチで集約式を直接書ける。`{{ }}` タグで参照できるのは起点の列だけである。

```yaml
kind: aggregate_subsegment
dataset: fact_order_lines
having: {kind: sql, expression: "COUNT(DISTINCT {{ PRODUCT_ID }}) >= 5"}
```

明細が 1 行も無い会員は、`default_value` を書かないと常に除かれる。`COUNT(...) = 0` のように 0 件の会員を入れたい式では、`default_value: true` を書く。

---

## 別のデータセットの列で絞る

**`<データセット id>.<field 名>` と書けば、起点と別のデータセットの列を述語に使える**。経路は semantic model の関係から自動で決まる。経路を書く場所は無い。

```yaml
{kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}
```

左側はデータセットの `id` である。`name` ではない。修飾を省いた `field: CATEGORY` は起点の列を指す。

### 辿る向きで意味が変わる

起点から見て、相手が 1 行に決まるか、複数行ありうるかで述語の意味が変わる。

| 向き | 例（起点 → 相手） | 述語の意味 |
| --- | --- | --- |
| 一側へ（相手は 1 行以下） | `fact_order_lines` → `dim_products` | その明細の商品が DVD である |
| 多側へ（相手は 0 行以上） | `fact_orders` → `fact_order_lines` | DVD の明細を**1 つ以上含む**注文である |

一側へ辿った先の列は、起点の列と同じ感覚で使える。

多側へ辿った先の列は「条件に合う相手が 1 つ以上ある」という意味になる。上の表の 4（DVD を含む注文の合計金額）がこの形である。

### `attribute_subsegment` から多側へ辿る

`attribute_subsegment` の起点は population である。population から多側へ辿ると「条件に合う行を 1 つ以上持つ会員」になる。

```yaml
# 1 万円超の注文を 1 件以上した会員
kind: attribute_subsegment
where: {kind: predicate, field: "fact_orders.AMOUNT", op: gt, value: 10000}
```

### 多側への到達を `not` で包むときの注意

**多側へ辿った先の列を使う述語を `not` で包むと、「条件に合わない相手が 1 つ以上ある」になる**。「条件に合う相手が 1 つも無い」にはならない。

```yaml
# 1 万円超「でない」注文を 1 件以上した会員
kind: attribute_subsegment
where:
  kind: not
  node: {kind: predicate, field: "fact_orders.AMOUNT", op: gt, value: 10000}
```

「1 万円超の注文が 1 件も無い会員」を書くなら、件数が 0 であることを `having` で書く。

```yaml
# 1 万円超の注文が 1 件も無い会員
kind: aggregate_subsegment
dataset: fact_orders
where: {kind: predicate, field: AMOUNT, op: gt, value: 10000}
having: {kind: metric, name: order_count, op: eq, value: 0}
```

2 つの結果は次のデータで食い違う。

| 会員 | 注文 | `not` で包んだ形 | `having` で 0 件の形 |
| --- | --- | --- | --- |
| M1 | 20,000 円と 5,000 円 | 入る（5,000 円の注文がある） | 入らない |
| M2 | 3,000 円 | 入る | 入る |
| M3 | 15,000 円 | 入らない | 入らない |
| M4 | 注文なし | 入らない（注文が無い） | 入る |
| M5 | 注文なし | 入らない（注文が無い） | 入る |

### 右辺にも書ける

`{kind: field}` の `name` にも同じ記法が使える。

```yaml
# 注文の合計金額より高い単価の商品を含む注文をした会員
kind: aggregate_subsegment
dataset: fact_orders
where:
  kind: predicate
  field: AMOUNT
  op: lt
  value: {kind: field, name: "dim_products.PRICE"}
having: {kind: metric, name: order_count, op: gte, value: 1}
```

### 検査で落ちる書き方

| 書き方 | 落ちる検査 | 対処 |
| --- | --- | --- |
| `"fact_orders.dim_products.CATEGORY"`（ドットが 2 個） | 検査 4 | 経路は書かない。`"dim_products.CATEGORY"` と書く |
| `id` の綴り違い（`"dim_product.CATEGORY"`） | 検査 6 / 8 | エラーに出る候補から選ぶ |
| 一側へ辿ったあとで多側へ辿る（起点 `fact_order_lines` から `fact_shipments`） | 検査 15 | [書けない形と逃がし方](#書けない形と逃がし方) |
| 1 つの述語で、経路が分かれた先の 2 つのデータセットを比べる | 検査 14 | [書けない形と逃がし方](#書けない形と逃がし方) |

検査 6 のエラーは、参照できる列の候補を出す。

```text
segment-spec 検査6: set_expression.where.field
  dim_members から参照できる field に 'dim_product.CATEGORY' がありません。候補: dim_products.CATEGORY, dim_products.PRICE, dim_products.PRODUCT_ID
```

---

## 配信してはいけない人を外す

**配信してはいけない人は、`except` で外す**。`nodes` の先頭が残す側のノードで、2 つ目以降が外す側のノードである。`except` の定義は [`segment-spec.md` の Set Expressions](../spec/segment-spec.md#set-expressions) にある。

### 例に足す列とデータセット

この節では、通販モデルに次の列とデータセットを足す。

| データセット | 1 行が表すもの | 足す列 |
| --- | --- | --- |
| `dim_members` | 会員 1 人 | `EMAIL_OPT_OUT`（メール配信を拒否していれば true） |
| `fact_deliveries`（新規） | 配信 1 回 | `DELIVERY_ID`、`MEMBER_ID`、`CAMPAIGN_ID`、`SENT_DATE` |

```yaml
    datasets:
      - id: dim_members
        # ...
        fields:
          # ...
          - {name: EMAIL_OPT_OUT, expression: EMAIL_OPT_OUT, datatype: Boolean}

      - id: fact_deliveries
        name: fact_deliveries
        source: warehouse.fact_deliveries
        fields:
          - {name: DELIVERY_ID, expression: DELIVERY_ID, datatype: String}
          - {name: MEMBER_ID, expression: MEMBER_ID, datatype: String}
          - {name: CAMPAIGN_ID, expression: CAMPAIGN_ID, datatype: String}
          - {name: SENT_DATE, expression: SENT_DATE, datatype: Date}

    relationships:
      # ...
      - {name: deliveries_to_member, from: fact_deliveries, to: dim_members, cardinality: many_to_one,
         on: [{from: MEMBER_ID, op: eq, to: MEMBER_ID}]}
```

### 外す側のノードを並べる

「過去 90 日に注文した GOLD 会員から、メール配信を拒否した会員と、過去 30 日にキャンペーン C100 の案内を送った会員を外す」。

```yaml
kind: except
nodes:
  # 残す側: 過去 90 日に注文した GOLD 会員
  - kind: attribute_subsegment
    where:
      kind: and
      nodes:
        - {kind: predicate, field: MEMBERSHIP_TIER, op: eq, value: GOLD}
        - {kind: predicate, field: "fact_orders.ORDER_DATE", op: gte, value: {kind: relative_date, offset: -90, unit: day}}
  # 外す側: メール配信を拒否した会員
  - kind: attribute_subsegment
    where: {kind: predicate, field: EMAIL_OPT_OUT, op: eq, value: true}
  # 外す側: 過去 30 日に C100 の案内を送った会員
  - kind: attribute_subsegment
    where:
      kind: and
      nodes:
        - {kind: predicate, field: "fact_deliveries.CAMPAIGN_ID", op: eq, value: C100}
        - {kind: predicate, field: "fact_deliveries.SENT_DATE", op: gte, value: {kind: relative_date, offset: -30, unit: day}}
```

外す側のノードは、`union` で 1 つにまとめても同じ集合になる。

```yaml
kind: except
nodes:
  - <残す側のノード>
  - kind: union
    nodes:
      - <メール配信を拒否した会員>
      - <過去 30 日に C100 の案内を送った会員>
```

### 外す側のノードには、外したい人を書く

**外す側のノードには「該当する人」を書く**。「該当しない人」を書くと、`except` は逆の向きに効く。

次の書き方は、メール配信を拒否して**いない**会員を外す。残るのは、拒否した会員である。

```yaml
# 誤り: 外す側に「拒否していない会員」を書いている
- kind: attribute_subsegment
  where: {kind: predicate, field: EMAIL_OPT_OUT, op: eq, value: false}
```

既配信の側も「C100 を送った会員」と書く。「C100 を送っていない会員」を `not` で包んで書くと、[多側への到達を `not` で包むときの注意](#多側への到達を-not-で包むときの注意) の形にもなる。

### 拒否の登録が NULL の会員も外す

`EMAIL_OPT_OUT eq true` は、`EMAIL_OPT_OUT` が NULL の会員を外さない。拒否の登録が不明な会員も外すなら、外す側のノードに `is_null` を足す。

```yaml
# 外す側: メール配信を拒否した会員と、拒否の登録が不明な会員
- kind: attribute_subsegment
  where:
    kind: or
    nodes:
      - {kind: predicate, field: EMAIL_OPT_OUT, op: eq, value: true}
      - {kind: predicate, field: EMAIL_OPT_OUT, op: is_null}
```

### 結果を比べる

次の 3 つの書き方を、同じデータで比べる。

- A: [外す側のノードを並べる](#外す側のノードを並べる) の例
- B: A の「メール配信を拒否した会員」を、`is_null` を足したノードに替える
- C: A の「メール配信を拒否した会員」を、誤りの例（`EMAIL_OPT_OUT eq false`）に替える

| 会員 | 会員ランク | 最後の注文 | `EMAIL_OPT_OUT` | 配信 | A | B | C |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M1 | GOLD | 10 日前 | false | なし | 入る | 入る | **入らない** |
| M2 | GOLD | 10 日前 | true | なし | 入らない | 入らない | **入る** |
| M3 | GOLD | 10 日前 | false | C100 を 10 日前 | 入らない | 入らない | 入らない |
| M4 | GOLD | 10 日前 | false | C100 を 60 日前、C200 を 5 日前 | 入る | 入る | **入らない** |
| M5 | GOLD | 10 日前 | NULL | なし | 入る | **入らない** | 入る |
| M6 | SILVER | 10 日前 | false | なし | 入らない | 入らない | 入らない |
| M7 | GOLD | 200 日前 | false | なし | 入らない | 入らない | 入らない |

C では、メール配信を拒否した M2 が残る。拒否していない M1 と M4 は外れる。

---

## 書けない形と逃がし方

**次の 3 つの問いは、標準の構造では書けない**。どれも `where` のエスケープハッチ `{kind: sql}` に逃がす。

| 問い | 書けない理由 |
| --- | --- |
| 3 品以上入っている注文を 5 件以上した会員 | 集約を 2 段重ねる必要がある |
| 配送済みの注文について、買った点数の合計が 3 以上の会員 | メトリックと述語が、別々の子のデータセットを要る |
| 配送日より後に追加された明細を含む注文をした会員 | 1 つの述語で、経路が分かれた先の 2 つのデータセットを比べる |

エスケープハッチの中では、場所によって使う名前が違う。

| 書く場所 | 使う名前 | 例 |
| --- | --- | --- |
| 起点の列（`{{ }}` タグの中） | field の `name` | `{{ ORDER_ID }}` |
| サブクエリの `FROM` のテーブル | データセットの `source` | `warehouse.fact_order_lines` |
| サブクエリの中の列 | field の `expression`（物理列名） | `l.QTY` |

例のモデルは `name` と `expression` が同じなので、違いが見えない。`name: QUANTITY`、`expression: QTY` のモデルでは、サブクエリに `l.QUANTITY` と書くと compile は通る。実行すると warehouse がエラーを返す。

式の意味と型は検査されない。検査されるのは SQL として構文が通るかだけである。

詳しい規則は [`segment-spec.md` の Escape Hatches](../spec/segment-spec.md#escape-hatches) にある。

### 集約を 2 段重ねる問い

「3 品以上入っている注文を 5 件以上した会員」。注文ごとに点数の合計を出し、その注文を数える。`having` は 1 段しか書けない。

注文ごとの点数の合計を、`where` のサブクエリで出す。

```yaml
kind: aggregate_subsegment
dataset: fact_orders
where:
  kind: sql
  expression: >-
    (SELECT SUM(l.QTY) FROM warehouse.fact_order_lines AS l
     WHERE l.ORDER_ID = {{ ORDER_ID }}) >= 3
having: {kind: metric, name: order_count, op: gte, value: 5}
```

### メトリックと述語が別々の子を要る問い

「配送済みの注文について、買った点数の合計が 3 以上の会員」。点数は明細の列で、配送済みかどうかは配送の列である。明細と配送は、どちらも注文から多側へ辿った先にある。

起点をどちらに置いても検査で落ちる。

```text
# 起点を fact_order_lines に置く。明細 → 注文 → 配送は、一側へ辿ってから多側へ辿る経路になる
segment-spec 検査15: set_expression.where.field
  fact_shipments への経路が (1:N)* → (N:1)* の形になっていません

# 起点を fact_orders に置く。item_count は fact_order_lines のメトリックである
segment-spec 検査10: set_expression.having.name
  メトリック item_count の dataset fact_order_lines が、サブセグメントの dataset fact_orders と一致しません
```

起点を明細に置き、配送の条件をサブクエリで書く。

```yaml
kind: aggregate_subsegment
dataset: fact_order_lines
where:
  kind: sql
  expression: >-
    EXISTS (SELECT 1 FROM warehouse.fact_shipments AS s
            WHERE s.ORDER_ID = {{ ORDER_ID }} AND s.STATUS = 'delivered')
having: {kind: metric, name: item_count, op: gte, value: 3}
```

### 経路が分かれた先の 2 つのデータセットを比べる問い

「配送日より後に追加された明細を含む注文をした会員」。起点 `fact_orders` から、明細と配送の 2 方向に多側へ辿る。

```yaml
# 検査 14 で落ちる
where:
  kind: predicate
  field: "fact_order_lines.SALES_DATE"
  op: gt
  value: {kind: field, name: "fact_shipments.SHIPPED_DATE"}
```

```text
segment-spec 検査14: set_expression.where
  fact_order_lines と fact_shipments への多側へのホップの並びが入れ子になっていません。経路が分かれた先の2つのデータセットは、1つの述語で名指しできません
```

どの明細とどの配送を対応させるかを書く場所が無い。そのため、この述語は検査で落ちる。エスケープハッチのタグで 2 つを名指ししても、同じ検査 14 で落ちる。

対応のさせ方をサブクエリの `JOIN` で自分で書く。次の例は「同じ注文の明細と配送」を対応させている。

```yaml
kind: aggregate_subsegment
dataset: fact_orders
where:
  kind: sql
  expression: >-
    EXISTS (SELECT 1 FROM warehouse.fact_order_lines AS l
            JOIN warehouse.fact_shipments AS s ON s.ORDER_ID = l.ORDER_ID
            WHERE l.ORDER_ID = {{ ORDER_ID }} AND l.SALES_DATE > s.SHIPPED_DATE)
having: {kind: metric, name: order_count, op: gte, value: 1}
```

---

## 同じ集合を 2 通りに書ける場面

次の 2 組は、どちらの書き方でもよい。コンパイラはどちらかに書き換えない。2 組目だけは、同じ集合になる条件がある。

### 属性サブセグメントから多側へ辿る形と、件数 1 以上の形

この 2 つは常に同じ集合を返す。

```yaml
# A. attribute_subsegment から多側へ辿って fact_orders に届く
kind: attribute_subsegment
where: {kind: predicate, field: "fact_orders.AMOUNT", op: gt, value: 10000}
```

```yaml
# B. aggregate_subsegment で件数が 1 以上
kind: aggregate_subsegment
dataset: fact_orders
where: {kind: predicate, field: AMOUNT, op: gt, value: 10000}
having: {kind: metric, name: order_count, op: gte, value: 1}
```

A はメトリックが無くても書ける。B は件数の閾値を 1 から 3 に変えるだけで「3 件以上」にできる。

### 集約の `where` で会員の列を使う形と、`intersect` で分ける形

**`having` が「0 件」「0 円」の会員を通さないなら、この 2 つは同じ集合を返す**。`gte 1` や `gt 50000` がこれに当たる。

```yaml
# A. 集約の where から一側へ辿って dim_members に届く
kind: aggregate_subsegment
dataset: fact_orders
where:
  kind: and
  nodes:
    - {kind: predicate, field: AMOUNT, op: gt, value: 10000}
    - {kind: predicate, field: "dim_members.MEMBERSHIP_TIER", op: eq, value: GOLD}
having: {kind: metric, name: order_count, op: gte, value: 1}
```

```yaml
# B. intersect で会員の条件を分ける
kind: intersect
nodes:
  - kind: attribute_subsegment
    where: {kind: predicate, field: MEMBERSHIP_TIER, op: eq, value: GOLD}
  - kind: aggregate_subsegment
    dataset: fact_orders
    where: {kind: predicate, field: AMOUNT, op: gt, value: 10000}
    having: {kind: metric, name: order_count, op: gte, value: 1}
```

`having` が `eq 0` や `lt 3` のように 0 件の会員を通すときは、B で書く。A では GOLD でない会員も入る。GOLD でない会員は、`where` で注文がすべて除かれて 0 件になるためである。

「1 万円超の注文が 1 件も無い GOLD 会員」を `having: {..., op: eq, value: 0}` で書いた場合の結果を示す。

| 会員 | 会員ランク | 注文 | A | B |
| --- | --- | --- | --- | --- |
| M1 | GOLD | 20,000 円と 5,000 円 | 入らない | 入らない |
| M2 | GOLD | 3,000 円 | 入る | 入る |
| M3 | SILVER | 15,000 円 | **入る** | 入らない |
| M4 | SILVER | 注文なし | **入る** | 入らない |
| M5 | GOLD | 注文なし | 入る | 入る |

---

## dialect を移すとき

semantic model を別の warehouse に移すときは、次の手順でセグメント仕様を移す。ツールによる自動変換は無い。

1. セグメント仕様のファイルを、移行先の dialect 用に複製する
2. 複製したファイルで、`where` と `having` の `{kind: sql}` をすべて探す
3. `expression` を移行先の dialect の SQL に書き直す。関数名・日付の演算・`FILTER (WHERE ...)` の可否が dialect で変わる
4. サブクエリの中の物理テーブル名（`warehouse.fact_order_lines` など）を、移行先の名前に直す
5. `pickset compile` を通し、生成された SQL を移行先の warehouse で実行して確かめる

`{kind: sql}` を使っていないセグメント仕様は、書き直す箇所が無い。

`pickset compile` が確かめるのは構文だけである。移行先で使えない関数が残っていても、compile は通る。

`fields[].expression` の書き直しは semantic model を書く人の作業である。0.0.1 では `dialect` に書ける値がまだ無い。
