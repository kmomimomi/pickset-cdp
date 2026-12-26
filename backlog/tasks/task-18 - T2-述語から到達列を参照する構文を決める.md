---
id: TASK-18
title: T2 述語から到達列を参照する構文を決める
status: Done
assignee:
  - '@t.kodama@datumstudio.jp'
created_date: '2026-12-26T18:16:22Z'
updated_date: '2026-12-26T18:42:24Z'
field_updated_at:
  labels: '2026-12-26T18:38:50.146Z'
  content: '2026-12-26T18:42:00.681Z'
  assignee: '2026-12-26T18:42:24.048Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies:
  - TASK-7
  - TASK-3
references:
  - 仕様書
  - アーキテクチャ文書と用語集
  - テストケースと-golden
  - references
documentation:
  - docs/wayfinder/research/R1-reached-field-syntax.md
decisions:
  - decision-16
  - decision-17
  - decision-18
  - decision-19
  - decision-20
  - decision-21
  - decision-22
ordinal: 18000
workflow_history:
  - at: '2026-12-26T18:16:22Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

述語から、N:1 で到達した別データセットの列を参照する構文を `segment-spec.md` に足す。

いま 2 つの仕様書の間に非対称がある。`semantic-model.md` は `relationships[].on` に期間条件を書けるようにしており、SCD Type 2 の時点解決を宣言できる。ところが `segment-spec.md` には、その期間結合を使う書き方が無い。述語が参照できるのは自分のデータセットの列だけだからである。

想定ユースケースは「過去 90 日に DVD カテゴリの商品を 3 点以上買った会員」。`dim_members -> fact_orders -> dim_products` と辿り、`dim_products` は `fact_orders.SALES_DATE` 時点の商品情報に結合する。商品カテゴリが SCD 管理されているためである。

決めること:

- `field` の書き方。R1 到達列の参照構文の先行事例を調べる（TASK-3） が 3 案を pros / cons 付きで整理している
  - 案 1: 2 部ドット記法 `field: "dim_products.CATEGORY"`
  - 案 2: 構造化参照 `{dataset: dim_products, field: CATEGORY}`
  - 案 3: 経路を明示する `{via: [orders_to_products], field: CATEGORY}`
- `attribute_subsegment` でも到達を許すか。population を起点に N:1 で辿る形になる
- 述語の右辺（`{kind: field}`）でも到達を許すか
- 検査 5 / 7 / 8 の文言をどう書き換えるか
- `CONTEXT.md` の `属性サブセグメント` の定義をどう広げるか
  - 現在の定義は「population データセットがもつ列を使った述語を当てて作るサブセグメント」である
  - 同じ節が「将来、N:1 の関係で到達したデータセットの列を参照する形を足すときも、集約を伴わないためこの語の定義が広がる」と予告している

### 前提

- 現行の述語は自分のデータセットの field 名しか書けない。検査 5 は population の field、検査 7 は `dataset` の field、検査 8 の `{kind: field}` も同一 `dataset` に限っている。
- 版は `0.0.1` を書き換える。破壊的変更を許す。

---
元ファイル: `docs/wayfinder/tickets/T2-reached-field-syntax.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 到達列を指す field の書き方を、2 部ドット記法、構造化参照、via による経路明示の 3 案から決める
- [x] #2 attribute_subsegment でも population を起点にした到達を許すか決める
- [x] #3 述語の右辺 {kind: field} でも到達を許すか決める
- [x] #4 segment-spec の検査 5 / 7 / 8 の文言を書き換える
- [x] #5 CONTEXT.md の「属性サブセグメント」の定義を到達列まで広げる
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

到達列は 2 部ドット `<データセット id>.<field 名>` で参照する。
修飾を省略できるのは起点の列だけである。右辺の `{kind: field}` でも到達を許す。
1 つの述語が指す 2 つのデータセットは、多側へのホップの並びが入れ子でなければならない。

- 構造化参照は不採用。省ける処理は参照の分割だけで、ドット禁止の検査を足せば差が無くなる。
- `via` による経路明示は不採用で、キーの予約もしない。複数経路のモデルは検査で落とす。
- 右辺だけ到達を禁じる案は不採用。`op` を反転しただけで書けるかどうかが変わる。

決定 5 の「A と B は同じ集合を返す」は、T29 の Addendum で条件付きになった。

### Resolution

例に使うモデルは T1 のものに `line_events` を足したもの。物理名は通販業で統一する。

```mermaid
flowchart LR
    DM["dim_members<br/>population"]
    FO["fact_orders"]
    FOL["fact_order_lines"]
    LE["line_events"]
    DP["dim_products"]
    FS["fact_shipments"]
    FOL -->|"N:1"| FO
    FO -->|"N:1"| DM
    LE -->|"N:1"| FOL
    FOL -->|"N:1"| DP
    FS -->|"N:1"| FO
