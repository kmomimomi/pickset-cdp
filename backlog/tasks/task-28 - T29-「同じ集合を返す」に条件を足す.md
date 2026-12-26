---
id: TASK-28
title: T29 「同じ集合を返す」に条件を足す
status: Done
assignee:
  - '@t.kodama@datumstudio.jp'
created_date: '2026-12-26T18:16:29Z'
updated_date: '2026-12-26T18:42:34Z'
field_updated_at:
  labels: '2026-12-26T18:39:00.723Z'
  content: '2026-12-26T18:42:11.001Z'
  assignee: '2026-12-26T18:42:34.081Z'
labels:
  - wayfinder:task`（HITL。文言をユーザーに確かめる）
milestone: m-1
dependencies: []
references:
  - 仕様書
  - テストケースと-golden
  - 利用ガイド
decisions:
  - decision-127
  - decision-128
ordinal: 28000
workflow_history:
  - at: '2026-12-26T18:16:29Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`segment-spec.md` の Reachable Fields の Important Notes は、次のように条件なしで書いている。

> 集約サブセグメントの述語から population まで一側へ辿ることも到達である。`intersect` で属性サブセグメントを並べた形と同じ集合を返すが、両方の書き方を許す

T2 述語から到達列を参照する構文を決める（TASK-18） の決定 5 も同じである。実際は、`having` が 0 行キーを落とすときだけ同じ集合を返す。仕様と T2 をどう直すか。

条件の無い主張は、次の 5 か所にある。

| 場所 | 内容 |
| --- | --- |
| `segment-spec.md` Reachable Fields の Important Notes（280 行目） | 上の引用 |
| T2 の決定 5 の本文 | 「同じ集合を返す」の一般化 |
| T2 の「他チケットへの申し送り」（404 行目） | T14 宛て。「決定 5 の A と B は同じ集合を返す」 |
| T2 の前提の表（424 行目） | 「決定 5 の A と B が同じ集合を返す」 |
| T14 の 58 行目 | T1 決定 2 と T2 決定 5 を「同じ集合を返す 2 通りの入力」として扱っている |

T2 決定 5 の例そのものは正しい。例は `gte 3` を使っており、0 行キーを落とすので A と B は同じ集合になる。誤っているのは、それを一般化した部分だけである。

### 反例

2 つの書き方。

```yaml
# A. 集約の where から dim_members まで一側へ辿る
kind: aggregate_subsegment
dataset: fact_orders
where:
  kind: and
  nodes:
    - {kind: predicate, field: AMOUNT, op: gt, value: 10000}
    - {kind: predicate, field: "dim_members.MEMBERSHIP_TIER", op: eq, value: GOLD}
having: {kind: metric, name: order_count, op: eq, value: 0}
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
    having: {kind: metric, name: order_count, op: eq, value: 0}
```

`order_count` は `COUNT(fact_orders.ORDER_ID)`、`default_value: 0` である。DuckDB で実行した結果。

| 会員 | 会員ランク | 注文 | A | B |
| --- | --- | --- | --- | --- |
| M1 | GOLD | 20,000 円と 5,000 円 | 入らない | 入らない |
| M2 | GOLD | 3,000 円 | 入る | 入る |
| M3 | SILVER | 15,000 円 | **入る** | 入らない |
| M4 | SILVER | 注文なし | **入る** | 入らない |
| M5 | GOLD | 注文なし | 入る | 入る |

M3 と M4 は、A の `where` で注文がすべて除かれて 0 行キーになる。`default_value: 0` が当たって `eq 0` を満たす。`having` を `gte 1` にすると、A も B も M1 だけを返す。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| `having` が 0 行キーを通すと A と B は別の集合を返す | T24（TASK-23） の Resolution 2。DuckDB で実行した | **未検査。** 反例 1 つで確かめた |
| `having` が 0 行キーを落とすとき A と B は常に同じ集合を返す | どの文書にも書かれていない | **未検査。** 上のデータで一致を確かめただけで、証明していない |

### やること

1. 「0 行キーを落とすとき」の条件が常に成り立つかを、証明か反例探しで確かめる。条件の候補は「`having` が 0 行キーの値（`default_value`、無ければ NULL）で真にならない」である。あわせて次の 2 点を決める。
   - `where` が会員の属性を `or` や `not` の中で使うときは、そもそも B の形に分けられない。条件に「`where` の最上位が AND で、会員の属性の述語を切り出せる」を含めるか。
   - `having: {kind: sql}` で `default_value: true` を書いたときも同じ条件になるか。
2. `segment-spec.md` の該当行に条件を足す。仕様書は Reference なので、理由は書かない。
3. T2 を一時的に reopen し、Resolution の末尾に `### Addendum` を足して、closed に戻す（map-sql-generation.md の tracker のルール）。T14 も同じ手順で Addendum を足す。
4. `docs/guide/authoring.md` の「同じ集合を 2 通りに書ける場面」と食い違わないことを確かめる。

