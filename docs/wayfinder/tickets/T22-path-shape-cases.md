# T22 経路の形 5 パターンをテストケースに追加する

- label: `wayfinder:grilling`
- parent: [SQL 生成規則の確定と期待 SQL の反映](../map-sql-generation.md)
- status: **closed**
- assignee: t.kodama@datumstudio.jp
- blocked-by: [T5 到達に伴う検査の追加と番号体系を決める](./T5-validation-additions.md), [T17 テスト用 semantic model を改訂する](./T17-revise-test-model.md)

## Question

[T1 到達グラフと JOIN 導出規則を決める](./T1-reachability-graph.md) の検討中に列挙した、複数テーブルを結合する経路の形 5 パターンを`test-cases.md` の軸とケースに追加する。

T1では経路の形を `(1:N を 0 回以上) → (N:1 を 0 回以上)` に限ることにした。一度 N:1 で一側へ辿ったら、1:N で多側へは辿れない。このルールによって、ツールが表現できる形とできない形（一部はエスケープを使用する必要がある形）が生まれている。

**参考：一側へのホップと多側へのホップ**

`relationships` をどちら向きに辿るかを指す。`cardinality` の宣言で決まる。`from` と `to` の順序とは無関係である。

* 一側へのホップ ... 一側に向かって辿る。結合相手が 1 行以下なので、生成 SQL では `LEFT JOIN` になる
* 多側へのホップ ... 多側に向かって辿る。生成 SQL では `EXISTS` の相関サブクエリになる（[T1](./T1-reachability-graph.md) の D-1）

一側へのホップを `LEFT JOIN` で描けるのは、宣言された `cardinality` が「結合相手は 1 行以下」と言っているためである。宣言が実データと合っているかは検査しない。

| # | パターン | 経路 | 形 | 区分 |
| --- | --- | --- | --- | --- |
| 1 | 一側へのホップのみ | `fact_order_lines → fact_orders → dim_members` ＋ `fact_order_lines → dim_products` | `(N:1)*` | Golden |
| 2 | 多側へ辿ってから一側へ辿る | `fact_orders → fact_order_lines → dim_products` | `(1:N)(N:1)` | Golden |
| 3 | 多側へ 2 回 | `fact_orders → fact_order_lines → line_events` | `(1:N)(1:N)` | Golden |
| 4 | 一側へ辿ってから多側へ辿る | `fact_orders → dim_members → fact_payments` | `(N:1)(1:N)` | Negative |
| 5 | 一側へ辿ってから多側へ辿る（population 以外） | `fact_order_lines → fact_orders → fact_shipments` | `(N:1)(1:N)` | Negative |

以下は T1 のセッションで組み立てた具体例をそのまま置いたものである。物理名は通販業のモデルになっている。`test-cases.md` はレンタルビデオ業なので、[T17 テスト用 semantic model を改訂する](./T17-revise-test-model.md) が用意するデータセット名に読み替えて書く。到達列の 2 部ドット記法は仮である。確定は [T2 述語から到達列を参照する構文を決める](./T2-reached-field-syntax.md)。SQL の dialect も仮である。確定は [T6 正規形の dialect を決める](./T6-dialect.md)。

### 例に使う semantic model