```

---

#### 1. 記法は 2 部ドット `<データセット id>.<field 名>`

R1 の案 1 を採る。3 部以上は書けない。

```yaml
{kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}
```

チケットの想定ユースケース「過去 90 日に DVD カテゴリの商品を 3 点以上買った会員」は、この記法で次のように書ける。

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

SCD の時点解決は関係の宣言側にある。`lines_to_product_version` が `SALES_DATE` を時点として固定しているので、セグメント仕様に時点を書く場所は無い（T1 決定 9）。

```yaml
- name: lines_to_product_version
  from: fact_order_lines
  to: dim_products
  cardinality: many_to_one
  on:
    - {from: PRODUCT_ID, op: eq,  to: PRODUCT_ID}
    - {from: SALES_DATE, op: gte, to: VALID_FROM}
    - {from: SALES_DATE, op: lt,  to: VALID_TO}
```

---

#### 2. 修飾の省略は起点のデータセットの列に限る

`field: CATEGORY` は起点のデータセットの列を指す。起点は `attribute_subsegment` では `population`、`aggregate_subsegment` では `dataset` である。

起点自身を明示修飾した `"dim_members.AGE_GROUP"` は、省略形と同じ意味になる。同じ列に 2 通りの綴りができるが、修飾を必須にすると既存の例と Golden ケースが全滅する。

---

#### 3. 右辺 `{kind: field}` でも到達を許す

左右で規則を分けない。多側の到達先も右辺に書ける。

「値を取り出せない」という制約は、メトリック式にはかかるが述語にはかからない。T1 決定 7 が「メトリック式は多側の列を参照できない」と言うのは、集約式が `EXISTS` の**外**にあるからである。述語は左辺も右辺も同じ `EXISTS` の中に入るので、値が外へ出る必要がない。

T1 決定 4 は既に多側の到達先が**左辺**にある例を扱っている。

> 左右で粒度を跨ぐ述語（`lines.AMOUNT > orders.LIMIT`）は分割できないので `EXISTS` の中に入れ、基底側の列を相関参照にする。

右辺でも同じ描画になる。問い「注文の合計金額より高い単価の商品を含む注文をした会員」。集約対象は `fact_orders`、到達先は `dim_products`（経路は `fact_orders → fact_order_lines → dim_products`、形は `(1:N)(N:1)` で T1 決定 3 を通る）。

```yaml
kind: aggregate_subsegment
dataset: fact_orders
where:
  kind: predicate
  field: AMOUNT                                    # 基底。修飾を省略
  op: lt
  value: {kind: field, name: "dim_products.PRICE"} # 到達先。右辺
having: {kind: metric, name: order_count, op: gte, value: 1}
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
      AND o.AMOUNT < pr.PRICE                      -- 左が相関参照、右が到達先
  )
  GROUP BY o.MEMBER_ID
) AS a0
  ON p.MEMBER_ID = a0.k0
