# セグメント仕様

**Version:** 0.0.1

利用者が編集するセグメントの入力形式。参照する semantic model は [`semantic-model.md`](./semantic-model.md)。

## Table of Contents

1. [Segment](#segment)
2. [Set Expressions](#set-expressions)
3. [Enumerations](#enumerations)
4. [Predicate Expressions](#predicate-expressions)
5. [Reachable Fields](#reachable-fields)
6. [Having](#having)
7. [Values](#values)
8. [Escape Hatches](#escape-hatches)
9. [Validation](#validation)
10. [Complete Example](#complete-example)

---

## Segment

最上位。

### Schema

| Field | Type | Required | Description |
|---|---|---|---|
| `version` | string | Yes | 本スキーマの版。`"0.0.1"` |
| `dialect` | string (enum) | No | SQL の描画方言。値は未定（[Dialect](#dialect)） |
| `segment.name` | string | Yes | セグメント名。自由記述 |
| `segment.population` | string | Yes | `population_key` を持つデータセット名 |
| `segment.set_expression` | object | Yes | [Set Expressions](#set-expressions) |

### Example

```yaml
version: "0.0.1"

segment:
  name: 40代の優良会員
  population: dim_members
  set_expression:
    kind: attribute_subsegment
    where: {kind: predicate, field: AGE_GROUP, op: eq, value: "40代"}
```

---

## Set Expressions

population の部分集合を求める条件を示すノード。

### Schema

| `kind` | Field | Type | Required | Description |
|---|---|---|---|---|
| `intersect` | `nodes` | array | Yes | Set Expression のリスト。**2 個以上** |
| `union` | `nodes` | array | Yes | Set Expression のリスト。**2 個以上** |
| `except` | `nodes` | array | Yes | Set Expression のリスト。**2 個以上**、左結合 |
| `attribute_subsegment` | `where` | object | Yes | [Predicate Expression](#predicate-expressions) |
| `aggregate_subsegment` | `dataset` | string | Yes | 宣言済みデータセット名 |
| | `where` | object | No | [Predicate Expression](#predicate-expressions) |
| | `having` | object | Yes | [Having](#having) |

### Important Notes

- 演算子は `intersect` / `union` / `except` の3種。
- `attribute_subsegment` の述語は、`population` を起点として field を参照する
- `aggregate_subsegment` の述語は、`dataset` を起点として field を参照する
- 起点以外のデータセットの列も、関係を辿って参照できる（[Reachable Fields](#reachable-fields)）

### Examples

```yaml
# 交差
{kind: intersect, nodes: [<集合式>, <集合式>]}

# 差（左結合。A から B と C を除く）
{kind: except, nodes: [<A>, <B>, <C>]}

# 入れ子
{kind: except, nodes: [<X>, {kind: union, nodes: [<A>, <B>]}]}

# 属性サブセグメント
{kind: attribute_subsegment,
 where: {kind: predicate, field: MEMBERSHIP_TIER, op: eq, value: GOLD}}

# 集約サブセグメント
{kind: aggregate_subsegment,
 dataset: fact_rental_progress,
 where: {kind: predicate, field: RENTAL_DATE, op: gt,
         value: {kind: relative_date, offset: -90, unit: day}},
 having: {kind: metric, name: dvd_bluray_items, op: gte, value: 10}}
```

---

## Enumerations

### Predicate operators

`{kind: predicate}` の `op` に書ける演算子。

| カテゴリ | op | 許す `datatype` |
|---|---|---|
| 等値 | `eq` / `ne` | 全型（`Opaque` を含む） |
| 集合 | `in` / `not_in` | 全型（`Opaque` を含む） |
| NULL | `is_null` / `is_not_null` | 全型 |
| 空文字 | `is_empty` / `is_not_empty` | `String` のみ |
| 順序 | `lt` / `lte` / `gt` / `gte` | `Integer` / `Decimal` / `Float` / `Date` / `Time` / `DateTime` / `DateTimeTz` / `String` |
| 部分一致 | `like` / `ilike` | `String` のみ |

### Important Notes

- **`between` を持たない。** `and([gte, lte])` で書く

### Having operators

`having` の `op` に書ける演算子。

`eq` / `ne` / `lt` / `lte` / `gt` / `gte`

### Units

`{kind: relative_date}` の `unit` に書ける単位。

`day`

### Dialect

`dialect` に書ける値。

0.0.1 は単一 dialect のみを前提とするため、値を定めない。将来複数 dialect に対応するときの拡張ポイントとして、フィールドの位置だけを予約した（[T26 複数 dialect 対応の設計方針を決める](../wayfinder/tickets/T26-multi-dialect-strategy.md)）。

---

## Predicate Expressions

行を絞る真偽値のノード。

### Schema

| `kind` | Field | Type | Required | Description |
|---|---|---|---|---|
| `and` | `nodes` | array | Yes | Predicate Expression のリスト。**2 個以上** |
| `or` | `nodes` | array | Yes | Predicate Expression のリスト。**2 個以上** |
| `not` | `node` | object | Yes | Predicate Expression |
| `predicate` | `field` | string | Yes | field 名。起点以外のデータセットの列は `<データセット id>.<field 名>` と書く（[Reachable Fields](#reachable-fields)） |
| | `op` | string (enum) | Yes | [Predicate operators](#predicate-operators) |
| | `value` | — | 条件付き | [Values](#values)。`is_null` / `is_not_null` では書かない |
| `sql` | `expression` | string | Yes | 真偽値の式。[Escape Hatches](#escape-hatches) |

### Important Notes

- **述語の左右で別 field を書ける**（`{kind: field}`）
- **左辺も右辺も到達列を書ける。** 規則は [Reachable Fields](#reachable-fields)

### Examples

```yaml
# 単一
{kind: predicate, field: AGE_GROUP, op: in, value: ["40代", "50代"]}

# 論理積
{kind: and, nodes: [{kind: predicate, field: A, op: eq, value: 1},
                    {kind: predicate, field: B, op: gt, value: 2}]}

# 否定
{kind: not, node: {kind: predicate, field: TITLE, op: ilike, value: "%DVD%"}}

# 右辺に別 field（延滞）
{kind: predicate, field: RETURN_DATE, op: gt, value: {kind: field, name: DUE_DATE}}

# NULL
{kind: predicate, field: LAST_LOGIN_AT, op: is_null}

# 左辺が到達列（起点 fact_orders から fact_order_lines 経由で dim_products へ）
{kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}

# 右辺が到達列（注文の合計金額より高い単価の商品を含む注文）
{kind: predicate, field: AMOUNT, op: lt, value: {kind: field, name: "dim_products.PRICE"}}
```

---

## Reachable Fields

レコードの絞り込みをデータセット自身がもつ属性だけでなく、そのテーブルと結合可能なテーブル（アウトリガーや関連ファクト）の情報を使って絞り込みたいことがある。
述語が、起点となるデータセット以外のデータセットの列を参照するとき、その列を**到達可能な列**と呼ぶ。

### 記法

`<データセット id>.<field 名>` の 2 部で書く。左側はデータセットの `id` であり、`name` ではない。3 部以上は書けない。

```yaml
# 左辺
{kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}

# 右辺
{kind: predicate, field: AMOUNT, op: lt, value: {kind: field, name: "dim_products.PRICE"}}
```

修飾を省略した `field: CATEGORY` は、起点のデータセットの列を指す。起点は `attribute_subsegment` では `population`、`aggregate_subsegment` では `dataset` である。起点自身を明示修飾した `"dim_members.AGE_GROUP"` は、省略形と同じ意味になる。

### 経路

経路は semantic model の `relationships` から自動で導出する。セグメント仕様に経路を書く場所は無い。

経路が自動で一意に定まるのは、semantic model が「各データセットは population への経路をちょうど 1 本だけ持つ」を満たすためである。複数の経路を持つモデルは semantic model 単体の検査 8 で落ちる。回避は、同一物理テーブルを複数のデータセットとして宣言することである。

辿れる経路の形は「1:N を 0 回以上 → N:1 を 0 回以上」に限る。一度 N:1 で一側へ辿ったら、そのあと 1:N で多側へは辿れない。詳細と生成 SQL は [`sql-generation.md`](./sql-generation.md)。

### 多側へのホップの制約

**述語 1 個が名指しできるデータセットは最大 2 つである。** 左辺の `field` で 1 つ、右辺の `{kind: field}` で 1 つになる。

この 2 つについて、起点からの**多側へのホップの並びが入れ子でなければならない**。片方の並びが、もう片方の並びの先頭部分になっている状態を指す。一側へのホップは条件に関係しない。

例に使うモデル。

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

起点を `fact_orders`（`aggregate_subsegment` の `dataset`）に置いたときの、多側へのホップの木。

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

起点 `fact_orders` での判定。

| # | 述語 | 左の多側へのホップ | 右の多側へのホップ | 判定 | 理由 |
| --- | --- | --- | --- | --- | --- |
| 1 | `AMOUNT < dim_products.PRICE` | なし | `lines` | 通る | 空は何の先頭部分でもある |
| 2 | `fact_order_lines.QTY > dim_products.STOCK` | `lines` | `lines` | 通る | 同じ並び |
| 3 | `line_events.SEQ > dim_products.PRICE` | `lines, events` | `lines` | 通る | `lines` が先頭部分 |
| 4 | `fact_order_lines.QTY > dim_members.QTY_LIMIT` | `lines` | なし | 通る | `dim_members` は起点から一側へ辿った先 |
| 5 | `fact_order_lines.QTY > fact_shipments.WEIGHT` | `lines` | `shipments` | **落ちる** | `fact_orders` で経路が 2 本に分かれる |
| 6 | `line_events.SEQ > fact_shipments.WEIGHT` | `lines, events` | `shipments` | **落ちる** | 同上 |

起点 `dim_members`（`attribute_subsegment`）での判定。木が 1 段深くなるだけで、規則は変わらない。

| # | 述語 | 左の多側へのホップ | 右の多側へのホップ | 判定 |
| --- | --- | --- | --- | --- |
| 7 | `fact_orders.AMOUNT > CREDIT_LIMIT` | `orders` | なし | 通る |
| 8 | `fact_orders.AMOUNT > fact_shipments.WEIGHT` | `orders` | `orders, shipments` | 通る |
| 9 | `fact_order_lines.QTY > fact_shipments.WEIGHT` | `orders, lines` | `orders, shipments` | **落ちる** |

5 と 9 は同じ形である。起点が変わっても、経路が分かれる位置が `fact_orders` である点は変わらない。

落ちる形を書きたい場合は、述語のエスケープハッチを使う。明細と配送のどちらを対応させるかを宣言する場所が無いためである。

### Important Notes

- **`id` と field の `name` にドットを含められない。** semantic model 単体の検査 10 / 11 が見る
- **参照トークンのドットは 0 個か 1 個である。** Stage 1 の検査 4 が見る
- **集約サブセグメントの述語から、関係を一側へ辿って population に届くことも到達である。** `intersect` で属性サブセグメントを並べた形でも書ける。両方の書き方を許す
- **2 つの書き方は、次の 2 つがそろうときに同じ集合を返す。**
  - 属性サブセグメントに移す部分が、`where` 全体か、最上位の `and` の子である。移す部分は、population の列と、population から一側へ辿った先の列だけを参照する。`or` や `not` を含んでもよい
  - `having` が 0 行キーで真にならない。0 行キーの値は、`kind: metric` ではメトリックの `default_value`（宣言が無ければ NULL）、`kind: sql` では `default_value`（宣言が無ければ除外）である
- **`having` が 0 行キーで真になるとき、集約の書き方は、移した部分が真にならない population のキーをすべて含む。**

---

## Having

集約結果を使った選択。

### Schema

| `kind` | Field | Type | Required | Description |
|---|---|---|---|---|
| `metric` | `name` | string | Yes | 宣言済みメトリック名 |
| | `op` | string (enum) | Yes | [Having operators](#having-operators) |
| | `value` | — | Yes | [Values](#values) |
| `sql` | `expression` | string | Yes | 集約後の真偽値の式。[Escape Hatches](#escape-hatches) |
| | `default_value` | boolean | No | 0行キー（`dataset` 側に対応行が無いキー）が候補に残るかどうかの既定値。省略時は0行キーを除外する |

### Important Notes

- **`AND` / `OR` を書けない**（`kind: metric`）。`COUNT(DISTINCT x) >= 3 かつ SUM(y) > 100` はサブセグメント 2 つで、`intersect` で分ける
- **右辺に別のメトリックを書けない。** `SUM(A) - SUM(B)` の形で表現する
- **`value` に `{kind: field}` を書けない。** 右辺はスカラーか `relative_date` に限る。検査 9 が見る
- **`kind: metric` のメトリックは、`dataset` が `aggregate_subsegment` の `dataset` と同じものに限る。** 検査 10 が見る
- **`kind: sql` の列参照は起点（`dataset`）の列に限る。** `{{ field }}` の形で書く。到達列（`{{ id.field }}`）は having では書けない。到達列で絞り込みたい場合は `where` を使う
- **`kind: sql` の `default_value` は `kind: metric` と同じ、宣言駆動の既定値である。** 式全体を真偽値の列として扱い、`default_value` を宣言すると0行キーにその既定値が当たる。式の意味は検査しない（[Escape Hatches](#escape-hatches)）ため、`default_value` の型は常に boolean 固定

### Examples

```yaml
having: {kind: metric, name: dvd_bluray_items, op: gte, value: 10}
having: {kind: metric, name: rental_count, op: eq, value: 0}
having: {kind: metric, name: last_rental_date, op: lt,
         value: {kind: relative_date, offset: -365, unit: day}}
having: {kind: sql, expression: "COUNT(*) FILTER (WHERE CAMPAIGN_ID = 'SPRING_HALF') >= 3"}
having: {kind: sql, expression: "COUNT(DISTINCT {{ TITLE_ID }}) >= 5", default_value: false}
```

---

## Values

`predicate` と `having` の `value` に書ける値。

### Schema

```
scalar | [scalar, ...] | <Value Node> | 省略
```

`scalar` の値域は `str` / `int` / `float` / `bool` / `date` / `datetime`。

### Value Nodes

| `kind` | Field | Type | Required | Description |
|---|---|---|---|---|
| `field` | `name` | string | Yes | field 名。起点以外のデータセットの列は `<データセット id>.<field 名>` と書く（[Reachable Fields](#reachable-fields)） |
| `relative_date` | `offset` | integer | No | 符号付き。**負が過去** |
| | `unit` | string (enum) | `offset` があるとき | [Units](#units) |

### Point-in-time

時点は Value Node の修飾子として表す。**専用の `period` フィールドを持たない。**

| 時点式 | 生成 SQL | 型 |
|---|---|---|
| `{kind: relative_date, offset: 0, unit: day}` | `CURRENT_DATE` | `DATE` |
| `{kind: relative_date, offset: -90, unit: day}` | `CURRENT_DATE - INTERVAL '90' DAY` | `TIMESTAMP` |
| `{kind: relative_date, offset: 7, unit: day}` | `CURRENT_DATE + INTERVAL '7' DAY` | `TIMESTAMP` |

### Absolute dates

2 つの表記を受ける。どちらも同じ SQL に落ちる。

```yaml
{kind: predicate, field: RENTAL_DATE, op: gte, value: 2026-08-13}     # YAML の日付型
{kind: predicate, field: RENTAL_DATE, op: gte, value: "2026-08-13"}   # ISO 8601 文字列
```

```sql
d >= CAST('2026-08-13' AS DATE)
```

**正規形は常に `CAST` を付ける。** 素の文字列リテラル（`d >= '2026-08-13'`）は書かない。実行結果はどちらでも同じだが、golden 比較（`qualify` による正規化）は `CAST` の有無を吸収しないため、どちらかに固定する必要がある（[T13](../wayfinder/tickets/T13-temporal-rendering.md) Resolution）。

### Important Notes

- **基準時刻は `CURRENT_DATE` 一本。** `datatype` が `Date` / `DateTime` / `DateTimeTz` のいずれでも切り替えない。将来的な拡張時には`relative_timestamp`等のkindを追加することで対応する。
- **タイムゾーンは warehouse の設定に依存する。** `DateTimeTz` の境界はセッション `TimeZone` が決める。クエリ中で宣言する場所を作らない（必要な場合はEscape Hatchesを利用）。
- **負の `offset` は `- INTERVAL '<絶対値>'` に正規化して描画する**
- **`offset≠0` の時点式は `TIMESTAMP` 系の型になるが、`CAST` は付けない。** `Date` 型 field との比較は暗黙変換に任せる。DuckDB・Snowflake の両方で、型が食い違ってもエラーにならず、値側を `CAST(... AS DATE)` で正規化した場合と判定結果が完全に一致することを実測済み（[T13](../wayfinder/tickets/T13-temporal-rendering.md) Resolution）。
- **`DateTime` / `DateTimeTz` の列では境界が 0 時になる（SQL標準の挙動そのまま）。** 下限側で `gt` と `gte` の差が「0 時ちょうどの行」だけになり、上限側では境界日の日中が落ちる
- **`Date` 型の列はこの境界 0 時挙動の対象外である。** 時刻を持たず常に 0 時のため、暗黙変換が起きても判定結果は変わらない（同上、実測済み）。
- **`Unit`は`day`のみ。**

---

## Escape Hatches

標準で用意している構造だけでは定義できないようなケースに備え、SQLを直接記述することができるエスケープハッチを用意する。

### Schema

| 位置 | 形 | `expression` が返すもの |
|---|---|---|
| Predicate Expression | `{kind: sql, expression: "<式>"}` | 行の真偽値（集約前） |
| Having | `{kind: sql, expression: "<式>"}` | 集約後の真偽値 |

### Important Notes

- **中身は物理名であり dialect 固有である。**
- **列参照は `{{ }}` タグで書く。** `{{ field }}`（起点の列）または `{{ id.field }}`（到達列）の形にする。修飾の省略規則は [Reachable Fields](#reachable-fields) の決定2と同じで、起点は `attribute_subsegment` では `population`、`aggregate_subsegment` では `dataset`
- **タグの中身だけを semantic model で検査する**（検査 4 / 6 / 8 / 9 / 14 の対象に、タグ内の参照トークンも含む）。タグの外側の SQL は検査しない
- **利用者は生成 SQL 側の別名を知る必要はない。** タグをコンパイラが正しい別名に展開する
- **コンパイラが組み立てた `FROM` / `JOIN` の列は、タグで書く。** タグを使わずに直書きすることは想定しない。直書きした列がその時点の `FROM` / `JOIN` に存在しなければ実行時エラーになる。誤用として扱い、検査は追加しない
- **自前の `FROM` を持つサブクエリの中は、物理名で書く。** テーブルはデータセットの `source`、列は field の `expression` である。field の `name` ではない。サブクエリから外側の列を参照するときはタグで書く
- **構文エラーはコンパイル時に出る**（タグを展開した後の文字列が sqlglot でパースされる）。意味・型は検査しない
- **サブセグメント全体・セグメント全体を生 SQL にする形は持たない**
- **真偽値であること・サブクエリの有無・`having` の集約関数の有無は検査しない。** 構文検査の範囲は sqlglot のパースが通ることだけである。DDL / DML・複数文はここで `ParseError` になる。それ以外の誤用は実行時エラーか DB のコンパイルエラーに委ねる（[T20](../wayfinder/tickets/T20-escape-hatch-parse-scope.md)）

### Examples

```yaml
where:  {kind: sql, expression: "CAST({{ RENTAL_AT }} AS DATE) >= CURRENT_DATE - 90"}
where:  {kind: sql, expression: "{{ RETURN_DATE }} > {{ dim_products.RESTOCK_DATE }}"}
having: {kind: sql, expression: "COUNT(DISTINCT TITLE_ID) >= 5"}
```

---

## Validation

### Stage 1 ── `セグメント仕様` 単体

| # | 検査 |
|---|---|
| 1 | `version` が `"0.0.1"` |
| 2 | `kind` の判別が付き、その `kind` の必須フィールドが揃っている。サブセグメントの宣言のキーがすべて文字列で、値に bytes などを含まない |
| 3 | `op` と `value` の形が期待するフォーマットに対応する（`in` / `not_in` はリスト、`is_null` / `is_not_null` は値なし、それ以外はスカラーか Value Node） |
| 4 | 参照トークン（`predicate.field` と `{kind: field}` の `name`）に含まれるドットが 0 個か 1 個である |
| 16 | `having.kind = sql` に `default_value` を書く場合、型が boolean である |
| 17 | `having.kind = sql` の `{{ }}` タグ内の参照トークンにドットを含めない（起点の field 名のみで、到達列は書けない） |
| 18 | `in` / `not_in` の `value` リストの要素が、すべて scalar の値域（[Values](#values) の `str` / `int` / `float` / `bool` / `date` / `datetime`）に収まる（NULL を含まない） |

### Stage 2 ── semantic model と突き合わせる

semantic model 単体の検査 1〜13 は [`semantic-model.md`](./semantic-model.md)。

| # | 検査 |
|---|---|
| 5 | `population` が `population_key` を持つデータセットの名前である |
| 6 | `attribute_subsegment` の述語の `field` が、起点（`population`）または到達先の field 名である |
| 7 | `aggregate_subsegment` の `dataset` が宣言済みデータセットの `id` である |
| 8 | `aggregate_subsegment` の述語の `field` が、起点（`dataset`）または到達先の field 名である |
| 9 | `{kind: field, name: X}` の `X` が、起点または到達先の field 名である。`having` の `value` には `{kind: field}` を書けない |
| 10 | `having.kind = metric` の `name` が宣言済みメトリック名であり、そのメトリックの `dataset` が `aggregate_subsegment` の `dataset` と一致する |
| 11 | `op` と field の `datatype` が整合する（[Predicate operators](#predicate-operators)） |
| 12 | `value` のスカラー型が field の `datatype` と互換である |
| 13 | `{kind: field, name: X}` の `X` の `datatype` が左辺の field と互換である |
| 14 | 述語 1 個が名指しする 2 つのデータセットについて、起点からの多側へのホップの並びが入れ子である（[Reachable Fields](#reachable-fields)） |
| 15 | 起点から到達先へ、形の規則 `(1:N)* → (N:1)*` を満たす経路が存在する（[Reachable Fields](#reachable-fields)） |

[T5 到達に伴う検査の追加と番号体系を決める](../wayfinder/tickets/T5-validation-additions.md) が番号を振り直した。検査 15 が新設分である。

[T8 述語エスケープハッチの名前解決を決める](../wayfinder/tickets/T8-escape-hatch-predicate.md) により、検査 4 / 6 / 8 / 9 / 14 は Escape Hatches（[Escape Hatches](#escape-hatches)）の `{{ }}` タグ内の参照トークンにも同様に適用する。検査 14 の「2つのデータセット」は、1つのエスケープハッチが複数タグで名指しした全データセットに一般化する。

[T9 Having エスケープハッチの評価位置を決める](../wayfinder/tickets/T9-escape-hatch-having.md) が検査 16 / 17 を追加した。`having.kind = sql` は式全体を真偽値の列として扱い（[Having](#having) Important Notes）、`where` 側と異なりタグの修飾（到達列）を許さない。

[T12 op から SQL への対応表と 3VL の扱いを決める](../wayfinder/tickets/T12-op-mapping-and-3vl.md) が検査 18 を追加した。`in` / `not_in` の value リストに NULL が混ざると、`NOT IN` が 3VL により全行を落とすなどの挙動を招くため、そもそもリストに NULL を許さない。「値が X、または未設定」は `or([predicate(op: in, ...), predicate(op: is_null, ...)])` で書く。

---

## Complete Example

「過去 365 日でレンタル 20 回以上、かつ直近 30 日は 0 回」（休眠リスク）。

前提となる semantic model（詳細は [`semantic-model.md`](./semantic-model.md)）。

```yaml
version: "0.0.1"

semantic_model:
  - name: rental_video

    datasets:
      - id: dim_members
        name: dim_members
        source: warehouse.dim_members
        population_key: MEMBER_ID
        fields:
          - name: MEMBER_ID
            expression: MEMBER_ID
            datatype: String

      - id: fact_rental_progress
        name: fact_rental_progress
        source: warehouse.fact_rental_progress
        fields:
          - name: MEMBER_ID
            expression: MEMBER_ID
            datatype: String
          - name: RENTAL_ID
            expression: RENTAL_ID
            datatype: String
          - name: RENTAL_DATE
            expression: RENTAL_DATE
            datatype: Date

    relationships:
      - name: rental_to_member
        from: fact_rental_progress
        to: dim_members
        cardinality: many_to_one
        on:
          - {from: MEMBER_ID, op: eq, to: MEMBER_ID}

    metrics:
      - name: rental_count
        dataset: fact_rental_progress
        datatype: Integer
        expression: COUNT(fact_rental_progress.RENTAL_ID)
        default_value: 0
```

このモデルを前提としたセグメント仕様。

```yaml
version: "0.0.1"

segment:
  name: 休眠リスク
  population: dim_members
  set_expression:
    kind: intersect
    nodes:
      - kind: aggregate_subsegment
        dataset: fact_rental_progress
        where:
          kind: predicate
          field: RENTAL_DATE
          op: gt
          value: {kind: relative_date, offset: -365, unit: day}
        having: {kind: metric, name: rental_count, op: gte, value: 20}

      - kind: aggregate_subsegment
        dataset: fact_rental_progress
        where:
          kind: predicate
          field: RENTAL_DATE
          op: gt
          value: {kind: relative_date, offset: -30, unit: day}
        having: {kind: metric, name: rental_count, op: eq, value: 0}
```