```yaml
datasets:
  - {id: dim_members,      source: warehouse.dim_members,      population_key: MEMBER_ID}
  - {id: fact_orders,      source: warehouse.fact_orders}
  - {id: fact_order_lines, source: warehouse.fact_order_lines}
  - {id: dim_products,     source: warehouse.dim_products}
  - {id: line_events,      source: warehouse.line_events}
  - {id: fact_payments,    source: warehouse.fact_payments}
  - {id: fact_shipments,   source: warehouse.fact_shipments}

relationships:  # いずれも cardinality: many_to_one
  - {name: orders_to_member,   from: fact_orders,      to: dim_members,      on: [{from: MEMBER_ID,  op: eq, to: MEMBER_ID}]}
  - {name: lines_to_order,     from: fact_order_lines, to: fact_orders,      on: [{from: ORDER_ID,   op: eq, to: ORDER_ID}]}
  - {name: lines_to_product,   from: fact_order_lines, to: dim_products,     on: [{from: PRODUCT_ID, op: eq, to: PRODUCT_ID}]}
  - {name: events_to_line,     from: line_events,      to: fact_order_lines, on: [{from: LINE_ID,    op: eq, to: LINE_ID}]}
  - {name: payments_to_member, from: fact_payments,    to: dim_members,      on: [{from: MEMBER_ID,  op: eq, to: MEMBER_ID}]}
  - {name: shipments_to_order, from: fact_shipments,   to: fact_orders,      on: [{from: ORDER_ID,   op: eq, to: ORDER_ID}]}

metrics:
  - {name: item_count,    dataset: fact_order_lines, expression: "SUM(fact_order_lines.QTY)"}
  - {name: order_count,   dataset: fact_orders,      expression: "COUNT(fact_orders.ORDER_ID)"}
  - {name: payment_count, dataset: fact_payments,    expression: "COUNT(fact_payments.PAYMENT_ID)"}
```

```mermaid
flowchart LR
    LE["line_events"]
    FOL["fact_order_lines"]
    FO["fact_orders"]
    DP["dim_products"]
    FP["fact_payments"]
    DM["dim_members<br/>population"]

    LE  -->|"events_to_line<br/>LINE_ID"| FOL
    FOL -->|"lines_to_order<br/>ORDER_ID"| FO
    FOL -->|"lines_to_product<br/>PRODUCT_ID"| DP
    FO  -->|"orders_to_member<br/>MEMBER_ID"| DM
    FP  -->|"payments_to_member<br/>MEMBER_ID"| DM
```

---

### パターン 1　一側へのホップのみ

問い「過去 90 日に DVD カテゴリの商品を 3 点以上買った会員」。集約対象は明細である。

```yaml
kind: aggregate_subsegment
dataset: fact_order_lines
where:
  kind: and
  nodes:
    - {kind: predicate, field: "fact_orders.ORDER_DATE", op: gt,
       value: {kind: relative_date, offset: -90, unit: day}}
    - {kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}
having: {kind: metric, name: item_count, op: gte, value: 3}
```

```sql
SELECT p.MEMBER_ID
FROM warehouse.dim_members AS p
LEFT JOIN (
  SELECT
    o.MEMBER_ID AS k0,
    SUM(l.QTY) AS m0
  FROM warehouse.fact_order_lines AS l
  LEFT JOIN warehouse.fact_orders AS o
    ON l.ORDER_ID = o.ORDER_ID
  LEFT JOIN warehouse.dim_products AS pr
    ON l.PRODUCT_ID = pr.PRODUCT_ID
  WHERE o.ORDER_DATE > CURRENT_DATE - INTERVAL '90' DAY
    AND pr.CATEGORY = 'DVD'
  GROUP BY o.MEMBER_ID
) AS a0
  ON p.MEMBER_ID = a0.k0
WHERE COALESCE(a0.m0, 0) >= 3
```

一側へのホップが 2 本ある。キー解決の `fact_orders`（さらに `dim_members`）と、属性到達の `dim_products` である。どちらも N:1 なので `LEFT JOIN` を並べるだけになる。数えているのは明細の数量である。

---

### パターン 2　多側へ辿ってから一側へ辿る

問い「明細に DVD の商品を含む注文を 3 件以上した会員」。集約対象は注文である。

```yaml
kind: aggregate_subsegment
dataset: fact_orders
where: {kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}
having: {kind: metric, name: order_count, op: gte, value: 3}
```

```sql
SELECT p.MEMBER_ID
FROM warehouse.dim_members AS p
LEFT JOIN (
  SELECT
    o.MEMBER_ID AS k0,
    COUNT(o.ORDER_ID) AS m0
  FROM warehouse.fact_orders AS o
  WHERE EXISTS (
    SELECT 1
    FROM warehouse.fact_order_lines AS l
    LEFT JOIN warehouse.dim_products AS pr
      ON l.PRODUCT_ID = pr.PRODUCT_ID
    WHERE l.ORDER_ID = o.ORDER_ID
      AND pr.CATEGORY = 'DVD'
  )
  GROUP BY o.MEMBER_ID
) AS a0
  ON p.MEMBER_ID = a0.k0
WHERE COALESCE(a0.m0, 0) >= 3
```

