---
id: TASK-60
title: T58 semantic model に計算列を足す
status: 対応待ち
assignee:
  - '@職人-60'
created_date: '2026-12-26T18:16:51Z'
updated_date: '2026-12-28T07:22:22Z'
field_updated_at:
  status: '2026-12-28T07:22:22.617Z'
  assignee: '2026-12-28T07:13:07.868Z'
  labels: '2026-12-26T18:39:12.119Z'
  content: '2026-12-28T07:22:22.036Z'
labels:
  - wayfinder:grilling
milestone: m-1
dependencies: []
references:
  - 仕様書
  - 利用ガイド
  - アーキテクチャ文書と用語集
ordinal: 60000
workflow_history:
  - at: '2026-12-26T18:16:51Z'
    status: To Do
  - at: '2026-12-28T06:22:25Z'
    from: To Do
    status: 対応待ち
  - at: '2026-12-28T07:13:07Z'
    from: 対応待ち
    status: In Progress
  - at: '2026-12-28T07:21:17Z'
    checked: {dod: [2, 4]}
  - at: '2026-12-28T07:22:22Z'
    from: In Progress
    status: 対応待ち
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

semantic model のデータセットに、計算で求める列（仮称「計算列」）を宣言できるようにする。その宣言の形、参照の規則、用語を決める。

### 背景

T28 検査 10 にメトリックの dataset の一致を書くか決める（TASK-27） で出た論点である。

「配送済みの注文について、DVD の点数の合計が 3 以上の会員」には、2 通りの解釈がある。どちらも必要な場面がある。

| 解釈 | 集約する行 | `CATEGORY = DVD` が判定する行 |
| --- | --- | --- |
| C1 | 配送済みの注文の、DVD の明細 | 集約する明細そのもの |
| C2 | 配送済みで DVD を含む注文の、全明細 | その明細の注文（DVD の明細を 1 つでも含むか） |

いまの仕様では、どちらもエスケープハッチなしには書けない。`authoring.md`「メトリックと述語が別々の子を要る問い」は、C1 から DVD の条件を除いた問いを、次のエスケープハッチで書いている。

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

起点を変えても書けない理由は、T28（TASK-27） の Resolution の決定 1 にある。C1 と C2 の SQL も、そこに載せた。書き分けの軸は「述語が集約する行を判定するか、その祖先を判定するか」である（T28（TASK-27） の Resolution の決定 1）。

注文に集計の計算列を足すと、祖先の判定が一側への到達になり、どちらも書ける。名前と構文は仮である。

| 計算列 | 付け先 | 中身 |
| --- | --- | --- |
| `DVD_LINES` | `fact_orders` | その注文の明細のうち、`CATEGORY = DVD` の行数 |
| `DELIVERED_SHIPMENTS` | `fact_orders` | その注文の配送のうち、`STATUS = delivered` の行数 |

```yaml
# C1
dataset: fact_order_lines
where:
  kind: and
  nodes:
    - {kind: predicate, field: CATEGORY, op: eq, value: DVD}
    - {kind: predicate, field: "fact_orders.DELIVERED_SHIPMENTS", op: gte, value: 1}
having: {kind: metric, name: item_count, op: gte, value: 3}
```

```yaml
# C2
dataset: fact_order_lines
where:
  kind: and
  nodes:
    - {kind: predicate, field: "fact_orders.DVD_LINES", op: gte, value: 1}
    - {kind: predicate, field: "fact_orders.DELIVERED_SHIPMENTS", op: gte, value: 1}
having: {kind: metric, name: item_count, op: gte, value: 3}
```

T1 決定 7 が書けないとした二段集約（「3 点以上入っている注文を 5 件以上した会員」）も、注文に `SUM(fact_order_lines.QTY)` の計算列（仮に `ITEM_QTY`）を足せば書ける。

```yaml
# いまの書き方（T1 決定 7）
dataset: fact_orders
where:
  kind: sql
  expression: "(SELECT SUM(l.QTY) FROM warehouse.fact_order_lines l
                WHERE l.ORDER_ID = fact_orders.ORDER_ID) >= 3"
having: {kind: metric, name: order_count, op: gte, value: 5}
```

```yaml
# 計算列を使う書き方
dataset: fact_orders
where: {kind: predicate, field: ITEM_QTY, op: gte, value: 3}
having: {kind: metric, name: order_count, op: gte, value: 5}
```