WHERE COALESCE(a0.m0, 0) >= 1
```

左右で規則を分けられない理由がもう 1 つある。分けると `a > b` は書けて `b < a` は書けない状態になる。`op` を反転しただけで可否が変わるのは、利用者に説明できない。

---

#### 4. 述語が名指しする 2 つのデータセットは、多側へのホップの並びが入れ子でなければならない

述語 1 個が名指しできるデータセットは最大 2 つである。左辺の `field` で 1 つ、右辺の `{kind: field}` で 1 つになる。

T1 決定 4 の手順 3 は「到達先を 2 つ以上参照するなら、子に降りて 1 に戻る」と書いているが、原子には降りる先がない。そこで規則が止まる。T2 でこの穴を塞ぐ。

##### 判定の手順

1. 述語が名指しする 2 つのデータセットについて、起点からの経路を出す。形は T1 決定 3 の `(1:N)* → (N:1)*` なので、多側へのホップの並びと一側へのホップの並びに分かれる
2. 多側へのホップの並びだけを取り出す
3. 片方がもう片方の先頭部分になっていれば通す。そうでなければ落とす

一側へのホップは `LEFT JOIN` になるだけで `EXISTS` の入れ子を分岐させない。そのため条件に関係しない。

##### 起点 `fact_orders` からの多側へのホップの木

```mermaid
flowchart TD
    FO["fact_orders<br/>起点"]
    FOL["fact_order_lines"]
    LE["line_events"]
    DP["dim_products<br/>一側へのホップで付く"]
    FS["fact_shipments"]
    FO -->|"多側へ"| FOL
    FO -->|"多側へ"| FS
    FOL -->|"多側へ"| LE
    FOL -.->|"一側へ"| DP
```

| # | 述語 | 左の多側へのホップ | 右の多側へのホップ | 判定 | 理由 |
| --- | --- | --- | --- | --- | --- |
| 1 | `AMOUNT < dim_products.PRICE` | なし | `lines` | 通る | 空は何の先頭部分でもある |
| 2 | `fact_order_lines.QTY > dim_products.STOCK` | `lines` | `lines` | 通る | 同じ並び |
| 3 | `line_events.SEQ > dim_products.PRICE` | `lines, events` | `lines` | 通る | `lines` が先頭部分 |
| 4 | `fact_order_lines.QTY > dim_members.QTY_LIMIT` | `lines` | なし | 通る | `dim_members` は起点から一側へ辿る。基底側 |
| 5 | `fact_order_lines.QTY > fact_shipments.WEIGHT` | `lines` | `shipments` | **落ちる** | `fact_orders` で経路が 2 本に分かれる |
| 6 | `line_events.SEQ > fact_shipments.WEIGHT` | `lines, events` | `shipments` | **落ちる** | 同上 |

3 が通るのは、1 本の `EXISTS` の連鎖が `l` と `pr` と `e` をすべて束縛できるためである。

```sql
-- 3 の描画。dim_products は lines に LEFT JOIN で付き、line_events は入れ子の EXISTS になる
WHERE EXISTS (
  SELECT 1
  FROM warehouse.fact_order_lines AS l
  LEFT JOIN warehouse.dim_products AS pr
    ON l.PRODUCT_ID = pr.PRODUCT_ID
  WHERE l.ORDER_ID = o.ORDER_ID
    AND EXISTS (
      SELECT 1
      FROM warehouse.line_events AS e
      WHERE e.LINE_ID = l.LINE_ID
        AND e.SEQ > pr.PRICE
    )
)
```

5 が落ちるのは、`l` と `s` を同時に束縛する連鎖が組めないためである。組むと直積になる。

```sql
-- 5 を無理に描いた場合（採らない）。「ある明細とある配送の組」になる
WHERE EXISTS (
  SELECT 1
  FROM warehouse.fact_order_lines AS l
  WHERE l.ORDER_ID = o.ORDER_ID
    AND EXISTS (
      SELECT 1
      FROM warehouse.fact_shipments AS s
      WHERE s.ORDER_ID = o.ORDER_ID
        AND l.QTY > s.WEIGHT       -- どの明細とどの配送を対応させるかが宣言されていない
    )
)
```

「数量が配送重量を上回る明細がある注文」と読めるが、書いた人はたいてい「その明細を含む配送」との対応を意図している。対応付けを宣言する場所が無いまま直積を返すより、落とす方が正直である。逃げ先は述語のエスケープハッチ。

##### 起点 `dim_members` での判定

`attribute_subsegment` では木が 1 段深くなる。規則は変わらない。

| # | 述語 | 左の多側へのホップ | 右の多側へのホップ | 判定 |
| --- | --- | --- | --- | --- |
| 7 | `fact_orders.AMOUNT > CREDIT_LIMIT` | `orders` | なし | 通る |
| 8 | `fact_orders.AMOUNT > fact_shipments.WEIGHT` | `orders` | `orders, shipments` | 通る |
| 9 | `fact_order_lines.QTY > fact_shipments.WEIGHT` | `orders, lines` | `orders, shipments` | **落ちる** |

5 と 9 は同じ形である。起点が変わっても、経路が分かれる位置が `fact_orders` である点は変わらない。

---

#### 5. 集約サブセグメントの述語から population への一側への到達も許す

次の 2 つは同じ集合を返す。`MEMBERSHIP_TIER` は会員ごとに 1 つなので、注文の絞り込みに入れても件数が変わらない。

```yaml
# A. 一側への到達を使う
kind: aggregate_subsegment
dataset: fact_orders
where:
  kind: and
  nodes:
    - {kind: predicate, field: AMOUNT, op: gt, value: 10000}
    - {kind: predicate, field: "dim_members.MEMBERSHIP_TIER", op: eq, value: GOLD}
