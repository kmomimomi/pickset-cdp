---
id: TASK-7
title: T1 到達グラフと JOIN 導出規則を決める
status: Done
assignee:
  - '@t.kodama@datumstudio.jp'
created_date: '2026-12-26T18:16:14Z'
updated_date: '2026-12-26T18:42:23Z'
field_updated_at:
  labels: '2026-12-26T18:38:49.754Z'
  content: '2026-12-26T18:42:00.311Z'
  assignee: '2026-12-26T18:42:23.272Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies:
  - TASK-3
  - TASK-4
references:
  - 仕様書
  - アーキテクチャ文書と用語集
  - exists-boundaries
  - reach-graph
documentation:
  - docs/wayfinder/research/R1-reached-field-syntax.md
  - docs/wayfinder/research/R2-as-of-resolution.md
decisions:
  - decision-6
  - decision-7
  - decision-8
  - decision-9
  - decision-10
  - decision-11
  - decision-12
  - decision-13
  - decision-14
  - decision-15
ordinal: 7000
workflow_history:
  - at: '2026-12-26T18:16:15Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`relationships` を辿って JOIN を積む規則を 1 本に決める。

`relationships` は 3 つの場面で使われる。どの場面も `from → to` の向きに関係を辿って JOIN を足していく。

| 場面 | 何のために辿るか | 例 |
| --- | --- | --- |
| キー解決 | `aggregate_subsegment` の `dataset` の行を `population_key` の粒度に寄せる | `fact_rental_progress` の行を `dim_members.MEMBER_ID` に寄せる |
| 属性到達 | 述語が名指しした dataset の列を `WHERE` に供給する | `fact_orders` を絞るために `dim_products.CATEGORY` を使う |
| メトリック式の列供給 | メトリック式が名指しした dataset の列を集約式に供給する | `SUM(dim_products.PRICE * fact_order_lines.QTY)` |

#### 辿る向きと経路の形

`dim_members -> fact_orders -> dim_products` と書くと 1 本の経路に見える。しかし宣言できる関係は次の 2 本で、どちらも `fact_orders` から出る。

```mermaid
flowchart LR
    FO["fact_orders<br/>集約対象"]
    DM["dim_members<br/>population"]
    DP["dim_products<br/>SCD 管理"]
    FO -->|"N:1 キー解決"| DM
    FO -->|"N:1 属性到達"| DP
```

`dim_members -> fact_orders` という関係は宣言できない。多側から一側への向きという規約に反するためである。辿り始めるのは常に集約対象の dataset なので、キー解決も属性到達も `from → to` の向きになり、各ホップが N:1 に収まる。

ただし N:1 は 2 つの未検査の約束に乗っている。下記「前提」の表を参照。

#### 1:N 方向が必要になる場面

逆向き（`to → from`、1:N）に辿りたくなる場面は 2 つある。どちらも辿った時点で行が増える。

| 場面 | 例 | 扱うチケット |
| --- | --- | --- |
| population を起点に属性到達する | `dim_members` の属性サブセグメントで `fact_orders` の列を使いたい | T2 述語から到達列を参照する構文を決める（TASK-18） |
| 集約対象から子の dataset の列を取る | `fact_orders` を集約しながら `fact_order_lines` の列で絞りたい | このチケット |

`dim_members` から出る矢印は outrigger（`dim_members -> dim_prefecture` のような N:1）だけである。`fact_orders` の列を使いたい要求は、集約サブセグメントで満たすのが現行の構造である。

#### 決めること

- 辿れる向きを `from → to` だけに限るか。`to → from`（1:N）を辿ることは禁じるか
- 経路を自動で導出するか、セグメント仕様側に明示させるか
- 経路が複数あるときどうするか。候補はエラーにする / 関係名で明示させる / 最短経路を選ぶ
- JOIN の種別を `INNER` と `LEFT` のどちらにするか。`dim_products` に商品行が無い注文を考えると、`INNER` なら落ち、`LEFT` なら NULL 比較になって `CATEGORY <> 'DVD'` でも落ちる。この違いが述語の意味を変える
- 到達の起点を `aggregate_subsegment` の `dataset` だけにするか、population も起点にするか
- **`from` が本当に多側であることを検査するか。** 現在は検査が無く、逆向きに宣言しても通る。検査するなら、何を根拠に多側と判定するか（`population_key` の有無、`unique_keys` の宣言、利用者に明示させる）
- `on` の期間条件（SCD）をそのまま AND で並べれば時点解決が成立するか。別の宣言が必要か

### 前提