計算列が別の計算列を参照する例は 2 つ出た（決めること 4）。

- 行レベルの計算列が集計の計算列を参照する。`fact_orders.HAS_DVD = DVD_LINES >= 1`
- 集計の計算列が子の計算列を集約する。会員に付けた「DVD を含む注文の件数」が `fact_orders.HAS_DVD` を数える

#### Hightouch の Trait

公式ドキュメント（`docs.hightouch.com/customer-studio/traits`、同 `audience-filters`）で確かめた事実は次のとおり。

| 項目 | 内容 |
| --- | --- |
| 付けるモデル | parent model を推奨する。related model と event model にも付けられる。購入のモデルに「その購入に高額商品がいくつ含まれるか」を付ける例がある |
| 集約する範囲 | 1 つの Trait は 1 つの related model か event model を集約する。多段の関係を辿れるかは書かれていない |
| 絞り込み条件 | Trait の定義に含まれる |
| SQL Aggregation | 列を参照する SQL を書き、既定値と結果の型を指定する |
| SQL Formula | 集約しない行レベルの計算。そのモデルの列、merged field、Trait を参照する。他の SQL Formula は参照できない |
| インライン Trait | Audience の中で作り、その Audience だけで使う |

### 決まっていること

T28 のセッションで、ユーザーが決めた。T28 の Resolution の「他チケットへの申し送り」にも同じ内容を載せている。

| 決定 | 内容 |
| --- | --- |
| 付け先 | どのデータセットにも付けられる。population に限らない |
| 種類 | 少なくとも、集計の計算列と行レベルの計算列の 2 つ |
| 宣言する場所 | semantic model だけ。セグメント仕様にインラインで書く形は入れない。モデルを作る人とセグメントを書く人の分担は、将来 UI の権限分離で支える |
| 用語 | 「Trait」は使わない |

### 決めること

1. **用語。** 候補は「計算列」「派生列」など。種類ごとの呼び分けも決める。決めたら `CONTEXT.md` に足す。
2. **semantic model のどこに置くか。** Fields を広げて種別を持たせるか、Metrics と並ぶ新しい節を足すか。Fields を広げると、セグメント仕様の参照トークンは変わらない。
3. **集計の計算列が集約する行。** 推奨は、集約する元のデータセットを計算列ごとに 1 つ宣言し、元から付け先へ一側へのホップだけで辿れることを求める形。絞り込み条件と集約式は、元のデータセットとそこから一側へ届く列を参照する。
4. **計算列が別の計算列を参照できるか。** 推奨は、参照を許し、閉路を semantic model の検査で落とす形。
5. **メトリックとの関係。** メトリックは「population に寄せる集計」で、絞り込み条件をサブセグメントの `where` から受け取る。集計の計算列は条件を定義に固定する。両者を別の仕組みのまま残すか。
6. **行レベルの計算列の式。** Fields の `expression` は「単純な列参照のみ」としている。これを緩める範囲。
7. **0 行の扱い。** 集約する元の行が無い付け先の行で、集計の計算列が何を返すか。メトリックの `default_value` と揃えるか。
8. **仕様に入れるか。** 入れるなら、マップの Destination にある新機能と同じく、`docs/spec/` の仕様、`test-cases.md` の行、golden ファイルまで作る。

### 申し送られたこと

| 出どころ | 内容 |
| --- | --- |
| マップの Not yet specified「JSON の列から値を取り出す条件」 | 行レベルの計算列で書けるかを、決めること 6 で扱う。T42 の末尾の取り出し（`RIGHT(MEMBER_ID, 1)`）も同じ |
| T28 | 計算列を仕様に入れるなら、`authoring.md`「メトリックと述語が別々の子を要る問い」を書き直す |

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| メトリック式は、メトリックの `dataset` から一側へのホップだけで届く列を参照する | `semantic-model.md` 検査 12 | 検査で保証される |
| メトリックの `dataset` と起点が一致する | `segment-spec.md` 検査 10 | 検査で保証される |
| 参照トークンは `<データセット id>.<field 名>` の 2 部で、経路を書かない | `segment-spec.md` Reachable Fields、検査 4 | 検査で保証される |
| 起点から述語の到達先への経路は `(1:N)* → (N:1)*` の形に限る | `segment-spec.md` 検査 15 | 検査で保証される |
| C1 と C2 がどちらも必要な場面がある | T28（TASK-27） の Resolution の決定 1 | **未検査。** 実際の業務データの条件で確かめてはいない |
| Hightouch の Trait の振る舞い | 上の公式ドキュメント | **未検査。** 公式ドキュメントの記述で、動作は確かめていない |