数えているのは注文の件数である。1 つの注文に DVD の明細が 5 本あっても 1 件になる。パターン 1 とはここが違う。一側へのホップで付く `dim_products` は `EXISTS` の中に入るので、外側の `COUNT` には触れない。

---

### パターン 3　多側へ 2 回

問い「明細に返品イベントがある注文を 3 件以上した会員」。

```yaml
kind: aggregate_subsegment
dataset: fact_orders
where: {kind: predicate, field: "line_events.EVENT_TYPE", op: eq, value: RETURN}
having: {kind: metric, name: order_count, op: gte, value: 3}
```

```sql
SELECT p.MEMBER_ID
FROM warehouse.dim_members AS p
LEFT JOIN (
  SELECT
    o.MEMBER_ID AS k0,
    COUNT(o.ORDER_ID) AS m0
  FROM warehouse.fact_orders AS o
  WHERE EXISTS (
    SELECT 1
    FROM warehouse.fact_order_lines AS l
    WHERE l.ORDER_ID = o.ORDER_ID
      AND EXISTS (
        SELECT 1
        FROM warehouse.line_events AS e
        WHERE e.LINE_ID = l.LINE_ID
          AND e.EVENT_TYPE = 'RETURN'
      )
  )
  GROUP BY o.MEMBER_ID
) AS a0
  ON p.MEMBER_ID = a0.k0
WHERE COALESCE(a0.m0, 0) >= 3
```

`EXISTS` が 1 段深くなるだけで、行は増えない。このパターンを通す判断は、[T1](./T1-reachability-graph.md) の Q5a で「メトリックの宣言を前提にしない」を選んだことと対になっている。禁じると、注文件数を数えるために `COUNT(DISTINCT fact_orders.ORDER_ID)` のメトリックが semantic model に必要になる。

---

### パターン 4　一側へ辿ってから多側へ辿る

問い「5 万円超の支払いを持つ会員の、注文が 3 件以上」のつもりで書いた形である。

```yaml
kind: aggregate_subsegment
dataset: fact_orders
where: {kind: predicate, field: "fact_payments.AMOUNT", op: gt, value: 50000}
having: {kind: metric, name: order_count, op: gte, value: 3}
```

検査で弾かない場合に出る SQL。

```sql
SELECT p.MEMBER_ID
FROM warehouse.dim_members AS p
LEFT JOIN (
  SELECT
    o.MEMBER_ID AS k0,
    COUNT(o.ORDER_ID) AS m0
  FROM warehouse.fact_orders AS o
  WHERE EXISTS (
    SELECT 1
    FROM warehouse.fact_payments AS pay
    LEFT JOIN warehouse.dim_members AS m
      ON pay.MEMBER_ID = m.MEMBER_ID
    WHERE m.MEMBER_ID = o.MEMBER_ID
      AND pay.AMOUNT > 50000
  )
  GROUP BY o.MEMBER_ID
) AS a0
  ON p.MEMBER_ID = a0.k0
WHERE COALESCE(a0.m0, 0) >= 3
```

`EXISTS` の中が `o.ORDER_ID` をまったく参照していない。相関しているのは `o.MEMBER_ID` だけである。条件は注文ごとに変わらず、会員ごとに真偽が決まる。注文を絞っているように見えて、絞っていない。

同じ集合は集合式で書ける。これが Negative にできる根拠である。

```yaml
kind: intersect
nodes:
  - {kind: aggregate_subsegment, dataset: fact_orders,
     having: {kind: metric, name: order_count, op: gte, value: 3}}
  - {kind: aggregate_subsegment, dataset: fact_payments,
     where: {kind: predicate, field: AMOUNT, op: gt, value: 50000},
     having: {kind: metric, name: payment_count, op: gte, value: 1}}
```

---

### パターン 5　一側へ辿ってから多側へ辿る（population 以外）

問い「配送済みの注文について、明細の数量合計が 3 以上の会員」。集約対象は明細で、一側への到達先は注文である。population を経由しない。

