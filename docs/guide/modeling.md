# semantic model の書き方

pickset が読む semantic model を宣言する手順を、例で示す。セグメントを書く人が問いをそのまま YAML にできるかは、ここでの宣言で決まる。

各フィールドの定義は [`semantic-model.md`](../spec/semantic-model.md) にある。このガイドは定義を繰り返さない。セグメントを書く側の手順は [セグメントの書き方](./authoring.md) にある。

## Table of Contents

1. [例に使うモデル](#例に使うモデル)
2. [population を宣言する](#population-を宣言する)
3. [関係を宣言する](#関係を宣言する)
4. [population への関わり方が 2 つあるとき](#population-への関わり方が-2-つあるとき)
5. [履歴を持つテーブルを結合する](#履歴を持つテーブルを結合する)
6. [メトリックを宣言する](#メトリックを宣言する)
7. [名前を付ける](#名前を付ける)
8. [population に列を寄せるか決める](#population-に列を寄せるか決める)
9. [dialect を移すとき](#dialect-を移すとき)

ここに書く宣言の仕方は推奨である。検査で落ちる宣言には、その検査の番号とエラー文を添えた。番号が無いものは、守らなくても compile は通る。

宣言したモデルは、セグメント仕様と一緒に compile すると検査される。

```sh
pickset compile --model semantic_model.yaml --segment segment.yaml
```

---

## 例に使うモデル

[セグメントの書き方](./authoring.md#例に使うモデル) と同じ通販のモデルを使う。全文はそちらにある。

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

---

## population を宣言する

**配信先の 1 単位を 1 行に持つデータセットに、`population_key` を書く**。例では会員 1 人が 1 行の `dim_members` である。

```yaml
- id: dim_members
  name: dim_members
  source: warehouse.dim_members
  population_key: MEMBER_ID
  fields:
    - {name: MEMBER_ID, expression: MEMBER_ID, datatype: String}
    - {name: MEMBERSHIP_TIER, expression: MEMBERSHIP_TIER, datatype: String}
```

`population_key` は単一列である。キーが複数列にまたがるときは、サロゲートキーを 1 列で作る view を用意し、その view を `source` にする。計算で作る列も同じく view で作る。`fields[].expression` には物理列名しか書けない。

population は、`population_key` ごとに基準時刻の 1 行だけを持つ。会員ランクのように履歴を持つ属性は、population に履歴の行を持たせない。履歴は別のデータセットにする（[履歴を持つテーブルを結合する](#履歴を持つテーブルを結合する)）。

---

## 関係を宣言する

**関係ごとに、どちらが多側かを `cardinality` に書く**。`from` と `to` の順序では多側が決まらない。

```yaml
- {name: orders_to_member, from: fact_orders, to: dim_members, cardinality: many_to_one,
   on: [{from: MEMBER_ID, op: eq, to: MEMBER_ID}]}
```

population の `population_key` に向かう関係を `one_to_many` と書くと、検査 9 で落ちる。

```text
semantic-model 検査9: semantic_model[0].relationships[0].cardinality
  to の population_key を指す関係の cardinality が one_to_many（many_to_one か one_to_one でなければならない）
```

### 多対多はブリッジ表に分ける

`cardinality` に `many_to_many` は書けない。検査 3 で落ちる。

```text
semantic-model 検査3: semantic_model[0].relationships[2].cardinality
  cardinality が enum に含まれない: 'many_to_many'
```

会員と興味カテゴリのような多対多は、対応表を 1 つのデータセットとして宣言する。対応表から両側へ `many_to_one` を 1 本ずつ張る。

```yaml
datasets:
  - id: bridge_member_interests
    name: bridge_member_interests
    source: warehouse.bridge_member_interests
    fields:
      - {name: MEMBER_ID, expression: MEMBER_ID, datatype: String}
      - {name: INTEREST_ID, expression: INTEREST_ID, datatype: String}

relationships:
  - {name: interests_to_member, from: bridge_member_interests, to: dim_members,
     cardinality: many_to_one, on: [{from: MEMBER_ID, op: eq, to: MEMBER_ID}]}
  - {name: interests_to_interest, from: bridge_member_interests, to: dim_interests,
     cardinality: many_to_one, on: [{from: INTEREST_ID, op: eq, to: INTEREST_ID}]}
```

セグメントを書く人は、`attribute_subsegment` で `{kind: predicate, field: "dim_interests.NAME", op: eq, value: 映画}` と書ける。意味は「興味カテゴリに映画を含む会員」になる。

### 結合で行が増えないことは確かめられない

`many_to_one` と宣言した関係の `to` 側に、同じキーの行が 2 行以上あっても検査では落ちない。データを見ないと分からないためである。

行が増えると、メトリックが二重に数えられる。`to` 側のキーが一意であることは、データ側で保証する。

---

## population への関わり方が 2 つあるとき

**同じテーブルに 2 つの経路で届くなら、経路の数だけデータセットを宣言する**。物理テーブルは 1 つのままでよい。

返品 `fact_returns` を足す例で示す。返品は注文に紐づき、返した商品にも紐づく。商品のデータセットを `dim_products` 1 つで済ませると、検査 8 で落ちる。

```yaml
# 検査 8 で落ちる
- {name: returns_to_order, from: fact_returns, to: fact_orders, cardinality: many_to_one,
   on: [{from: ORDER_ID, op: eq, to: ORDER_ID}]}
- {name: returns_to_product, from: fact_returns, to: dim_products, cardinality: many_to_one,
   on: [{from: PRODUCT_ID, op: eq, to: PRODUCT_ID}]}
```

```text
semantic-model 検査8: semantic_model[0].datasets[2]
  データセット fact_order_lines から population への単純路が合計 2 本ある（1 本でなければならない）
```

`fact_order_lines` から population へ、2 本の経路ができている。明細 → 注文 → 会員と、明細 → 商品 → 返品 → 注文 → 会員である。

返品された商品を、別のデータセットとして宣言する。`source` は同じ `warehouse.dim_products` である。

```yaml
datasets:
  - id: dim_products_returned
    name: dim_products_returned
    source: warehouse.dim_products
    fields:
      - {name: PRODUCT_ID, expression: PRODUCT_ID, datatype: String}
      - {name: CATEGORY, expression: CATEGORY, datatype: String}

relationships:
  - {name: returns_to_order, from: fact_returns, to: fact_orders, cardinality: many_to_one,
     on: [{from: ORDER_ID, op: eq, to: ORDER_ID}]}
  - {name: returns_to_product, from: fact_returns, to: dim_products_returned,
     cardinality: many_to_one, on: [{from: PRODUCT_ID, op: eq, to: PRODUCT_ID}]}
```

セグメントを書く人は、`dim_products.CATEGORY`（買った商品）と `dim_products_returned.CATEGORY`（返した商品）を書き分けられるようになる。

---

## 履歴を持つテーブルを結合する

**有効期間を持つ履歴テーブルは、`on` に期間の条件を並べて結合する**。商品カテゴリの履歴を、明細の販売日の時点で結合する例である。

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

どの列の時点で結合するかは、この宣言で決まる。セグメントを書く人は時点を選べない。

### 現在の行の `VALID_TO` を埋める

`VALID_TO` が NULL の行は、結合から外れる。`SALES_DATE < NULL` が真にならないためである。コンパイラは `OR VALID_TO IS NULL` を補わない。

現在の行の `VALID_TO` には `9999-12-31` のような遠い日付を入れる。view で埋めてもよい。

### 有効期間を重ねない

1 つの商品で有効期間が重なると、明細 1 行に履歴が 2 行結合する。メトリックが二重に数えられる。

次のデータで確かめた。明細は 10 日前に商品 P1 を 3 点買った 1 行だけである。セグメントは「`dim_products_history.CATEGORY` が DVD か BLURAY の明細を 5 点以上買った会員」である。

| P1 の履歴 | 結合する履歴の行 | 数えた点数 | 会員 M1 |
| --- | --- | --- | --- |
| DVD（365 日前〜60 日前）、BLURAY（60 日前〜9999-12-31） | 1 行 | 3 | 入らない |
| DVD（365 日前〜9999-12-31）、BLURAY（60 日前〜9999-12-31） | 2 行 | 6 | **入る** |

有効期間の重なりは、検査では見つからない。有効期間が重ならないことは、データ側で保証する。

### 別の時点で見たいときはデータセットを分ける

同じ履歴テーブルを別の時点で結合したいときは、データセットをもう 1 つ宣言し、関係をもう 1 本張る。例えば「販売日時点の商品カテゴリ」と「返品日時点の商品カテゴリ」である。

---

## メトリックを宣言する

**メトリックの `dataset` には、式が参照する列のうち最も細かい粒度のデータセットを書く**。点数 `QTY` は明細の列なので、`item_count` の `dataset` は `fact_order_lines` である。

```yaml
- {name: item_count, dataset: fact_order_lines, datatype: Integer, default_value: 0,
   expression: SUM(fact_order_lines.QTY)}
```

`dataset` を `fact_orders` にすると、検査 12 で落ちる。注文から明細へは多側へ辿る経路になり、注文の行が明細の数だけ増えるためである。

```text
semantic-model 検査12: semantic_model[0].metrics[0].expression
  fact_orders から fact_order_lines.QTY への経路に多側へのホップ（1:N）が含まれる
```

式は、`dataset` から一側へ辿った先の列を使える。`list_price_total` は明細から一側へ辿って商品に届き、商品の単価を使っている。

```yaml
- {name: list_price_total, dataset: fact_order_lines, datatype: Integer, default_value: 0,
   expression: SUM(dim_products.PRICE * fact_order_lines.QTY)}
```

### メトリックの `dataset` が、セグメントの起点を決める

セグメントを書く人は、`aggregate_subsegment` の `dataset` に、使うメトリックの `dataset` を書く。違うと検査 10 で落ちる。つまり、どの粒度のメトリックを宣言したかで、マーケターが書ける問いが決まる。

「DVD を含む注文を 2 件以上した会員」を考える。DVD の条件は明細の先の商品にある。`order_count` は `fact_orders` のメトリックなので、起点は注文になる。注文から商品へは、多側へ辿ってから一側へ辿る経路になる。この経路は書ける。

明細を起点にして注文を数えたいときは、明細のデータセットに注文件数のメトリックを宣言する。同じ注文が明細の数だけ現れるので、`DISTINCT` を付ける。

```yaml
- {name: order_count_by_lines, dataset: fact_order_lines, datatype: Integer, default_value: 0,
   expression: COUNT(DISTINCT fact_orders.ORDER_ID)}
```

### 0 件の会員を数えたいなら `default_value` を書く

注文が 1 件も無い会員は、`fact_orders` に行を持たない。`default_value` を書かないメトリックでは、その会員の値が NULL になる。`having` の比較は NULL では真にならないので、その会員は常に除かれる。

`order_count` に `op: eq, value: 0` を当てたセグメントを、注文の無い会員 M4 を含むデータで実行した。

| `order_count` の宣言 | 選ばれた会員 |
| --- | --- |
| `default_value: 0` あり | M4 |
| `default_value` なし | なし |

件数と金額のメトリックには `default_value: 0` を書く。最終購入日のように 0 にあたる値が無いメトリックには書かない。

---

## 名前を付ける

データセットの `id` と field の `name` には、ドットを使わない。セグメント仕様が `<データセット id>.<field 名>` の形で列を参照するためである。

```text
semantic-model 検査10: semantic_model[0].datasets[3].id
  データセット id にドットが含まれる: dim.products

semantic-model 検査11: semantic_model[0].datasets[3].fields[1].name
  field name にドットが含まれる: PRODUCT.CATEGORY
```

field の `name` と `expression` を変える場合は、セグメントを書く人に伝える。エスケープハッチのサブクエリの中では `expression`（物理列名）を書く必要がある（[セグメントの書き方](./authoring.md#書けない形と逃がし方)）。

---

## population に列を寄せるか決める

注文や商品にある列、または集計した値を、population のテーブルに列として持たせることを、ここでは「寄せる」と呼ぶ。寄せるかどうかで、マーケターの書き方と結果の鮮度が変わる。どちらを選ぶかは組織ごとに決める。以下は判断の材料である。

### 列の種類ごとに、マーケターの書き方がどう変わるか

5 種類の列について、寄せる前と寄せた後の YAML を並べる。どの YAML も compile を通ることを確かめた。

#### 1. 別テーブルの属性（会員の地域）

| | YAML |
| --- | --- |
| 寄せる前 | `{kind: attribute_subsegment, where: {kind: predicate, field: "dim_prefecture.REGION", op: eq, value: 関東}}` |
| 寄せた後 | `{kind: attribute_subsegment, where: {kind: predicate, field: REGION, op: eq, value: 関東}}` |

変わるのは `dim_prefecture.` を書くかどうかだけである。書ける問いは変わらない。

#### 2. 履歴を持つ属性（会員ランク）

寄せられるのは現在のランクだけである。population は履歴の行を持たない。

| 問い | 寄せた現在値で書けるか | 履歴のデータセットがあれば書けるか |
| --- | --- | --- |
| 今 GOLD の会員 | 書ける | 書ける |
| GOLD だった時期に注文を 3 件以上した会員 | 書けない | 書ける |

履歴のデータセットから書く形は次のとおりである。`fact_orders` から `dim_member_tier_history` へ、`ORDER_DATE` の時点で結合する関係を宣言してある。

```yaml
kind: aggregate_subsegment
dataset: fact_orders
where: {kind: predicate, field: "dim_member_tier_history.TIER", op: eq, value: GOLD}
having: {kind: metric, name: order_count, op: gte, value: 3}
```

寄せた現在値の列と履歴のデータセットは、両方宣言できる。列を足しても関係は増えないので、検査 8 には当たらない。

#### 3. 全期間の集計（累計購入金額）

| | YAML |
| --- | --- |
| 寄せる前 | `{kind: aggregate_subsegment, dataset: fact_orders, having: {kind: metric, name: order_amount, op: gt, value: 100000}}` |
| 寄せた後 | `{kind: attribute_subsegment, where: {kind: predicate, field: LIFETIME_AMOUNT, op: gt, value: 100000}}` |

寄せた後は、起点を選ばずに書ける。

寄せた列では、集計の対象を絞れない。「Web 注文だけの累計購入金額」を書くには、寄せる前の形に `where` を足す。寄せた列で書くなら、`LIFETIME_AMOUNT_WEB` のような列がもう 1 本要る。

```yaml
kind: aggregate_subsegment
dataset: fact_orders
where: {kind: predicate, field: CHANNEL, op: eq, value: web}
having: {kind: metric, name: order_amount, op: gt, value: 100000}
```

#### 4. 最後の日付（最終購入日）

| | YAML |
| --- | --- |
| 寄せる前 | `{kind: aggregate_subsegment, dataset: fact_orders, having: {kind: metric, name: last_order_date, op: lt, value: {kind: relative_date, offset: -365, unit: day}}}` |
| 寄せた後 | `{kind: attribute_subsegment, where: {kind: predicate, field: LAST_ORDER_DATE, op: lt, value: {kind: relative_date, offset: -365, unit: day}}}` |

寄せた後も、「何日前より前か」はセグメントを書く人が `relative_date` で選べる。

#### 5. 期間を区切った集計（過去 90 日の購入金額）

| | YAML |
| --- | --- |
| 寄せる前 | `{kind: aggregate_subsegment, dataset: fact_orders, where: {kind: predicate, field: ORDER_DATE, op: gt, value: {kind: relative_date, offset: -90, unit: day}}, having: {kind: metric, name: order_amount, op: gt, value: 30000}}` |
| 寄せた後 | `{kind: attribute_subsegment, where: {kind: predicate, field: AMOUNT_90D, op: gt, value: 30000}}` |

寄せた後は、期間の長さが 90 日に固定される。「過去 60 日」を書くには、寄せる前の形に戻るか、`AMOUNT_60D` の列を足す。

90 日の起点も変わる。寄せる前は、セグメントを実行した日から 90 日である。寄せた後は、列を計算した日から 90 日である。

### どの列にも共通する変化：値の鮮度

寄せた列の値は、その列を計算したバッチの時点のものである。寄せる前の形は、セグメントを実行した時点のテーブルを集計する。

例えば、寄せた列を毎朝 6 時に計算するとする。10 時に注文した会員の累計購入金額は、翌朝 6 時まで変わらない。寄せる前の形なら、10 時以降に実行したセグメントに反映される。注文テーブル自体の更新が遅れる場合は、どちらの形もその分だけ遅れる。

### 決めるときに確かめること

| 確かめること | 寄せる方に傾く答え | 寄せない方に傾く答え |
| --- | --- | --- |
| マーケターが期間の長さや集計の対象を問いごとに変えるか | 変えない。決まった指標で選ぶ | 変える |
| セグメントに当日の注文を反映させる必要があるか | 要らない | 要る |
| マーケターが過去の時点の値で選ぶか | 選ばない | 選ぶ |
| マーケターが起点の選び方を覚えられるか | 覚える負担を減らしたい | 覚えられる |

寄せた列と、寄せる前の形の両方を残すこともできる。その場合、同じ問いに 2 つの書き方ができ、結果が鮮度の分だけずれる。どちらを使うかをマーケターに伝える。

---

## dialect を移すとき

semantic model を別の warehouse に移すときは、次の手順でモデルを移す。ツールによる自動変換は無い。

1. semantic model のファイルを、移行先の dialect 用に複製する
2. `datasets[].source` を、移行先の `database.schema.table` に直す
3. `fields[].expression` の物理列名を、移行先の書き方に直す。大文字と小文字の扱いや、二重引用符の要否が dialect で変わる
4. `metrics[].expression` の集約関数が、移行先で使えるか確かめる
5. セグメントを書く人に、エスケープハッチの書き直しを頼む（[セグメントの書き方](./authoring.md#dialect-を移すとき)）
6. `pickset compile` を通し、生成された SQL を移行先の warehouse で実行して確かめる

`pickset compile` が確かめるのは構文だけである。移行先に無いテーブルや列が残っていても、compile は通る。

0.0.1 では `dialect` に書ける値がまだ無い。