having: {kind: metric, name: order_count, op: gte, value: 3}
```

```yaml
# B. intersect で分ける（現行で書ける）
kind: intersect
nodes:
  - kind: attribute_subsegment
    where: {kind: predicate, field: MEMBERSHIP_TIER, op: eq, value: GOLD}
  - kind: aggregate_subsegment
    dataset: fact_orders
    where: {kind: predicate, field: AMOUNT, op: gt, value: 10000}
    having: {kind: metric, name: order_count, op: gte, value: 3}
```

A を禁じるには「一側へ辿って population に着いたら落とす」という規則が要る。population の先にある outrigger（`dim_members → dim_prefecture`）も同じ扱いになる。一方、`fact_order_lines` から `dim_products` への一側への到達は会員ごとに一定でないので禁じられない。つまり禁止側に回ると、一側の到達先を population 以降かどうかで 2 種類に分ける規則が要る。

規則を分けないほうが仕様が短い。A と B のどちらかに正規化するかは T14（TASK-12） が判断する。

---

#### 6. 複数経路のモデルは検査で落とす。セグメント側に逃げ道を作らない

R1 は案 3 の `via` を省略可能キーとして予約することを勧めているが、予約しない。

複数経路のモデルは `semantic-model.md` の不変条件「各データセットは population への経路をちょうど 1 本だけ持つ」に違反している。T1 決定 10 がこれを検査に昇格させた。回避は、同一物理テーブルを複数のデータセットとして宣言することである。

```yaml
datasets:
  - {id: dim_products_ordered,  source: warehouse.dim_products}
  - {id: dim_products_returned, source: warehouse.dim_products}