「主張」ごとに、出典と保証の強度を分けて書く。検査で保証されたものと、文書に書かれただけの約束を混ぜない。

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 関係は多側から一側への向きを持つ | `CONTEXT.md` の用語「関係」。`semantic-model.md` の Relationships 節には向きの記述が無い | **未検査。** 検査 1〜7 に cardinality の検査は無い。Ossie も "Relationships are always many-to-one" と書くが、cardinality の明示化は ROADMAP の将来項目（R1（TASK-3）） |
| 結合して行が増えない | `semantic-model.md` Relationships の Important Notes | **検証しないと明記されている。** 増えても誰も気付かない |
| 有向グラフに閉路が無い | `semantic-model.md` の検査 7 | 検査で保証される |
| 各データセットは population への経路をちょうど 1 本だけ持つ | `semantic-model.md` Relationships の Important Notes | **未検査。** `test-cases.md` の「空けたままにするセル」に記載あり |
| `aggregate_subsegment.dataset` から population への関係が存在する | どの文書にも書かれていない | **未検査。** 検査 6 は `dataset` 名が宣言済みかだけを見る |
| `on` が結合相手を 1 行に定める | ─ | **静的検査は不可能。** データに依存する。T21 重複期間の fan-out の扱いを決める（TASK-20） が扱う |

population 自身は SCD 構造を持たない。配信の母集団は基準時刻の最新 1 行でよく、`population_key` に対して 1 行だけを持つ。SCD が効くのは到達先（`dim_products` など）である。将来 Analytics サブドメインで「配信当時の母集団」を扱う場合は population 自身も SCD になりうるが、それはこのマップの Out of scope である。

---
元ファイル: `docs/wayfinder/tickets/T1-reachability-graph.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 関係を from → to だけに辿るか、1:N 方向にも辿るかを決める
- [x] #2 経路を自動導出するか、セグメント仕様に明示させるかを決める
- [x] #3 経路が複数あるときの扱いを決める
- [x] #4 一側へのホップの JOIN 種別を INNER と LEFT のどちらにするか決める
- [x] #5 到達の起点を aggregate_subsegment の dataset だけにするか、population も含めるか決める
- [x] #6 from が多側であることを検査するか、何を根拠に多側と判定するかを決める
- [x] #7 on の期間条件を AND で並べれば時点解決が成立するか、別の宣言が必要かを決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

1:N 到達を許し、`EXISTS` の相関サブクエリで描く。一側へのホップは `LEFT JOIN` にする。

- 起点は集約対象と population の両方。経路の形は「1:N を 0 回以上 → N:1 を 0 回以上」。
- `relationships[]` に `cardinality` を必須で宣言させる。`many_to_many` は値を供給できないので入れない。
- 経路は自動導出する。一意性（木構造）は検査に昇格させる。ホップ数の上限は置かない。
- 多側へ `JOIN` で辿る案は、メトリックが二重計上されるので採らない。
- `INNER` はカタログに無い商品を問えなくなるので採らない。
- `validity_params` は時点を問い側から渡す仕組みが要るので採らない。
- Addendum で、同じ `and` の中の同じ展開先の条件は同じ行で判定するように直した。

### Resolution

例に使うモデルは下記。物理名は通販業で統一する。完全な形は T22 経路の形 5 パターンをテストケースに追加する（TASK-21） が持つ。

```mermaid
flowchart LR
    DM["dim_members<br/>population"]
    FO["fact_orders"]
    FOL["fact_order_lines"]
    DP["dim_products"]
    FS["fact_shipments"]
    FOL -->|"N:1"| FO
    FO -->|"N:1"| DM
    FOL -->|"N:1"| DP
    FS -->|"N:1"| FO
```

---

#### 1. 1:N 到達を許す。描画は半結合にする

`relationships` を多側へ辿ることを許す。ただし `JOIN` では描かず、`EXISTS` の相関サブクエリで描く。

先行事例（MetricFlow / Cube / Hightouch）が 1:N を禁じるのは fan-out 対策である。pickset の最終出力は `population_key` の重複なし集合なので、理由がそのまま移らない。影響は場面ごとに違う。

| 場面 | 多側へ辿ると | 最終出力 |
| --- | --- | --- |
| 属性到達（述語への列供給） | 行が増え、述語が `EXISTS` の意味になる | 壊れない。最後に `population_key` で畳まれる |
| キー解決 | 同じ `population_key` が複数行出る | 集約しないなら壊れない |
| メトリック式の列供給 | `SUM` / `COUNT` / `AVG` が二重計上 | **壊れる。`DISTINCT` では直らない** |

3 行目だけが壊れる。メトリックは重複が畳まれる前に計算されるためである。

```sql
-- 多側へ JOIN で辿った場合。誤る
SELECT o.MEMBER_ID, SUM(o.AMOUNT) AS m0        -- 明細の本数だけ AMOUNT が重複する
FROM warehouse.fact_orders AS o
LEFT JOIN warehouse.fact_order_lines AS l
  ON o.ORDER_ID = l.ORDER_ID