```yaml
kind: aggregate_subsegment
dataset: fact_order_lines
where: {kind: predicate, field: "fact_shipments.STATUS", op: eq, value: delivered}
having: {kind: metric, name: item_count, op: gte, value: 3}
```

検査で弾かない場合に出る SQL。

```sql
SELECT p.MEMBER_ID
FROM warehouse.dim_members AS p
LEFT JOIN (
  SELECT
    o.MEMBER_ID AS k0,
    SUM(l.QTY) AS m0
  FROM warehouse.fact_order_lines AS l
  LEFT JOIN warehouse.fact_orders AS o
    ON l.ORDER_ID = o.ORDER_ID
  WHERE EXISTS (
    SELECT 1
    FROM warehouse.fact_shipments AS sh
    WHERE sh.ORDER_ID = o.ORDER_ID
      AND sh.STATUS = 'delivered'
  )
  GROUP BY o.MEMBER_ID
) AS a0
  ON p.MEMBER_ID = a0.k0
WHERE COALESCE(a0.m0, 0) >= 3
```

この形は集合式に書き直せない。`EXISTS` が `o.ORDER_ID` に相関しており、真偽が注文ごとに変わるためである。`intersect(明細 3 点以上, 配送済み注文あり)` は別の集合を返す。逃がし先はエスケープハッチになる。

[T1](./T1-reachability-graph.md) の Q5c で洗い出した「メトリックと述語が別々の子を要る」形と同じものである。メトリックが明細を、述語が配送を必要とし、どちらも注文の子である。

---

### パターン 4 と 5 の見分け方

どちらも `(N:1)(1:N)` で、形を満たす経路が 1 本も無い。検証エラーの理由は同じ「到達不能」である。違いは一側への到達先が population かどうかに出る。

| パターン | 一側への到達先 | 相関する列 | 真偽が変わる単位 | 書き直せるか |
| --- | --- | --- | --- | --- |
| 4 | `dim_members`（population） | `o.MEMBER_ID` | 会員ごと | 集約サブセグメント 2 つの `intersect` で書ける |
| 5 | `fact_orders`（population 以外） | `o.ORDER_ID` | 注文ごと | 書けない。逃がし先はエスケープハッチ |

### やること

- 軸「経路の形」を 1 本足す。値域は `(N:1)*` / `(1:N)(N:1)` / `(1:N)(1:N)` / `(N:1)(1:N)` の 4 つ
- Golden ケースを 3 行足す（パターン 1〜3）。上の SQL を期待 SQL の下書きとして使う
- Negative ケースを 2 行足す（パターン 4〜5）
- 「5. 空けたままにするセル」に 2 行足す
  - パターン 5 の逃がし先。エスケープハッチの中身を検証しないという既存の記述に紐づける
  - 有効期間の終わりが NULL のとき最新バージョンが結合から外れること。[T1](./T1-reachability-graph.md) の決定 8 でツール側は何もしないと決めた。データモデル側の設計の問題として記録する
- 「5. 空けたままにするセル」から 1 行削る。「`aggregate_subsegment.dataset` から `population` への経路が複数あるかどうか」。[T5](./T5-validation-additions.md) が検査を足すため

### 決めること

- パターン 1 とパターン 2 で、`having` が数えるものが変わることを表のどこに書くか。パターン 1 は明細の数量（集約対象が `fact_order_lines`）、パターン 2 は注文の件数（集約対象が `fact_orders`）である。問いはどちらも「DVD を買った会員」に読めるので、この 5 パターンで一番読み違えやすい
- Negative ケースの検査番号。[T5 到達に伴う検査の追加と番号体系を決める](./T5-validation-additions.md) が付ける番号に 1:1 で対応させる。パターン 4 と 5 を 1 つの検査にまとめるか、2 つに分けるか
- 期待 SQL をこのチケットで入れるか、[T19 Golden cases 全行に期待 SQL を入れる](./T19-fill-expected-sql.md) に送るか