```

`via` を予約しない理由は、モデルの是正がデータチームの責務だからである。マーケターがキャンペーン 1 本ごとに経路を書いて回避すると、経路の選択がセグメント仕様側に散らばる。semantic model が単一の情報源である状態が崩れる。

副次的な利点として、R1 が案 3 の pros に挙げた「SCD の期間結合がどの関係で起動されるか読める」もほぼ失われない。`dim_products_at_order` / `dim_products_current` のように分けて宣言する以上、時点はデータセットの `id` に現れる。

---

#### 7. 検査

`id` と field の `name` の両方でドットを禁じると、参照トークンに含まれるドットは 0 個か 1 個に定まる。ドットが 3 個ある `"this.is.id.column"` は、semantic model と突き合わせる前に Stage 1 で落ちる。

`id` だけを禁じる案も検討した。参照を最初のドットで割れば境界は一意に定まる。しかし修飾の省略（決定 2）と組み合わせると穴が開く。`field: "a.b"` が「起点の `a.b` という field」なのか「データセット `a` の field `b`」なのか決まらない。そのため field の `name` でも禁じる。

| 新番号 | 置き場所 | 検査 | 対応する N ケース |
| --- | --- | --- | --- |
| segment-spec 13 | Stage 1 | 参照トークン（`predicate.field` と `{kind: field}` の `name`）のドットが 0 個か 1 個である | N20 |
| segment-spec 14 | Stage 2 | 述語 1 個が名指しする 2 つのデータセットについて、起点からの多側へのホップの並びが入れ子である | N21 |
| semantic-model 8 | ─ | データセットの `id` にドットが含まれない | N22 |
| semantic-model 9 | ─ | field の `name` にドットが含まれない | N23 |

既存の検査 5 / 7 / 8 は文言だけ広げた。番号は動かしていない。

```markdown
<!-- 改修前 -->
| 5 | `attribute_subsegment` の述語の `field` が データセットが持っている実際のfield名である |
| 7 | `aggregate_subsegment` の述語の `field` が、その `dataset` の field 名である |
| 8 | `{kind: field, name: X}` の `X` が`dataset` の field 名である |
```

```markdown
<!-- 改修後 -->
| 5 | `attribute_subsegment` の述語の `field` が、起点（`population`）または到達先の field 名である |
| 7 | `aggregate_subsegment` の述語の `field` が、起点（`dataset`）または到達先の field 名である |
| 8 | `{kind: field, name: X}` の `X` が、起点または到達先の field 名である |
```

番号を末尾に足したのは、`test-cases.md` の N ケースが `segment-spec N` / `semantic-model N` という形で番号を直接指しているためである。13 が Stage 1 の表に並ぶのは見た目が悪い。再編は T5（TASK-51） が行う。

---

#### 採らなかった案

R1 の案 2（構造化参照）と案 3（`via` で経路明示）を、エンジンの工程ごとに比べた。

| 工程 | 案 1（2 部ドット） | 案 2（構造化） | 案 3（`via`） |
| --- | --- | --- | --- |
| 1. 参照を dataset と field に割る | ドットで分割する | **不要** | `via` が配列なら不要 |
| 2. dataset と field の実在確認 | 同じ | 同じ | 同じ |
| 3. 起点から到達先への経路を出す | 木の一意経路を探索 | 同じ | 探索が**検証に変わる** |
| 4. 経路の形 `(1:N)* → (N:1)*` の検査 | 同じ | 同じ | 同じ |
| 5. NNF 化と `EXISTS` 境界の決定 | 同じ | 同じ | 同じ |
| 6. `JOIN` / `EXISTS` の描画 | 同じ | 同じ | 同じ |
| 追加で要る検査 | ─ | ─ | `via` が導出可能な経路と一致するか |

案 2 が省くのは工程 1 だけである。工程 2 以降は同じ処理になる。そして工程 1 は、`id` にドットを禁じる検査（semantic-model 8）を足せば「最初のドットで割る」だけになる。案 2 の利得は検査 1 本で消える。

案 3 は工程 3 を探索から検証に変えるだけで、検査が 1 本増える。エンジンは楽にならない。案 3 が効くのはエンジンではなく、受け付けられる semantic model の範囲である。決定 6 でその範囲を広げないと決めた。

| 項目 | 案 1 | 案 3 |
| --- | --- | --- |
| 単純な 1 ホップの記述量 | `field: "dim_products.CATEGORY"` | 経路も毎回書く |
| 仕様の面積 | 「参照トークンは `<id>.<field>`」の 1 行 | path の文法＋整合検査 |
| Ossie との関係 | 式言語（`FieldExpr: Field \| Field '.' Field`）と同形 | 逸脱 |
| T1 決定 10 | そのまま | 開け直す |

---

#### 文書の改修

| 文書 | 改修内容 | 担当 |
| --- | --- | --- |
| `segment-spec.md` | Reachable Fields 節を新設。記法・省略・経路・多側へのホップの制約 | **本チケットで完了** |
| `segment-spec.md` | Set Expressions の Important Notes を起点の言い方に直す | **本チケットで完了** |
| `segment-spec.md` | Predicate Expressions の Schema / Important Notes / Examples | **本チケットで完了** |
| `segment-spec.md` | Values の Value Nodes の `name` の説明 | **本チケットで完了** |
| `segment-spec.md` | 検査 5 / 7 / 8 の文言拡張、検査 13 / 14 の追加 | **本チケットで完了** |
| `semantic-model.md` | 検査 8 / 9 の追加。`id` と field `name` の説明にドット禁止を追記 | **本チケットで完了** |
| `test-cases.md` | N20〜N23 の追加 | **本チケットで完了** |
| `CONTEXT.md` | `属性サブセグメント` の定義を到達込みに書き直し、予告文を削除 | **本チケットで完了** |
| `CONTEXT.md` | 用語「到達列」を追加 | **本チケットで完了** |
| `sql-generation.md` | 到達列の描画（多側へのホップは `EXISTS`、一側へのホップは `LEFT JOIN`） | T16（TASK-14） |
| `semantic-model.md` | メトリック式の `<テーブル名>` を `id` に統一 | T4（TASK-40） |

`CONTEXT.md` の `属性サブセグメント` の改修は次のとおり。

```markdown
<!-- 改修前 -->
**属性サブセグメント**:
populationデータセットがもつ列を使った述語を当てて作るサブセグメント。集約を伴わない。