WHERE l.CATEGORY = 'DVD'
GROUP BY o.MEMBER_ID
HAVING SUM(o.AMOUNT) >= 30000                  -- 判定そのものが誤った値を見ている
```

```sql
-- 多側へ EXISTS で辿った場合（D-1）。行が 1 本も増えない
SELECT o.MEMBER_ID, SUM(o.AMOUNT) AS m0
FROM warehouse.fact_orders AS o
WHERE EXISTS (
  SELECT 1
  FROM warehouse.fact_order_lines AS l
  WHERE l.ORDER_ID = o.ORDER_ID
    AND l.CATEGORY = 'DVD'
)
GROUP BY o.MEMBER_ID
HAVING SUM(o.AMOUNT) >= 30000
```

半結合にすれば、壊れる 1 点だけを構造的に消せる。

---

#### 2. 到達の起点は集約対象と population の両方

集約サブセグメントの `dataset` からも、population からも到達できる。一側へも多側へも辿れる。

population から多側へ辿る到達は、集約サブセグメントと同じ集合を返す。

```yaml
# 属性サブセグメントから多側へ到達
{kind: attribute_subsegment,
 where: {kind: predicate, field: "fact_orders.AMOUNT", op: gt, value: 10000}}
```

```yaml
# 集約サブセグメント（現行で既に書ける）
{kind: aggregate_subsegment, dataset: fact_orders,
 where: {kind: predicate, field: AMOUNT, op: gt, value: 10000},
 having: {kind: metric, name: order_count, op: gte, value: 1}}
```

書き方が 2 通りになるが、それでも許す理由が 2 つある。起点で規則を分けないほうが仕様が短い。そして下の綴りは `order_count` の宣言を要求する。semantic model は本ツールの外で作られるので、メトリックの宣言を前提にすると利用者が詰まる。

どちらかに正規化するかは T14（TASK-12） が判断する。

---

#### 3. 経路の形は `(1:N を 0 回以上) → (N:1 を 0 回以上)`

一度 N:1 で一側へ辿ったら、もう 1:N で多側へは辿れない。

| 形 | 例 | 判定 |
| --- | --- | --- |
| 一側へのホップのみ `(N:1)*` | `fact_order_lines → fact_orders → dim_members` | 通る |
| 多側へ辿ってから一側へ辿る `(1:N)(N:1)` | `fact_orders → fact_order_lines → dim_products` | 通る |
| 多側へ 2 回 `(1:N)(1:N)` | `fact_orders → fact_order_lines → line_events` | 通る |
| 一側へ辿ってから多側へ辿る `(N:1)(1:N)` | `fact_orders → dim_members → fact_payments` | **落ちる** |

多側へ辿ると起点の子孫に狭まり、起点についての条件のままである。一側へ辿ると先祖に移り、そこから多側へ辿ると起点の兄弟に届く。起点の話でなくなるのはこの瞬間である。

「多側へ 2 回」を通すのは、決定 2 と対になっている。禁じると、注文件数を数えるために `COUNT(DISTINCT fact_orders.ORDER_ID)` のメトリック宣言が必要になる。

4 形すべての完全な SQL は T22（TASK-21） が持つ。

---

#### 4. `EXISTS` の境界は「到達先だけを参照する最大の部分木」

述語木を根から葉へ辿り、次の順で判定する。

1. 部分木が到達先 1 つだけを参照するなら、そこを境界にして `EXISTS` で包む
2. 基底側（集約対象と、そこから一側へ辿って届く先）の列を含むなら、境界にしない。子に降りて 1 に戻る
3. 到達先を 2 つ以上参照するなら、子に降りて 1 に戻る
4. 到達先をまったく参照しないなら、`WHERE` にそのまま置く

左右で粒度を跨ぐ述語（`lines.AMOUNT > orders.LIMIT`）は分割できないので `EXISTS` の中に入れ、基底側の列を相関参照にする。

集約対象 `fact_orders`、多側の到達先 `fact_order_lines` のときの描画。

```sql
-- and([lines.CATEGORY='DVD', lines.AMOUNT>10000])  … 到達先のみ。1 つの EXISTS で包む
WHERE EXISTS (SELECT 1 FROM warehouse.fact_order_lines AS l
              WHERE l.ORDER_ID = o.ORDER_ID
                AND l.CATEGORY = 'DVD' AND l.AMOUNT > 10000)
```

```sql
-- and([lines.CATEGORY='DVD', orders.CHANNEL='web'])  … 混在。根では包まない
WHERE EXISTS (SELECT 1 FROM warehouse.fact_order_lines AS l
              WHERE l.ORDER_ID = o.ORDER_ID AND l.CATEGORY = 'DVD')
  AND o.CHANNEL = 'web'
```

```sql
-- or([lines.CATEGORY='DVD', orders.CHANNEL='web'])  … 混在。根では包まない
WHERE EXISTS (SELECT 1 FROM warehouse.fact_order_lines AS l
              WHERE l.ORDER_ID = o.ORDER_ID AND l.CATEGORY = 'DVD')
   OR o.CHANNEL = 'web'
```

```sql
-- not(lines.CATEGORY='DVD')  … 到達先のみ。NOT ごと包む
WHERE EXISTS (SELECT 1 FROM warehouse.fact_order_lines AS l
              WHERE l.ORDER_ID = o.ORDER_ID AND NOT (l.CATEGORY = 'DVD'))