## 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 関係は `from` から `to` への向きを持つ | `semantic-model.md` の Relationships Schema | **検査で保証される。** 検査 6 が `from` / `to` の実在を見る。向きが何を意味するかは検査しない |
| どちらの端が多側かは `cardinality` が宣言する | [T1](./T1-reachability-graph.md) の Q8 | **未検査。** 宣言が実データと合っているかは検証できない |
| `on` が結合相手を 1 行に定める | ─ | **静的検査は不可能。** データに依存する。[T21](./T21-overlapping-validity-fanout.md) が扱う |
| 経路の形は `(1:N)* → (N:1)*` に限る | [T1](./T1-reachability-graph.md) の Resolution | **未検査。** 対応する検査は [T5](./T5-validation-additions.md) が決める |
| 1:N 到達は `EXISTS` で描画する（D-1） | [T1](./T1-reachability-graph.md) の Resolution | **未検査。** 正規形の記述は [T16](./T16-write-sql-generation.md) が書く |
| 外側は population への `LEFT JOIN` と `COALESCE` になる | [C2](./C2-aggregate-normal-form.md) の Resolution | **未検査。** 上の 5 本の SQL はこの形に従って書いた |
| 上の 5 本の SQL が実際に動く | T1 のセッションで手で組み立てた | **未検査。** 実 DB でも sqlglot でも実行していない |
| テスト用 semantic model に 5 パターンを書けるデータセットが揃う | [T17](./T17-revise-test-model.md) の「やること」 | **未検査。** T17 が閉じるまで表は書けない |
| `test-cases.md` は軸・Golden・Negative・空けたままにするセルの 4 節を持つ | `test-cases.md` の 2〜5 節 | **未検査。** 節の構成を検査する仕組みは無い |

## 隣のチケットとの重なり

[T18 観点軸と Golden / Negative ケースを追加する](./T18-add-axes-and-cases.md) と同じ節を編集する。T18 は「到達の段数」の軸を足すと書いているが、本チケットの「経路の形」と重なる。

**T18が先に着手し、2本のまま分けることに決めた。** 「到達の段数」（なし／1ホップ／多段）は粗い分類で、「経路の形」（`(N:1)*` 等）はその「多段」を向き・形で細分する軸として位置づける。多段の中でも「ずっと一側へ」と「多側へ辿ってから一側へ辿る」で形が違い、段数だけでは表せないため。本チケットで「経路の形」の軸を足すときはこの位置づけに従う。

## Resolution

**モデルの穴をもう1つ見つけた。** パターン5（`fact_order_lines → fact_orders → fact_shipments`）を書くには、`fact_rental_progress`の子で`dim_members`を経由しない兄弟データセットが要るが、[T17](./T17-revise-test-model.md)の追加分には無かった。T17を一時的にreopenし、`fact_rental_shipments`（レンタル品の発送状況。`SHIPMENT_ID`, `RENTAL_ID`, `STATUS`, `SHIPPED_AT`）をAddendumで追加してから、再度closeした。

**軸「経路の形」を1本足した。** `test-cases.md`の「2. 観点（テスト軸）」に軸N（値域は`(N:1)*` / `(1:N)(N:1)` / `(1:N)(1:N)` / `(N:1)(1:N)`）を追加した。[T18](./T18-add-axes-and-cases.md)が先に決めた「軸K（到達の段数）の『多段』を細分する」という位置づけをそのまま反映した。

**新規メトリックは不要だった。** [T18](./T18-add-axes-and-cases.md)が追加した`rental_line_count`・`rental_count`（既存）・`payment_count`だけで5パターン全てを書けた。パターン1とパターン2で数えるものが変わる点（明細の点数 vs レンタルの件数）は、`dataset`の違い（`fact_rental_lines` vs `fact_rental_progress`）としてそのまま残る。

**期待SQLはこのチケットでは入れない。** [T19 Golden cases全行に期待SQLを入れる](./T19-fill-expected-sql.md)に送る。以下のSQLはあくまで検討過程の下書きであり、規範ではない。

以下、通販業の例をレンタルビデオ業に読み替えた5パターン。

---

### パターン1　一側へのホップのみ `(N:1)*`（Golden, G34）

問い「過去90日にDVDカテゴリの作品を3点以上レンタルした会員」。集約対象は明細である。