**`集約サブセグメント` との軸は「集約を伴うか」1 本**であり、`属性` はそれを内容の側から言った名前
である。将来、N:1 の関係で到達したデータセットの列や、SCD の時点解決で 1 行に定まった列を参照する
形を足すときも、集約を伴わないためこの語の定義が広がる。
```

```markdown
<!-- 改修後 -->
**属性サブセグメント**:
population を起点に、population 自身の列と到達列を使った述語を当てて作るサブセグメント。
集約を伴わない。

**`集約サブセグメント` との軸は「集約を伴うか」1 本**であり、`属性` はそれを内容の側から言った名前
である。
```

予告文を削ったのは、予告が実現したためである。加えて予告の「N:1 の関係で到達した」という限定は、T1 決定 1 で多側への到達を許した今は実際より狭い。

`集約サブセグメント` の定義には触れていない。「対象のデータセットは population の `population_key` と同じ値域の列を自分の列として 1 本持つ」という記述は T3（TASK-29） が多段キー解決を決めるときに動く。

---

#### 他チケットへの申し送り

| チケット | 送る内容 |
| --- | --- |
| T3（TASK-29） | `CONTEXT.md` の `集約サブセグメント` の定義を直す担当。「対象のデータセットは `population_key` と同じ値域の列を 1 本持つ」が多段キー解決で変わる |
| T4（TASK-40） | 参照トークンは `<データセット id>.<field 名>`。左側は `id` であり `name` ではない。`semantic-model.md` の Metrics / Expression が言う `<テーブル名>` をこの規則に揃える。`id` と field `name` のドット禁止（検査 8 / 9）がメトリック式にも効く |
| T5（TASK-51） | 検査 13 / 14（segment-spec）と 8 / 9（semantic-model）を末尾に足した。N20〜N23 も足した。番号を再編してよい。再編するときは `test-cases.md` の N ケースも合わせて振り直す。検査 5 / 7 / 8 は文言だけ広げた |
| T11（TASK-9） | population 起点の到達を許した。一側への到達は `LEFT JOIN`、多側への到達は `EXISTS`。`on` が相手を 1 行に定めないときに `population_key` の一意性が崩れる論点は T11 が持つ |
| T14（TASK-12） | 決定 5 の A と B は同じ集合を返す。どちらかに正規化するかを判断する |
| T16（TASK-14） | 到達列の描画。決定 3 と決定 4 の SQL をそのまま使える |
| T18（TASK-16） | Golden ケース 5 本。修飾なし（起点の列）／修飾あり・起点自身を明示／右辺が到達列／population 起点の多側への到達／集約サブセグメントから population への一側への到達 |
| T22（TASK-21） | 経路の形だけを持つ。構文のケースは T18 に置いた |

---

#### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| データセットへの参照はすべて `id` で行う | `semantic-model.md` Datasets の `id` 行 | **未検査。** 参照の綴りを見る検査は無い |
| メトリック式の列は `<テーブル名>.<field 名>` で書く | `semantic-model.md` Metrics / Expression | **未検査。** 式の構文を見る検査は無い |
| 各データセットは population への経路をちょうど 1 本だけ持つ | `semantic-model.md` Relationships の Important Notes | **未検査。** T5 が検査に昇格させる |
| `id` と field `name` にドットが無ければ参照トークンの境界が一意に定まる | 本セッションでの導出 | **未検査。** 検査 8 / 9 を宣言したが実装は無い |
| 到達の起点は集約対象と population の両方 | T1 決定 2 | **未検査。** 仕様上の決定であり、検査は無い |
| 1:N 到達は `EXISTS` の相関サブクエリで描く | T1 決定 1・4 | **未検査。** 生成 SQL の規則であり、`sql-generation.md` は未執筆 |
| メトリック式は多側の列を参照できない | T1 決定 7 | **未検査。** 検査に落とすのは T5。述語には適用されない |
| 上に載せた SQL が実際に動く | 本セッションで手で組み立てた | **未検査。** 実 DB でも sqlglot でも実行していない |
| 決定 4 の 9 ケースの判定が正しい | 本セッションで多側へのホップの並びを手で追った | **未検査。** 形式的な証明はしていない |
| 決定 5 の A と B が同じ集合を返す | 本セッションでの導出。`MEMBERSHIP_TIER` が会員ごとに 1 つであることに依存する | **未検査。** `cardinality: many_to_one` の宣言が正しいことに乗っている |
| 先行事例の記法が 2 系統（平坦 2 部 / 経路明示）に割れる | `research/R1-reached-field-syntax.md` の比較表（各社公式ドキュメントの一次情報） | **未検査。** 外部仕様であり本ツールは追随を保証しない |
| Ossie の式言語は識別子を 2 部に限る | `research/R1-reached-field-syntax.md` の Ossie 節（`expression_language.md`） | **未検査。** 同上 |

#### Addendum（T29 「同じ集合を返す」に条件を足す（TASK-28） の作業中に発見、2026-11-14 追記）

決定 5 の「次の 2 つは同じ集合を返す」は、決定 5 の例（`gte 3`）では正しい。一般化すると誤りで、次の 2 つがそろうときに限って同じ集合を返す。

- 属性サブセグメントに移す部分が、`where` 全体か、最上位の `and` の子である。移す部分は、population の列と、population から一側へ辿った先の列だけを参照する。`or` や `not` を含んでもよい
- `having` が 0 行キーで真にならない。0 行キーの値は、`kind: metric` ではメトリックの `default_value`（宣言が無ければ NULL）、`kind: sql` では `default_value`（宣言が無ければ除外）である

決定 5 の例で `having` を `{kind: metric, name: order_count, op: eq, value: 0}` にすると、A と B は違う集合を返す。A では SILVER 会員の注文が `where` ですべて除かれ、`order_count` が `default_value: 0` になって `eq 0` を満たす。そのため A は、B に「GOLD でない会員すべて」を足した集合を返す。DuckDB で実行した表は T29 の「反例」にある。

あわせて次の 2 か所も、上の条件付きで読む。

- 「他チケットへの申し送り」の T14 宛ての行「決定 5 の A と B は同じ集合を返す」
- 「この Resolution の前提」の行「決定 5 の A と B が同じ集合を返す」

`segment-spec.md` の Reachable Fields の Important Notes にこの条件を書いた。条件は `tests/test_same_set.py` が DuckDB で確かめている。
<!-- SECTION:FINAL_SUMMARY:END -->