```

手順 2 が効くのは `or` のときである。基底側の列を `EXISTS` の中に入れると、明細が 0 本の注文で結果が変わる。`EXISTS` は 0 行なら偽になるので、`CHANNEL = 'web'` が真でも注文が落ちる。

**この規則は、多側へのホップを `LEFT JOIN` で描いた場合と同じ集合を返す。** 明細が 0 本の注文には NULL の行が 1 本付くことを含めて突き合わせた。

| 述語 | `LEFT JOIN` ＋ `WHERE` | D-1 |
| --- | --- | --- |
| `A(基底) and B(到達先)` | `A ∧ ∃l.B`（NULL 行は unknown で落ちる） | `A ∧ EXISTS(B)` |
| `A(基底) or B(到達先)` | `A ∨ ∃l.B`（NULL 行で `A ∨ unknown` が真） | `A ∨ EXISTS(B)` |
| `not B(到達先)` | `∃l.¬B`（NULL 行は unknown で落ちる） | `EXISTS(¬B)` |
| `B1(到達先) and B2(到達先)` | `∃l.(B1 ∧ B2)` | `EXISTS(B1 ∧ B2)` |

利用者は多側へ辿っていることを意識せずに述語を書ける。結果は素直に結合した場合と同じで、メトリックの二重計上だけが起きない。

---

#### 5. 境界を置く前に述語木を NNF に正規化する

De Morgan で `not` を原子の位置まで押し下げる。`op` は反転させない。`op` の一覧に `not_like` が無いためである（`test-cases.md` の G12 が `not(predicate(TITLE ilike "%DVD%"))` を扱う）。

```yaml
# before
not(and([fact_order_lines.CATEGORY = 'DVD', fact_orders.CHANNEL = 'web']))

# after
or([not(fact_order_lines.CATEGORY = 'DVD'), not(fact_orders.CHANNEL = 'web')])
```

正規化しないと、`not` が境界を跨いだときに決定 4 の一致が崩れる。以下は「web で DVD を買う、という組み合わせに当てはまらない注文を 3 件以上した会員」で確かめたもの。この例だけ `CATEGORY` を明細に持たせている。

```yaml
kind: aggregate_subsegment
dataset: fact_orders
where:
  kind: not
  node:
    kind: and
    nodes:
      - {kind: predicate, field: "fact_order_lines.CATEGORY", op: eq, value: DVD}
      - {kind: predicate, field: CHANNEL, op: eq, value: web}
having: {kind: metric, name: order_count, op: gte, value: 3}
```

```sql
-- 描画 1　多側へのホップを LEFT JOIN で描いた場合（比較の基準）
SELECT p.MEMBER_ID
FROM warehouse.dim_members AS p
LEFT JOIN (
  SELECT
    o.MEMBER_ID AS k0,
    COUNT(DISTINCT o.ORDER_ID) AS m0     -- DISTINCT が要ること自体が D-1 の消している fan-out
  FROM warehouse.fact_orders AS o
  LEFT JOIN warehouse.fact_order_lines AS l
    ON l.ORDER_ID = o.ORDER_ID
  WHERE NOT (l.CATEGORY = 'DVD' AND o.CHANNEL = 'web')
  GROUP BY o.MEMBER_ID
) AS a0
  ON p.MEMBER_ID = a0.k0
WHERE COALESCE(a0.m0, 0) >= 3
```

```sql
-- 描画 2　NNF なしで境界規則を適用（採らない）
SELECT p.MEMBER_ID
FROM warehouse.dim_members AS p
LEFT JOIN (
  SELECT
    o.MEMBER_ID AS k0,
    COUNT(o.ORDER_ID) AS m0
  FROM warehouse.fact_orders AS o
  WHERE NOT (
    EXISTS (
      SELECT 1
      FROM warehouse.fact_order_lines AS l
      WHERE l.ORDER_ID = o.ORDER_ID
        AND l.CATEGORY = 'DVD'
    )
    AND o.CHANNEL = 'web'
  )
  GROUP BY o.MEMBER_ID
) AS a0
  ON p.MEMBER_ID = a0.k0
WHERE COALESCE(a0.m0, 0) >= 3
```

```sql
-- 描画 3　NNF ありで境界規則を適用（採用）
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
        AND NOT (l.CATEGORY = 'DVD')
    )
    OR NOT (o.CHANNEL = 'web')
  GROUP BY o.MEMBER_ID
) AS a0
  ON p.MEMBER_ID = a0.k0
WHERE COALESCE(a0.m0, 0) >= 3
```

データで突き合わせた結果。

```
fact_orders                     fact_order_lines
ORDER_ID  CHANNEL               ORDER_ID  CATEGORY
O1        web                   O1        DVD
O2        web                   O1        BOOK
O3        shop                  O2        DVD
O4        web                   O3        DVD
                                （O4 は明細なし）