```yaml
kind: aggregate_subsegment
dataset: fact_rental_lines
where:
  kind: and
  nodes:
    - {kind: predicate, field: "fact_rental_progress.RENTAL_DATE", op: gt,
       value: {kind: relative_date, offset: -90, unit: day}}
    - {kind: predicate, field: "dim_titles.CATEGORY", op: eq, value: DVD}
having: {kind: metric, name: rental_line_count, op: gte, value: 3}
```

一側へのホップが2本ある。キー解決の`fact_rental_progress`（さらに`dim_members`）と、属性到達の`dim_titles`である。どちらもN:1なので`LEFT JOIN`を並べるだけになる。数えているのは明細（物理メディア）の点数である。

---

### パターン2　多側へ辿ってから一側へ辿る `(1:N)(N:1)`（Golden, G35）

問い「明細にDVDカテゴリの作品を含むレンタルを3件以上した会員」。集約対象はレンタルである。

```yaml
kind: aggregate_subsegment
dataset: fact_rental_progress
where: {kind: predicate, field: "dim_titles.CATEGORY", op: eq, value: DVD}
having: {kind: metric, name: rental_count, op: gte, value: 3}
```

数えているのはレンタルの件数である。1件のレンタルにDVDの明細が5本あっても1件になる。パターン1とはここが違う。一側へのホップで付く`dim_titles`は`EXISTS`の中に入るので、外側の`COUNT`には触れない。

---

### パターン3　多側へ2回 `(1:N)(1:N)`（Golden, G36）

問い「メディアに破損イベントがあるレンタルを3件以上した会員」。

```yaml
kind: aggregate_subsegment
dataset: fact_rental_progress
where: {kind: predicate, field: "fact_rental_line_events.EVENT_TYPE", op: eq, value: DAMAGED}
having: {kind: metric, name: rental_count, op: gte, value: 3}
```

`EXISTS`が1段深くなるだけで、行は増えない。

---

### パターン4　一側へ辿ってから多側へ辿る `(N:1)(1:N)`（Negative, N15）

問い「5万円超の決済を持つ会員の、レンタルが3件以上」のつもりで書いた形である。

```yaml
kind: aggregate_subsegment
dataset: fact_rental_progress
where: {kind: predicate, field: "fact_payments.AMOUNT", op: gt, value: 50000}
having: {kind: metric, name: rental_count, op: gte, value: 3}
```

検査で弾かない場合に出るSQL（下書き）。

```sql
SELECT p.MEMBER_ID
FROM warehouse.dim_members AS p
LEFT JOIN (
  SELECT
    r.MEMBER_ID AS k0,
    COUNT(r.RENTAL_ID) AS m0
  FROM warehouse.fact_rental_progress AS r
  WHERE EXISTS (
    SELECT 1
    FROM warehouse.fact_payments AS pay
    LEFT JOIN warehouse.dim_members AS m
      ON pay.MEMBER_ID = m.MEMBER_ID
    WHERE m.MEMBER_ID = r.MEMBER_ID
      AND pay.AMOUNT > 50000
  )
  GROUP BY r.MEMBER_ID
) AS a0
  ON p.MEMBER_ID = a0.k0
WHERE COALESCE(a0.m0, 0) >= 3
```

`EXISTS`の中が`r.RENTAL_ID`をまったく参照していない。相関しているのは`r.MEMBER_ID`だけである。一側への到達先が population（`dim_members`）なので、同じ集合は`intersect`で書ける。

```yaml
kind: intersect
nodes:
  - {kind: aggregate_subsegment, dataset: fact_rental_progress,
     having: {kind: metric, name: rental_count, op: gte, value: 3}}
  - {kind: aggregate_subsegment, dataset: fact_payments,
     where: {kind: predicate, field: AMOUNT, op: gt, value: 50000},
     having: {kind: metric, name: payment_count, op: gte, value: 1}}
```

---

### パターン5　一側へ辿ってから多側へ辿る（population以外） `(N:1)(1:N)`（Negative, N33）

問い「発送済みのレンタルについて、明細が3点以上の会員」。集約対象は明細で、一側への到達先はレンタル（`fact_rental_progress`）。populationを経由しない。