---
元ファイル: `docs/wayfinder/tickets/T29-same-set-condition.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 2 つの書き方が同じ集合を返す条件を、証明か反例探しで確かめる（候補: having が 0 行キーの値で真にならない）
- [x] #2 条件に「where の最上位が AND で、会員の属性の述語を切り出せる」を含めるか決める
- [x] #3 having: {kind: sql} で default_value: true を書いたときも同じ条件になるか決める
- [x] #4 segment-spec.md の該当行に条件を足す（理由は書かない）
- [x] #5 T2 と T14 に Addendum を足す
- [x] #6 authoring.md の「同じ集合を 2 通りに書ける場面」と食い違わないことを確かめる
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

2 つの書き方は、次の 2 つがそろうときに同じ集合を返す。

- 属性サブセグメントに移す部分が、`where` 全体か最上位の `and` の子である。参照するのは population の列と、そこから一側へ辿った先の列だけである。
- `having` が 0 行キーで真にならない。

あわせて、`having` の `value` に `{kind: field}` を書けないことを仕様に書いた。列を許すと、同じ集合を返すかがデータで決まり、YAML から判定できないためである。

`tests/test_same_set.py` を足し、DuckDB で突き合わせた。形式的な証明はしていない。

### Resolution

2 つの書き方は、`having` が 0 行キーで真にならないときだけ同じ集合を返す。この条件を `segment-spec.md` に書いた。あわせて、`having` の `value` に `{kind: field}` を書けないことを仕様に書いた。

#### 1. 同じ集合を返す条件

次の 2 つがそろうとき、A と B は同じ集合を返す。

- 属性サブセグメントに移す部分が、`where` 全体か、最上位の `and` の子である。移す部分は、population の列と、population から一側へ辿った先の列だけを参照する。`or` や `not` を含んでもよい
- `having` が 0 行キーで真にならない。0 行キーの値は、`kind: metric` ではメトリックの `default_value`（宣言が無ければ NULL）、`kind: sql` では `default_value`（宣言が無ければ除外）である

`having` が 0 行キーで真になるとき、A は B に「移した部分が真にならない会員すべて」を足した集合を返す。

#### 2. 導出

「GOLD 会員で、1 万円超の注文が○件」の A と B（上の「反例」の YAML）で説明する。A は会員ごとに次の順で計算する。

1. その会員の注文のうち、「1 万円超」かつ「会員が GOLD」の注文だけを残す
2. 残った注文を集約する
3. 残った注文が 1 件も無い会員（0 行キー）には、`default_value` を当てる。宣言が無ければ NULL のままにする
4. 集約の値が `having` を満たす会員を選ぶ

会員ごとの A と B の判定は次のとおりである。

| 会員 | A の手順 1 で残る注文 | A の判定 | B の判定 |
| --- | --- | --- | --- |
| GOLD 会員 | B の集約と同じ注文 | B の集約と同じ値で `having` を判定 | 同じ値で `having` を判定 |
| GOLD でない会員（会員ランクが NULL を含む） | 0 件 | 0 行キーの値で `having` を判定 | 入らない |

GOLD 会員では A と B の判定が一致する。GOLD でない会員は、A では全員が 0 行キーの値で判定される。`having` の右辺は定数なので、この判定は GOLD でない会員全員で同じ結果になる。したがって、0 行キーの値で `having` が真にならなければ A と B は一致する。真になれば、GOLD でない会員全員が A にだけ入る。

`having` の右辺が定数であることは、`value` に `{kind: field}` を書けないことで決まる（決定 3）。

#### 3. `having` の `value` に `{kind: field}` を書けない

仕様の Values は `having` の `value` に `{kind: field}` を書けると読めた。実装（`src/pickset/compile/resolver.py:293-294`）は検査 9 で落としていた。仕様を実装に合わせた。

右辺に列を書けると、0 行キーでの判定が会員ごとに変わる。たとえば `having: {kind: metric, name: order_amount, op: lt, value: {kind: field, name: "dim_members.CREDIT_LIMIT"}}` では、与信限度額 50,000 円の SILVER 会員は `0 < 50000` で A に入る。与信限度額が 0 円か NULL の SILVER 会員は入らない。この場合、同じ集合を返すかはデータで決まり、YAML から判定できない。

右辺に列を許すなら、書ける列は会員ごとに値が 1 つに決まる列（population の列と、そこから一側へ辿った先の列）に限る必要がある。そこまで広げると、セグメントを書く人が理解できなくなる。そのため列は書けないことにした。

#### 4. 確認したこと

- `kind: sql` で `default_value: true` を書いたときも、条件は同じである。0 行キーに `true` が当たり、GOLD でない会員全員が A にだけ入る
- `docs/guide/authoring.md` の「同じ集合を 2 通りに書ける場面」は、「`having` が「0 件」「0 円」の会員を通さないなら」と書いている。ガイドのメトリックはすべて `default_value: 0` を持つので、仕様の条件と食い違わない
- T22 経路の形ごとのケースを洗い出す（TASK-21） のパターン 4 も「同じ集合は集合式で書ける」と書いている。例の `having` は `gte 3` で 0 行キーを落とすので、影響はない

#### 5. 検証

`tests/test_same_set.py` に、A と B を DuckDB で突き合わせるテストを足した。モデルは `tests/fixtures/same_set/semantic_model.yaml` で、`authoring.md` の通販モデルに `dim_prefecture` と次のメトリック 3 つを足したものである。

| メトリック | `dataset` | 式 | `default_value` |
| --- | --- | --- | --- |
| `order_count_no_default` | `fact_orders` | `COUNT(fact_orders.ORDER_ID)` | 無し |
| `item_count_no_default` | `fact_order_lines` | `SUM(fact_order_lines.QTY)` | 無し |
| `order_count_default_5` | `fact_orders` | `COUNT(fact_orders.ORDER_ID)` | 5 |

テストが組み合わせる範囲は次のとおりである。

- `having`
  - `kind: metric`：メトリック 6 種（`default_value` が 0、5、無し）× op 6 種 × 値 5 種（0、1、3、5、15000）
  - `kind: sql`：式 3 種 × `default_value`（無し、true、false）
- 移す部分 3 種：`MEMBERSHIP_TIER eq GOLD`、`dim_prefecture.REGION` を含む `or`、`not`
- 注文側の述語（`AMOUNT gt 10000` または `QTY gte 2`）の有無
- 乱数データ 3 通り。会員ランクに NULL を含み、`dim_members` に無い会員の注文も含む

`having` が 0 行キーで真にならないケースでは、A と B の一致を確かめる。真になるケースでは、A から B を引いた差が「移した部分が真にならない会員すべて」と一致することを確かめる。セッション中には乱数データ 30 通り、34,020 ケースで同じ突き合わせをし、すべて一致した。

`tests/test_resolver.py` に、`having` の `value` に到達列（`dim_members.AGE_GROUP`）を書くと検査 9 で落ちるケース `N9hvr` を足した。

#### 文書の改修

| 文書 | 改修 |
| --- | --- |
| `docs/spec/segment-spec.md` Reachable Fields の Important Notes | 同じ集合を返す条件と、条件が崩れたときに A に入るキーを書いた |
| `docs/spec/segment-spec.md` Having の Important Notes | 「`value` に `{kind: field}` を書けない。検査 9 が見る」を足した |
| `docs/spec/segment-spec.md` Validation の検査 9 | 「`having` の `value` には `{kind: field}` を書けない」を足した |
| T2（TASK-18） | Addendum を足した |
| T14（TASK-12） | Addendum を足した |

#### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 集約サブセグメントは「population LEFT JOIN 事前集約」で描かれ、`where` は事前集約の内側に、`COALESCE` は `default_value` があるときだけ外側の `WHERE` に付く | `sql-generation.md` の「集約サブセグメント」の正規形 | **未検査。** `tests/test_golden.py` は golden ファイルの入力についてだけ、生成 SQL の形を比べている |
| `having` の `value` に `{kind: field}` を書けない | `segment-spec.md` の Having の Important Notes（本チケットで追記）。`resolver.py:293-294` | 検査で保証される。検査 9（`tests/test_resolver.py` の `N9hv`、`N9hvr`） |
| `having` は単一のノードで、`and` / `or` / `not` を持たない | `segment-spec.md` の Having の Important Notes | 検査で保証される。Stage 1 の検査 2 |
| 移す部分が会員ごとに真偽が 1 つに決まる | `cardinality: many_to_one` の宣言 | **未検査。** 宣言が正しいことに乗っている。乱数データにも `MEMBER_ID` の重複は無い |
| 条件がそろえば A と B は常に同じ集合を返す | 上の導出 | **未検査。** 導出と、乱数データでの突き合わせで確かめた。形式的な証明ではない |
<!-- SECTION:FINAL_SUMMARY:END -->