```

| 注文 | 描画 1（基準） | 描画 2（NNF なし） | 描画 3（NNF あり） |
| --- | --- | --- | --- |
| O1　web・DVD と BOOK | 残る（BOOK の行が `NOT(偽 ∧ 真)` で真） | **落ちる**（`NOT(真 ∧ 真)`） | 残る |
| O2　web・DVD のみ | 落ちる | 落ちる | 落ちる |
| O3　shop・DVD | 残る | 残る | 残る |
| O4　web・明細なし | 落ちる（NULL 行が unknown） | **残る**（`NOT(偽 ∧ 真)`） | 落ちる |

描画 2 は 4 件中 2 件でずれる。描画 3 は 4 件すべて一致する。

---

#### 6. 一側へのホップは `LEFT JOIN`

行を落とす判断を述語だけに持たせ、JOIN は列を供給する役に徹させる。

比較・`like`・`not` で包んだ述語では `INNER` と結果が一致する。3VL で unknown になり `WHERE` が落とすためである。

```sql
LEFT JOIN warehouse.dim_products AS pr ON l.PRODUCT_ID = pr.PRODUCT_ID
WHERE pr.CATEGORY = 'DVD'      -- 商品行が無ければ NULL = 'DVD' → unknown → 落ちる。INNER と同じ
```

一致しない場面が 2 つある。どちらも「カタログから消えた商品を買った明細」で起きる。

| 問い | `LEFT` | `INNER` |
| --- | --- | --- |
| カタログに無い商品を 3 点以上買った会員（`pr.CATEGORY is_null` ＋ `SUM(QTY)`） | 該当する明細が残り、数えられる | 明細が先に落ちており、常に空集合を返す |
| 商品を参照する述語がある状態での `COUNT(*)` | 到達先が無い行も数える | 数え落とす |

`INNER` にすると 1 行目の問いが仕様上まったく書けなくなる。MetricFlow は範囲条件つき `LEFT OUTER JOIN`、Cube と Looker も既定が `LEFT` である。

副作用が 1 つある。キー解決の一側へのホップが外れると `GROUP BY` に NULL のグループができる。population と結合しないので結果は正しく、無駄なグループが 1 つ出るだけである。消すかどうかは T14（TASK-12） が判断する。

---

#### 7. メトリック式は多側の列を参照できない

`EXISTS` は真偽値だけを返し、値を供給しない。集約対象が `fact_orders` のとき `SUM(fact_order_lines.AMOUNT)` は書けない。

**集約対象を、メトリックが参照する最も細かい粒度に置く。** そうすれば必要な到達はすべて一側へのホップになる。多側へのホップが要るのは述語だけである。

| 問い | 集約対象 | メトリック | 到達 | 書けるか |
| --- | --- | --- | --- | --- |
| DVD カテゴリの購入金額が 5 万円超 | 明細 | `SUM(明細.AMOUNT)` | 一側へ（商品） | ○ |
| 商品単価 × 数量の合計が 5 万円超 | 明細 | `SUM(商品.PRICE * 明細.QTY)` | 一側へ（商品） | ○ |
| 明細の数量合計が 3 以上 | 明細 | `SUM(明細.QTY)` | 一側へ（注文 → 会員） | ○ |
| DVD を含む注文の合計金額が 10 万円超 | 注文 | `SUM(注文.AMOUNT)` | 多側へは述語だけ | ○ |
| Web 注文での DVD 購入金額が 5 万円超 | 明細 | `SUM(明細.AMOUNT)` | 一側へ 2 本（注文・商品） | ○ |

4 行目が要点である。**述語が多側へ辿っても、メトリックが集約対象自身の列なら書ける。** 制約はメトリックにしかかからない。

書けないのは 2 種類だけで、どちらも D-1 が原因ではない。

**二段集約。** 「3 品以上入っている注文を 5 件以上した会員」。注文ごとに `SUM(明細.QTY) >= 3` を判定し、その注文を数える。`GROUP BY` が 1 段しかないので、多側へのホップを `JOIN` で描いても解けない。逃がし先は述語のエスケープハッチである。

```yaml
dataset: fact_orders
where:
  kind: sql
  expression: "(SELECT SUM(l.QTY) FROM warehouse.fact_order_lines l
                WHERE l.ORDER_ID = fact_orders.ORDER_ID) >= 3"