```yaml
kind: aggregate_subsegment
dataset: fact_rental_lines
where: {kind: predicate, field: "fact_rental_shipments.STATUS", op: eq, value: delivered}
having: {kind: metric, name: rental_line_count, op: gte, value: 3}
```

検査で弾かない場合に出るSQL（下書き）。

```sql
SELECT p.MEMBER_ID
FROM warehouse.dim_members AS p
LEFT JOIN (
  SELECT
    r.MEMBER_ID AS k0,
    COUNT(l.LINE_ID) AS m0
  FROM warehouse.fact_rental_lines AS l
  LEFT JOIN warehouse.fact_rental_progress AS r
    ON l.RENTAL_ID = r.RENTAL_ID
  WHERE EXISTS (
    SELECT 1
    FROM warehouse.fact_rental_shipments AS sh
    WHERE sh.RENTAL_ID = r.RENTAL_ID
      AND sh.STATUS = 'delivered'
  )
  GROUP BY r.MEMBER_ID
) AS a0
  ON p.MEMBER_ID = a0.k0
WHERE COALESCE(a0.m0, 0) >= 3
```

この形は集合式に書き直せない。`EXISTS`が`r.RENTAL_ID`に相関しており、真偽がレンタルごとに変わるためである。逃がし先はエスケープハッチ。

---

### パターン4と5の見分け方

どちらも`(N:1)(1:N)`で、形を満たす経路が1本も無い。検証エラーの理由は同じ「到達不能」（segment-spec検査15）。違いは一側への到達先がpopulationかどうかに出る。

| パターン | 一側への到達先 | 相関する列 | 真偽が変わる単位 | 書き直せるか |
| --- | --- | --- | --- | --- |
| 4 | `dim_members`（population） | `r.MEMBER_ID` | 会員ごと | 集約サブセグメント2つの`intersect`で書ける |
| 5 | `fact_rental_progress`（population以外） | `r.RENTAL_ID` | レンタルごと | 書けない。逃がし先はエスケープハッチ |

**既存のN15をパターン4の具体例に書き換え、パターン5用にN33を新規追加した。** 元のN15は`fact_order_lines → fact_orders → dim_members → fact_payments`という、パターン4とほぼ同じ「一側へ辿ってから多側へ辿る」形を通販業の例で示していた。同じ検査（segment-spec 15）を3つの例で説明すると冗長なため、既存分を具体化・更新して1つ、新規を1つとした。「Negativeケースを2行足す」という「やること」は、実質的にこの2行で満たされる。

**「5. 空けたままにするセル」に2行足した。** パターン5の逃がし先（エスケープハッチの中身は検査しないという既存記述に紐づけた）と、有効期間の終わりが`NULL`のとき最新バージョンが結合から外れること（[T1](./T1-reachability-graph.md)決定8）。

**「5. 空けたままにするセル」からの削除は不要だった。** 「経路の複数性」の行は[T5](./T5-validation-additions.md)が既に削除済み。

### 決めること（結論）

- パターン1と2の`having`の違いは、`dataset`の違いとして表に残した。別途の注記は不要と判断した
- Negativeケースの検査番号：既存N15の書き換え＋N33の新規追加で対応した（上記）
- 期待SQL：T19に送る（上記）

### 前提（Resolution）

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| `fact_rental_progress`の子で`dim_members`を経由しない兄弟データセットがT17の追加分には無い | `test-cases.md`（T18時点の内容）を直接確認した | 検査で保証される（本文を直接確認した） |
| `rental_count`・`rental_line_count`・`payment_count`は全て`default_value: 0`を持つ | `test-cases.md`のmetrics定義 | 検査で保証される（本文を直接確認した） |
| 既存N15は`fact_order_lines → fact_orders → dim_members → fact_payments`という一側へ辿ってから多側へ辿る経路の例である | `test-cases.md`（T18時点のN15） | 検査で保証される（本文を直接確認した） |
| 上記のSQL（下書き）が実際に動く | 本セッションで、元のT1/T22例からの機械的な置換で組み立てた | 未検査。実DBでもsqlglotでも実行していない |