---
元ファイル: `docs/wayfinder/tickets/T58-computed-columns.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 用語を決める（候補は「計算列」「派生列」。種類ごとの呼び分けを含む。「Trait」は使わない）
- [ ] #2 semantic model のどこに置くか決める（Fields を広げて種別を持たせる / Metrics と並ぶ新しい節）
- [ ] #3 集計の計算列が集約する行を決める（推奨は元のデータセットを 1 つ宣言し、付け先へ一側へのホップだけで辿れることを求める）
- [ ] #4 計算列が別の計算列を参照できるか決める（推奨は参照を許し、閉路を検査で落とす）
- [ ] #5 メトリックと集計の計算列を別の仕組みのまま残すか決める
- [ ] #6 行レベルの計算列の式で、Fields の「単純な列参照のみ」をどこまで緩めるか決める（JSON の値の取り出し、末尾の取り出しを含む）
- [ ] #7 集約する元の行が無いときに何を返すか決める（メトリックの default_value と揃えるか）
- [ ] #8 仕様に入れるか決める（入れるなら docs/spec/、test-cases.md、golden ファイルまで作る）
- [ ] #9 仕様に入れる場合は、用語を CONTEXT.md に足し、authoring.md「メトリックと述語が別々の子を要る問い」を書き直す（書き直しを別チケットにするなら起票する）
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 受け入れ条件をすべて確認した
- [x] #2 uv run pytest、uv run ruff check、uv run lint-imports、uv run ty check、backlog doctor が成功する
- [ ] #3 決定を伴う場合は、決定と理由を Final Summary か backlog decision に記録した（チケット本文の「Resolution」は Final Summary に書く）
- [x] #4 Final Summary に、変更点、理由、実行した確認と結果、申し送りを書いた
- [ ] #5 未回答の質問が無い
- [ ] #6 残った問題を新しいチケットにした
- [ ] #7 工場長が受入試験のケースを消化し、受入OKにした
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. 仕様（docs/spec/）、用語集、ガイド、T28（TASK-27）の Resolution、コード（semantic_model、compile）を読み、前提を確かめる。
2. 受け入れ条件 #1〜#8 の決定案を作る。選ばなかった案と理由を付ける。
3. 提案の SQL を手で書き、DuckDB で実行する。C1、C2、二段集約が、いまのエスケープハッチや直接の SQL と同じ会員を返すか確かめる。
4. 現行の読み込みと sqlglot が提案の宣言や式をどう扱うかを確かめる。
5. Final Summary に決定案を書き、発注者の判断が要る点を task ask で聞く。docs/spec/ と src/ は変更しない。
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
ネクストアクション: 発注者が Qネクストアクション: 班長が割り当てた職人が作業する。A の Q1〜Q4 に回答する。

受入試験ケース
1. Final Summary を読む。期待: 受け入れ条件 #1〜#8 のそれぞれに、決定案、選ばなかった案、理由がある。
2. C1、C2、二段集約の例を確かめる。期待: 提案の書き方で3つとも表せる。
3. git diff main を見る。期待: 発注者の承認前は docs/spec/ が変わっていない。
<!-- SECTION:NOTES:END -->

## Comments

<!-- COMMENTS:BEGIN -->
created: 2026-12-28T06:58:38Z

---

この受け入れ条件でOKです。

---

author: @班長
created: 2026-12-28T07:12:57Z

---

発注者が 2026-12-28 の Comment で受け入れ条件を承認した。

---
<!-- COMMENTS:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
# TASK-60 計算列の決定案（発注者の承認待ち）

semantic model に「集計の計算列」と「行レベルの計算列」を足し、仕様に入れることを提案します。どちらもデータセットの `fields` に書きます。`docs/spec/` と `src/` は変えていません。

## 決定案の一覧

| # | 論点 | 案 | 選ばなかった案と理由 |
| --- | --- | --- | --- |
| 1 | 用語 | 「計算列」。種類は「集計の計算列」「行レベルの計算列」 | 「派生列」: SQL の派生テーブル（FROM 句のサブクエリ）と紛れる。「仮想列」: DB 製品の列機能と紛れる。「Trait」: 使わないと決定済み |
| 2 | 置き場所 | `fields` に足す。`expression` / `row_expression` / `aggregate` のどれか 1 つを書く | 新しい節 `computed_columns`: 付け先の指定と集約元の指定で `dataset` が 2 つになる。名前の重複も 2 か所を調べる |
| 3 | 集約する行 | 元データセットを 1 つ宣言する。付け先へ一側ホップだけで辿れることを求める | 経路を列挙する: 経路は関係から 1 本に決まるので不要。元を宣言せず式から推定する: `COUNT(*)` で決まらない |
| 4 | 計算列の参照 | 許す。閉路は検査で落とす | 禁止: `HAS_DVD` や「DVD を含む注文の件数」が書けない |
| 5 | メトリックとの関係 | 別の仕組みのまま残す | 集計の計算列がメトリック名を参照する: 式を 1 回で書けるが、計算列のためだけのメトリックが `having` の候補に増える。1 つに統合する: 仕様の書き直しが大きい |
| 6 | 行レベルの式 | 問い合わせ・集約・ウィンドウ関数を含まない SQL の式を許す。JSON の取り出しは保証しない | 使える関数を列挙する: 一覧の保守が要る。`expression` を式に広げる: 空白などを含む物理列名の扱いが変わる |
| 7 | 元の行が無いとき | メトリックと同じ。`default_value` があればその値、無ければ NULL | COUNT だけ自動で 0: メトリックと規則が分かれる |
| 8 | 仕様に入れるか | 入れる。`docs/spec/`、`test-cases.md`、golden まで（実装は別） | 入れない: 下の 3 例は今もエスケープハッチで書けるが、セグメント仕様に物理テーブル名と SQL を毎回書く |

## 宣言の例

`docs/guide/authoring.md` の通販モデルに足す部分です。`CATEGORY` は `dim_products` の列です。

```yaml
datasets:
  - id: fact_orders
    fields:
      - name: DVD_LINES               # 集計の計算列: 注文ごとの DVD の明細行数
        datatype: Integer
        default_value: 0
        aggregate:
          dataset: fact_order_lines
          expression: COUNT(fact_order_lines.LINE_ID)
          where: dim_products.CATEGORY = 'DVD'
      - name: DELIVERED_SHIPMENTS     # 注文ごとの配送済みの配送回数
        datatype: Integer
        default_value: 0
        aggregate:
          dataset: fact_shipments
          expression: COUNT(fact_shipments.SHIPMENT_ID)
          where: fact_shipments.STATUS = 'delivered'
      - name: ITEM_QTY                # 注文ごとの点数
        datatype: Integer
        default_value: 0
        aggregate:
          dataset: fact_order_lines
          expression: SUM(fact_order_lines.QTY)
      - name: HAS_DVD                 # 行レベルの計算列が、集計の計算列を参照する
        datatype: Boolean
        row_expression: fact_orders.DVD_LINES >= 1

  - id: dim_members
    fields:
      - name: DVD_ORDER_COUNT         # 集計の計算列が、子の計算列を参照する
        datatype: Integer
        default_value: 0
        aggregate:
          dataset: fact_orders
          expression: COUNT(fact_orders.ORDER_ID)
          where: fact_orders.HAS_DVD = TRUE
      - name: MEMBER_SUFFIX           # 末尾 1 文字
        datatype: String
        row_expression: RIGHT(dim_members.MEMBER_ID, 1)