having: {kind: metric, name: order_count, op: gte, value: 5}
```

**メトリックと述語が別々の子を要る形。** 「配送済みの注文について、明細の数量合計が 3 以上の会員」。集約対象を明細に下ろすと配送への到達が一側へ辿ってから多側へ辿る形になり、決定 3 で落ちる。集約対象を注文に置くとメトリックが多側へのホップを含み、この決定で落ちる。決定 3 が既に禁じている形と同じなので、新しい損失ではない。

多側へのホップを `JOIN` にしても新しく解ける問いは増えない。fan-out が壊すのは親の列の集約だけである。

| 集約する列 | `JOIN` で fan-out したとき |
| --- | --- |
| 親の列（`SUM(注文.AMOUNT)`） | 明細の本数だけ重複する。**誤る** |
| 子の列（`SUM(明細.QTY)`） | 各明細が 1 回ずつ現れる。正しい |

2 行目は集約対象を子に下ろせば同じ結果が得られる。増えるのは 1 行目の誤った書き方だけである。

---

#### 8. `cardinality` を関係に宣言させる

`relationships[]` に `cardinality` を必須で足す。値域は `many_to_one` / `one_to_many` / `one_to_one` の 3 つ。

```yaml
relationships:
  - name: lines_to_order
    from: fact_order_lines
    to: fact_orders
    cardinality: many_to_one
    on: [{from: ORDER_ID, op: eq, to: ORDER_ID}]
```

**`from` が多側であるという規約は、どの文書にも書かれていなかった。** `CONTEXT.md` に「多側から一側への向きを持つ」とあるだけで、`from` / `to` のどちらが多側かは書かれていない。`semantic-model.md` の Relationships は `from` / `to` を「データセット名」とだけ定義しており、cardinality の記述は無い。検査も無い。

1:N 到達を許したことで、`from` / `to` の順序が 2 つの意味を背負うことになった。「どちら向きに宣言されたか」と「どちら側が多いか」である。D-1 の前は辿る向きが 1 方向だけだったので、両者が常に一致し、区別が要らなかった。

`on` の中身も向きで変わらない。`{from: ORDER_ID, op: eq, to: ORDER_ID}` は左右を入れ替えても同じ結合条件である。つまり宣言の順序は、検証できる情報を運んでいない。

順序では表せない形が 2 つある。

| cardinality | 何が起きるか |
| --- | --- |
| 1:1 | どちらを `from` にするか決まらない |
| N:N | 多側が 2 つある。`from` に一側を書く方法が無い |

先行事例はいずれも明示宣言する。順序だけに頼るのは Ossie だけで、その Ossie も ROADMAP に「Make Relationship Cardinality Explicit」（discussion #50）を挙げている。

| 製品 | cardinality の宣言方法 |
| --- | --- |
| Cube | `relationship: one_to_one / one_to_many / many_to_one` |
| Looker | `relationship:`（既定 `many_to_one`）。`many_to_many` もある |
| Malloy | `join_one:` / `join_many:` / `join_cross:` |
| MetricFlow | entity の type（`primary` / `unique` / `foreign`）の組み合わせ表 |
| Hightouch | `1:many` / `1:1` / `many:1` / `many:many` |
| Apache Ossie | `from` が多側、`to` が一側と spec に明記。宣言の順序で表す |

`many_to_many` は入れない。両方向とも多側へのホップになり、値を供給できないためである。ブリッジ表を 1 つのデータセットとして宣言し、`many_to_one` 2 本に分解させる。`semantic-model.md` の「表現しないもの」と同じ方針である（複合キーはサロゲートキーを事前生成、計算列は view で作る）。

向き（一側へ・多側へ）の定義はこの宣言に置く。向きは `from` / `to` の順序とは無関係になる。`CONTEXT.md` の用語も書き直した。

検査は足さない。semantic model には `to` 側の一意性を宣言する場所が `population_key` しか無い。部分検査は、効かない範囲が読み取れない状態を作る。

---

#### 9. 時点解決は `on` をそのまま AND で並べる

役割マーカーは足さない。宣言と生成 SQL は次の対応になる。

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
LEFT JOIN warehouse.dim_products_history AS pr
  ON l.PRODUCT_ID = pr.PRODUCT_ID
 AND l.SALES_DATE >= pr.VALID_FROM
 AND l.SALES_DATE <  pr.VALID_TO
```

採らなかった案は MetricFlow の `validity_params` である。列に役割マーカーだけを付け、結合条件は engine が組み立てる。

```yaml
columns:
  - name: start_date
    dimension:
      type: time
      validity_params: {is_start: true}
  - name: end_date
    dimension:
      type: time
      validity_params: {is_end: true}
```

```sql
-- MetricFlow が生成する形（ドキュメント掲載）
select metric_time, dimensions_1, sum(1) as num_events
from events a
left outer join scd_dimensions b
  on a.entity_key = b.entity_key
 and a.metric_time >= b.valid_from
 and (a.metric_time < b.valid_to or b.valid_to is null)
group by 1, 2
```

これが成立するのは MetricFlow に `metric_time`（クエリの集計時間ディメンション）があるからである。pickset に対応するものが無い。導入には 3 つの変更が要る。

| 必要な変更 | 内容 |
| --- | --- |
| 1 | `dimension.is_time` を読むことにする。現在は「無視するフィールド」に入っている |
| 2 | `validity_params` 相当を `fields[]` に足す |
| 3 | 時点を問い側から渡す仕組みを作る。注文の `ORDER_DATE` / `SHIP_DATE` / `RETURN_DATE` のどれを使うかを決めさせる |