```

## C1、C2、二段集約

C1 は「配送済みの注文の DVD 明細が合計 3 点以上の会員」です。

```yaml
kind: aggregate_subsegment
dataset: fact_order_lines
where:
  kind: and
  nodes:
    - {kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}
    - {kind: predicate, field: "fact_orders.DELIVERED_SHIPMENTS", op: gte, value: 1}
having: {kind: metric, name: item_count, op: gte, value: 3}
```

C2 は「配送済みで DVD を含む注文の、全明細が合計 3 点以上の会員」です。C1 と違うのは `where` の 1 つ目だけです。

```yaml
# C1
- {kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}
```

```yaml
# C2
- {kind: predicate, field: "fact_orders.DVD_LINES", op: gte, value: 1}
```

二段集約は「3 点以上入っている注文を 5 件以上した会員」です。

```yaml
kind: aggregate_subsegment
dataset: fact_orders
where: {kind: predicate, field: ITEM_QTY, op: gte, value: 3}
having: {kind: metric, name: order_count, op: gte, value: 5}
```

## 生成する SQL の形

計算列は、付け先の `ORDER_ID` などで集約したサブクエリを `LEFT JOIN` します。C1 の形は次のとおりです。別名は説明用です。

```sql
SELECT p.MEMBER_ID
FROM warehouse.dim_members p
LEFT JOIN (
  SELECT o.MEMBER_ID AS k, SUM(l.QTY) AS m
  FROM warehouse.fact_order_lines l
  LEFT JOIN warehouse.fact_orders o ON l.ORDER_ID = o.ORDER_ID
  LEFT JOIN warehouse.dim_products pr ON l.PRODUCT_ID = pr.PRODUCT_ID
  LEFT JOIN (                                   -- DELIVERED_SHIPMENTS
    SELECT s.ORDER_ID AS k, COUNT(s.SHIPMENT_ID) AS v
    FROM warehouse.fact_shipments s
    WHERE s.STATUS = 'delivered'
    GROUP BY s.ORDER_ID
  ) c ON o.ORDER_ID = c.k
  WHERE pr.CATEGORY = 'DVD' AND COALESCE(c.v, 0) >= 1
  GROUP BY o.MEMBER_ID
) a ON p.MEMBER_ID = a.k
WHERE COALESCE(a.m, 0) >= 3
```

多側ホップの先の計算列（会員から `fact_orders.ITEM_QTY` など）は、この `LEFT JOIN` を `EXISTS` の中に置きます。

## 仕様にするときの規則

### 集計の計算列

- `aggregate.dataset` は付け先と別のデータセットにする。付け先へは一側ホップだけで辿る。
- 検査 8 により、2 つのデータセットの経路は 1 本に決まる。
- 経路の最後の関係は、`on` がすべて `eq` のものに限る。期間の条件があると `GROUP BY` で集約できないためです。
- `expression` と `where` の列の規則は、メトリック式と同じです。元データセットと、そこから一側ホップで届く列だけを使います。
- `where` は SQL の条件式の文字列です。問い合わせと集約関数は書けません。
- セグメント仕様の `where` は、計算列の集約対象を絞りません。「過去 90 日の件数」は、期間を含めた別の計算列にします。期間には `CURRENT_DATE` を使えます。

### 参照

- 計算列は、述語とメトリック式から通常の field と同じ `<データセット id>.<field 名>` で参照します。
- `population_key` と関係の `on` には使えません。
- 計算列どうしの参照が閉路になる宣言は、検査で落とします。
- エスケープハッチの `{{ }}` タグでは参照できます。サブクエリ内に直接書いた物理列名では参照できません。

### 行レベルの式と JSON

- 式が使える列は、自分のデータセットと一側ホップで届くデータセットの列です。
- 式の意味と型は検査しません。`RIGHT` を数値の列に使う誤りは、実行時まで分かりません。
- JSON の取り出しは dialect が決まるまで保証しません。現在の dialect は ANSI だけです。
- sqlglot は `JSON_VALUE(PROFILE, '$.plan')` をそのまま出力します。
- `PROFILE ->> '$.plan'` は `JSON_EXTRACT_SCALAR(...)` に書き換わります。
- `PROFILE:plan` はエラーにならず、別名の指定として読まれます。

### 0 件のとき

`default_value` は、参照する場所すべてで適用します。付け先の行が無い場合も同じ値です。

| `DVD_LINES eq 0` を DVD の無い注文に当てる | 結果 |
| --- | --- |
| `default_value: 0` あり | 選ばれる |
| `default_value` なし（NULL） | 選ばれない。`not (DVD_LINES gte 1)` でも選ばれない |

行レベルの計算列には `default_value` を置きません。必要なら式に `COALESCE` を書きます。

## Apache Ossie との差

Ossie の field の式は、集約を含まないスカラー式です。他の field や他のデータセットは参照できません。出典は `apache/ossie` の main にある `core-spec/spec.md`（2026-12-28 取得）です。

このため `aggregate` と `row_expression` は pickset の拡張になります。集計の計算列は `expression` を持たないので、Ossie の field の形にも合いません。Ossie との互換を優先するなら、#2 は新しい節 `computed_columns` が候補です。

## 確認したこと

- 上の形の SQL を手で書き、DuckDB で 300 通りの乱数データに実行しました。
  - C1 と C2 は、`EXISTS` を使う直接の SQL と同じ会員を返しました。
  - 二段集約は、ガイドのエスケープハッチから生成した SQL と同じ会員を返しました。
  - `DVD_ORDER_COUNT >= 2`、会員から `ITEM_QTY >= 3`、末尾 1 文字も、直接の SQL と一致しました。
  - C1 と C2 の結果は 204 通りで異なりました。
- C1、C2、二段集約のセグメント YAML は、計算列を仮の通常列にすると現行の compile を通りました。経路と起点の検査には掛かりません。
- 現行の読み込みでは、`expression` に式を書くと compile が通り、式全体が列名として引用されます（`"p"."RIGHT(MEMBER_ID, 1)"`）。仕様の「単純な列参照のみ」はコードで検査していません。
- 現行の読み込みでは、`expression` の無い field はエラーになります。新しい節 `computed_columns` は読み捨てられます。

## 未確認

- 提案の宣言から SQL を生成する実装はありません。サブクエリの別名の規則も決めていません。
- 期間結合のあるモデルは試していません。
- 集計の計算列は元テーブル全体を集約します。大きなデータでの性能は測っていません。
- DuckDB 以外の製品では実行していません。`JSON_VALUE` は実行していません。
- Ossie の main 以外の版と、Hightouch の動作は確かめていません。

## 承認後の作業

受け入れ条件 #9（`CONTEXT.md` の用語と `authoring.md` の書き直し）は未着手です。採用する場合は、`semantic-model.md` の「表現しないもの」と `modeling.md` の「view で作る」という記述も直します。

## 変更点と実行した検査

変更したのはこのチケットファイルだけです。2026-12-28 に task/60-computed-columns で次を実行し、すべて成功しました。pytest は 482 件成功です。ほかは ruff check、lint-imports、ty check、backlog doctor です。

## 申し送り

発注者の判断は Q1〜Q4 で待っています。仕様の「単純な列参照のみ」をコードが検査していない件は、チケットを起票していません。
<!-- SECTION:FINAL_SUMMARY:END -->

## Questions & answers

<!-- SECTION:QUESTIONS:BEGIN -->
### Q1

Asked 2026-12-28T07:20:37Z by @職人-60

> **計算列を仕様に入れますか（#8）。** 決定案は Final Summary にあります。
> - A: 入れる。`docs/spec/`、`test-cases.md`、golden まで（実装は別）
> - B: 入れない。C1、C2、二段集約はエスケープハッチで書き続ける
>
> 推奨は A です。セグメント仕様に物理テーブル名と SQL を書かずに済みます。

### Q2

Asked 2026-12-28T07:20:38Z by @職人-60

> **宣言の置き場所はどちらにしますか（#2）。** Ossie の field は集約と他 field の参照ができません。どちらを選んでも pickset の拡張になります。
> - A: `fields` に `row_expression` / `aggregate` を足す。参照と名前の検査をそのまま使える。集計の計算列は Ossie の field の形に合わない
> - B: 新しい節 `computed_columns` を置く。`fields` は Ossie の形のまま。付け先と集約元の指定が要る
>
> 推奨は A です。

### Q3

Asked 2026-12-28T07:20:38Z by @職人-60

> **行レベルの式をどこまで許しますか（#6）。**
> - A: 問い合わせ・集約・ウィンドウ関数を含まない SQL の式を許す。JSON の取り出しは dialect が決まるまで保証しない
> - B: 許す関数を列挙する（`RIGHT` など）
> - C: A に加えて、JSON の取り出しを `JSON_VALUE` で保証する（実行は未確認）
>
> 推奨は A です。

### Q4

Asked 2026-12-28T07:20:39Z by @職人-60

> **残りの論点を次の案で承認しますか。**
> - #1 用語は「計算列」。種類は「集計の計算列」「行レベルの計算列」
> - #3 元データセットを 1 つ宣言し、付け先へ一側ホップだけで辿る。最後の関係の `on` は `eq` に限る
> - #4 計算列の参照を許し、閉路は検査で落とす
> - #5 メトリックとは別の仕組みにする（別案: 計算列がメトリック名を参照する）
> - #7 `default_value` があればその値、無ければ NULL
>
> 推奨は、すべてこの案での承認です。
<!-- SECTION:QUESTIONS:END -->