3 が重い。採用した案では `on` の `{from: SALES_DATE, ...}` がそれを担っている。

帰結が 3 つある。

- 時点の選択は関係の宣言が固定する。同じ履歴表を別の時点で見るには、データセットをもう 1 つ宣言して関係をもう 1 本張る
- `cardinality: many_to_one` の宣言が「有効期間は重ならない」という約束そのものになる。重なれば 2 行以上に当たり、宣言と食い違う
- `VALID_TO` が NULL のときはツール側で何もしない。`l.SALES_DATE < NULL` は unknown になり、最新バージョンが結合から外れる。engine は `on` のどれが SCD の上限条件かを判別できないので、`OR IS NULL` を足すことはできない。データモデル側の設計の問題として扱う

`ASOF JOIN` は正規形にしない。BigQuery / PostgreSQL / Trino に無く、不等号を 1 本しか受けず、tie が非決定的になる（R2）。

---

#### 10. 経路は自動導出する。一意性は不変条件が保証する

経路が 2 本以上あるモデルは、`semantic-model.md` の既存の不変条件「各データセットは population への経路をちょうど 1 本だけ持つ」に違反している。

```mermaid
flowchart LR
    DM["dim_members"]
    FO["fact_orders"]
    FOL["fact_order_lines"]
    FR["fact_returns"]
    DPO["dim_products_ordered"]
    DPR["dim_products_returned"]
    FOL -->|"N:1"| FO
    FR -->|"N:1"| FO
    FO -->|"N:1"| DM
    FOL -->|"N:1"| DPO
    FR -->|"N:1"| DPR
```

「買った商品」と「返した商品」は population への関わり方が違うので、最初から別のデータセットである。物理テーブルは 1 つのままでよい。

```yaml
datasets:
  - {id: dim_products_ordered,  source: warehouse.dim_products}
  - {id: dim_products_returned, source: warehouse.dim_products}
```

不変条件が成り立つなら、関係のグラフは木になる。各ノードから population への経路がちょうど 1 本なら、任意の 2 ノードの間の経路も 1 本に定まる。**曖昧性は構造的に起きない。**

検査 7 は「有向グラフに閉路がない」しか見ていない。閉路の非存在は DAG の条件で、木の条件より弱い。木であることは未検査なので、検査に昇格させる。置き場所は semantic model 単体である。セグメント仕様と突き合わせなくても判定できる。

参照ごとに出るエラーは 1 つだけ残る。

| 条件 | 例 |
| --- | --- |
| 形の規則を満たす経路が無い | `fact_order_lines` から `fact_shipments`（一側へ辿ってから多側へ辿る形しかない） |

**ホップ数の上限は置かない。** MetricFlow の 2 ホップ上限は、経路を明示する手段が無いことへの対処である。形の規則と一意性の検査があれば足りる。

---

#### 副次的に解けたこと

マップの Not yet specified にあった「0 行キーの意味が『該当する行が無い』と『到達先が無い』の 2 つに分かれる」は、決定 6 で解けた。到達先が無い行は `LEFT JOIN` で残るので、述語がそれを落とすかどうかだけの話になる。落ちた場合は普通の 0 行キーとして C2 の既定値規則がそのまま効く。意味は分かれない。

#### 文書の改修

| 文書 | 改修内容 | 担当 |
| --- | --- | --- |
| `CONTEXT.md` | 用語「関係」を cardinality 基準に書き直す | **本チケットで完了** |
| `CONTEXT.md` | 用語「到達」「一側へ」「多側へ」を足す | **本チケットで完了** |
| `semantic-model.md` | `relationships[]` に `cardinality` を足す。Ossie 差分表にも 1 行 | T23（TASK-22） |
| `semantic-model.md` | 経路の一意性の検査を足す | T5（TASK-51） |
| `sql-generation.md` | 一側へのホップの `on` が 1 行に定まらない場合は宣言者の責任、と 1 行 | T16（TASK-14） |
| `sql-generation.md` | 時点の選択は関係の宣言が固定する、と 1 行 | T16（TASK-14） |

#### 他チケットへの申し送り

| チケット | 送る内容 |
| --- | --- |
| T2（TASK-18） | 参照構文は 2 部ドット記法を前提に検討してよい。多側への到達も構文の対象になる |
| T4（TASK-40） | メトリック式は多側の列を参照できない。決定 7 の表をそのまま使える |
| T5（TASK-51） | 経路の一意性（semantic model 単体）、到達不能（Stage 2）、`cardinality` と `population_key` の整合（semantic model 単体） |
| T12（TASK-10） | NNF 後に原子へ付いた `NOT` を `NOT (a = b)` と描くか `a <> b` と畳むか。`VALID_TO` の NULL は決着済み |
| T14（TASK-12） | キー解決の一側へのホップが外れたときの NULL グループを消すか。population から多側へ辿る到達と `COUNT(*) >= 1` を同じ形に正規化するか |
| T21（TASK-20） | 重複期間の責任は `cardinality` の宣言に紐づく |
| T22（TASK-21） | 経路の形 5 パターンの具体例と完全な SQL |

#### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 上に載せた SQL が実際に動く | 本セッションで手で組み立てた | **未検査。** 実 DB でも sqlglot でも実行していない |
| NNF を挟むと決定 4 の 4 パターンすべてで一致する | 本セッションでの導出。`A∧B` / `A∨B` / `¬B` / `B1∧B2` を評価した | **未検査。** 形式的な証明はしていない |
| O1〜O4 の突き合わせが正しい | 本セッションで 3VL を手で評価した | **未検査。** 実 DB で実行していない |
| 各データセットは population への経路をちょうど 1 本だけ持つ | `semantic-model.md` の Relationships Important Notes | **未検査。** 検査 1〜7 に該当するものが無い。T5（TASK-51） が昇格させる |
| 検査 7 は閉路の非存在のみを見る | `semantic-model.md` の Validation | **検査で保証される。** 木であることは見ていない |
| 各ノードから根への経路が 1 本なら任意の 2 ノード間の経路も 1 本 | 木の性質 | **未検査。** 一般に知られた性質だが本リポジトリでは検証していない |
| `op` に `not_like` が無い | `segment-spec.md` の Predicate operators | **検査で保証される。** 検査 10 が `op` と `datatype` の整合を見る |
| `dimension.is_time` は読まない | `semantic-model.md` の「無視するフィールド」 | **検証しないと明記されている。** |
| `on` は列対列の比較しか書けない | `semantic-model.md` の Relationships Important Notes | **検査で保証される。** 検査 6 が `on` の左右の列名の実在を見る |
| 結合して行が増えないことは検証しない | `semantic-model.md` の Relationships Important Notes | **検証しないと明記されている。** |
| `on` が結合相手を 1 行に定める | ─ | **静的検査は不可能。** データに依存する。T21（TASK-20） が扱う |
| 先行事例 5 製品が cardinality を明示宣言する | `research/R1-reached-field-syntax.md` の比較表（各社公式ドキュメントの一次情報） | **未検査。** 外部仕様であり本ツールは追随を保証しない |
| MetricFlow は時点を `metric_time` から取り、範囲条件つき `LEFT OUTER JOIN` を生成する | `research/R2-as-of-resolution.md` の MetricFlow 節（dbt Developer Hub の一次情報） | **未検査。** 同上 |
| `ASOF JOIN` は BigQuery / PostgreSQL / Trino に無い | `research/R2-as-of-resolution.md` の dialect 対応表 | **未検査。** BigQuery は二次推論と明記されている |

#### Addendum: 決定4の規則を、同じ行の意味に合わせて直した（2026-11-09）

実装レビュー（T57 の「検証の詳細」（TASK-59））で、決定4の「この規則は、多側へのホップを `LEFT JOIN` で描いた場合と同じ集合を返す」が、規則の文面と合わないと分かった。

規則2（基底側の列を含むなら、子に降りる）と規則3（到達先を2つ以上参照するなら、子に降りる）は、同じ展開先の兄弟も別々の `EXISTS` に包む。そのため、同じレンタルで満たす `A1 and A2` に、別の展開先の条件 `B` を足した `and[A1, A2, B]` は、別々のレンタルで満たす会員も選ぶ。決定4の確認表（4件）に、同じ展開先の条件を2つ含む例が、この `and[A1, A2, B]` の形では無かった。

**決定: 同じ `and` の中の、同じ展開先の条件は、同じ行で判定する。** `LEFT JOIN` と同じ集合を返す、という基準を残し、規則の文面を直した。別々の行で満たしたいときは、集合式の `intersect` で2つの属性サブセグメントを結ぶ。

直した規則は `sql-generation.md`「EXISTS境界」にある。要点は次のとおりである。

| 項目 | 決定4の規則 | 直した規則 |
| --- | --- | --- |
| `and` の兄弟 | 到達先ごとに、別々に判定する | 到達先が1つに定まる兄弟がいれば、その到達先を必須にする。必須にした到達先と基底側の列だけを参照する兄弟は、同じ `EXISTS` に入れる |
| 入れ子の `and` | そのまま | 平らにしてから判定する |
| `or` | 変えない | 変えない |

これで直る式の形と、まだ直らない式の形は、T57 の「検証の詳細」（TASK-59）にある。直らない式は、1,306式のうち80件である。これらは仕様の「一致しない式の形」に列挙した。

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 直した規則で、80件を除く式が `LEFT JOIN` の基準と一致する | T57 の「検証の詳細」（TASK-59） | **未検査。** 検証スクリプトの実行結果で、テストには入っていない |
| G38〜G40 の期待 SQL は、基準と同じ会員を返す | `test-cases.md` の3節 | **未検査。** 手元の実行結果で、テストには入っていない |
<!-- SECTION:FINAL_SUMMARY:END -->
