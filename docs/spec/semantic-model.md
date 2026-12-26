# semantic model の宣言形式

Version: 0.0.1

[Apache Ossie](https://github.com/apache/ossie) `0.2.0.dev0` の構造にならい作成されている。
差分は [Apache Ossie との差分](#apache-ossie-との差分) を参照。

## Table of Contents

1. [Enumerations](#enumerations)
2. [Semantic Model](#semantic-model)
3. [Datasets](#datasets)
4. [Fields](#fields)
5. [Relationships](#relationships)
6. [Metrics](#metrics)
7. [Validation](#validation)
8. [Apache Ossie との差分](#apache-ossie-との差分)
9. [Complete Example](#complete-example)

---

## Enumerations

### Data types

| DataType | 説明 |
|---|---|
| `String` | 可変長 Unicode 文字列 |
| `Integer` | 正確な整数 |
| `Decimal` | 正確な 10 進数 |
| `Float` | 近似浮動小数点数 |
| `Boolean` | 真偽値 |
| `Date` | 時刻を持たない暦日 |
| `Time` | 日付とタイムゾーンを持たない時刻 |
| `DateTime` | タイムゾーンを持たない日時 |
| `DateTimeTz` | タイムゾーンまたはオフセットを伴う日時 |
| `Opaque` | 不明なデータ型。一部のdialectにしか適用できないものなどで使う。 |

### Join operators

`relationships[].on[].op` に書ける演算子。

`eq` / `gt` / `gte` / `lt` / `lte`

### Cardinality

`relationships[].cardinality` に書ける値。

| Cardinality | 説明 |
|---|---|
| `many_to_one` | `from` が多側、`to` が一側 |
| `one_to_many` | `from` が一側、`to` が多側 |
| `one_to_one` | 両側とも一側 |

### Dialect

`dialect` に書ける値。

0.0.1 は単一 dialect のみを前提とするため、値を定めない。将来複数 dialect に対応するときの拡張ポイントとして、フィールドの位置だけを予約した（[T26 複数 dialect 対応の設計方針を決める](../wayfinder/tickets/T26-multi-dialect-strategy.md)）。

---

## Semantic Model

宣言全体を包む最上位の入れ物。各JSONまたはYAMLドキュメントは、正確に1つだけのセマンティックモデルを表している。

### Schema

| Field | Type | Required | Description |
|---|---|---|---|
| `version` | string | Yes | 本スキーマの版。`"0.0.1"` |
| `dialect` | string (enum) | No | SQL の描画方言。値は未定（[Dialect](#dialect)） |
| `semantic_model` | array | Yes | モデルのリスト。1 件のみ |

### `semantic_model[]`

| Field | Type | Required | Description |
|---|---|---|---|
| `name` | string | Yes | モデル名 |
| `datasets` | array | Yes | データセットのリスト |
| `relationships` | array | No | 関係のリスト |
| `metrics` | array | No | メトリックのリスト |

### Example

```yaml
version: "0.0.1"

semantic_model:
  - name: rental_video
    datasets: []
    relationships: []
    metrics: []
```

---

## Datasets

業務上の実体を表す論理的なデータセット。

### Schema

| Field | Type | Required | Description |
|---|---|---|---|
| `name` | string | Yes | データセット名 |
| `id` | string | Yes | 識別子。参照はすべてこの名前で行う。ドットを含められない |
| `source` | string | Yes | 物理テーブルまたはビュー（`database.schema.table`） |
| `fields` | array | Yes | 列のリスト |
| `population_key` | string | No | 同一データセットの field 名。宣言したことが population であることの表明 |

### Population key

`population_key` を宣言したデータセットが `population` になる。

- 単一列である。 複合キーは受けない
- 値が population の行を一意に識別する
- 1 行が何を表すかは宣言が定める（「1 行 = 1 顧客」か「1 行 = 1 世帯」か）
- 不透明である。 等値比較と `in` 以外の演算を受けない
- 時間的安定性は要求しない。 能力等級に影響する（[`output-contract.md`](./output-contract.md)）

### Important Notes

- `name` と `source` が独立しているため、同一物理テーブルを複数のデータセットとして宣言できる
- `population_key` を持つデータセットは 1 つ以上必要である
- 複数の population が並立してよい。1 つのセグメントはそのうち 1 つを選ぶ

### Example

```yaml
datasets:
  - id: dim_members
    name: 顧客
    source: warehouse.dim_members
    population_key: MEMBER_ID
    fields: []
```

---

## Fields

行レベルの属性。述語・`relationships[].on`・`population_key`・メトリックの式が `name` で参照する。

### Schema

| Field | Type | Required | Description |
|---|---|---|---|
| `name` | string | Yes | データセット内で一意な論理名。ドットを含められない |
| `expression` | string | Yes | 物理列名。下記 |
| `datatype` | string (enum) | Yes | [Data types](#data-types) |

### Expression

```yaml
expression: MEMBER_ID
```

- 単純な列参照のみ。 計算式は書けない
- 物理列名はここにしか現れない
- Case sensitive/他バイト文字を含む物理名が使えるDB・WHでは、二重引用符で囲むなど、その製品でサポートされる方法で記述する。

### Example

```yaml
fields:
  - name: RENTAL_DATE
    expression: RENTAL_DATE
    datatype: Date
```

---

## Relationships

データセット間の結合。

### Schema

| Field | Type | Required | Description |
|---|---|---|---|
| `name` | string | Yes | 関係の名前 |
| `from` | string | Yes | データセット名 |
| `to` | string | Yes | データセット名 |
| `cardinality` | string | Yes | [Cardinality](#cardinality) のいずれか |
| `on` | array | Yes | 結合条件のリスト。要素は `{from: <field 名>, op: <operator>, to: <field 名>}` |

### Important Notes

- `on` の左右は必ず列である。リテラルも式も書けない
- `op`に対して等値以外の演算子も利用可能。複合等値・期間結合（SCD）などが書けるようにする
- 結合して行が増えないこと(fan-out)はこのツール内では検証しない
- テーブルがpopulation への関わり方を複数もつなら、その数だけデータセットを宣言する。 各データセットは population への経路をちょうど 1 本だけ持つ
- `cardinality` は `from` と `to` のどちらが多側かを定める。`from` / `to` の順序では定まらない
- `many_to_many` は受けない。ブリッジ表を 1 つのデータセットとして宣言し、`many_to_one` 2 本に分解する

### Examples

```yaml
# 単一列の等値
relationships:
  - name: rental_to_member
    from: fact_rental_progress
    to: dim_members
    cardinality: many_to_one
    on: [{from: MEMBER_ID, op: eq, to: MEMBER_ID}]
```

```yaml
# 期間結合（SCD Type 2）
relationships:
  - name: rental_to_member_version
    from: fact_rental_progress
    to: dim_members_history
    cardinality: many_to_one
    on:
      - {from: MEMBER_ID,   op: eq,  to: MEMBER_ID}
      - {from: RENTAL_DATE, op: gte, to: VALID_FROM}
      - {from: RENTAL_DATE, op: lt,  to: VALID_TO}
```

```yaml
# 同一物理テーブルを 2 つのデータセットとして宣言し、経路を分ける
datasets:
  - id: fact_service_by_holder
    name: fact_service_by_holder
    source: warehouse.fact_service
    fields: [{name: HOLDER_MEMBER_KEY, expression: HOLDER_MEMBER_KEY, datatype: String}]
  - id: fact_service_by_payer
    name: fact_service_by_payer
    source: warehouse.fact_service
    fields: [{name: PAYER_MEMBER_KEY, expression: PAYER_MEMBER_KEY, datatype: String}]

relationships:
  - name: service_to_holder
    from: fact_service_by_holder
    to: dim_members
    cardinality: many_to_one
    on: [{from: HOLDER_MEMBER_KEY, op: eq, to: MEMBER_ID}]
  - name: service_to_payer
    from: fact_service_by_payer
    to: dim_members
    cardinality: many_to_one
    on: [{from: PAYER_MEMBER_KEY, op: eq, to: MEMBER_ID}]
```

---

## Metrics

データセットを集計して得られる、populationの1レコードごとに対して計算されたメトリクス。
集約サブセグメントで利用する。

### Schema

| Field | Type | Required | Description |
|---|---|---|---|
| `name` | string | Yes | メトリック名 |
| `dataset` | string | Yes | 集計対象のデータセット名 |
| `datatype` | string | Yes | 集計の結果が何のデータ型になるか |
| `default_value` | — | No | 集計結果が得られない場合のデフォルト値。型は同じメトリックの `datatype` に従う。省略時は Null |
| `expression` | string | Yes | 集約式。下記 |

### Expression

```yaml
expression: SUM(fact_rental_progress.DVD_BLURAY_ITEMS)
```

- 必ず集約関数が適用されている
- カラムは常に `<データセット id>.<field 名>` で定義される。左側はデータセットの `id` であり `name` ではない。右側は field の `name` であり、物理列名ではない（物理列名は [Fields](#fields) の `expression` にしか現れない）
- `dataset` 以外のデータセットの列も参照できる。経路は `relationships` から自動で導出する。参照先は、`dataset` から一側へのホップ（N:1）だけで届くデータセットに限る。多側へのホップを含む経路を参照する宣言は検査で落ちる（[Validation](#validation) 検査 12）。多側へのホップを `JOIN` で辿ると集約対象の行が複製され、`SUM` / `COUNT` が二重計上されるためである
- アスタリスクも使用可能。`COUNT(*)` はどのデータセットにも使える。`*` はデータセット参照を持たないため、上記の規則の対象外である

### Important Notes

- パラメータを持たない。セグメント仕様からは名前だけで呼び出される。

### Examples

```yaml
metrics:
  - name: dvd_bluray_items
    dataset: fact_rental_progress
    datatype: Integer
    expression: SUM(fact_rental_progress.DVD_BLURAY_ITEMS)

  - name: rental_count
    dataset: fact_rental_progress
    datatype: Integer
    expression: COUNT(fact_rental_progress.RENTAL_ID)

  - name: last_rental_date
    dataset: fact_rental_progress
    datatype: Date
    expression: MAX(fact_rental_progress.RENTAL_DATE)
```

---

## Validation

semantic model を読み込んだ時点で以下のチェックを行う。

| # | 検査 |
|---|---|
| 1 | `semantic_model` が 1件存在すること |
| 2 | idと名前の重複がないこと（データセット / 関係 / メトリック / データセット内の field） |
| 3 | field・metric の `datatype`、relationship の `cardinality` が、それぞれ宣言され、enumのいずれかの値であること |
| 4 | `population_key` が同一データセットのfield名を指すこと |
| 5 | `population_key` を持つデータセットが 1 つ以上あること |
| 6 | 関係の `from` / `to` が実在するデータセットであり、`on` の左右がそれぞれのデータセットが持つfield名を指すこと |
| 7 | 関係の有向グラフに閉路がないこと |
| 8 | 各データセットから、`population_key` を持つ全データセットへの単純路の本数の合計が、ちょうど1本であること |
| 9 | `to` が `population_key` を持つデータセットで、`on` の `to` 側列がその `population_key` を指すなら、`cardinality` が `many_to_one` か `one_to_one` であること |
| 10 | データセットの `id` にドットが含まれないこと |
| 11 | field の `name` にドットが含まれないこと |
| 12 | メトリック式が参照するデータセットへの経路が、`dataset` から到達先まで一側へのホップ（N:1）だけで構成されること |
| 13 | `default_value` のスカラー型が、同じメトリックの `datatype` と互換であること |

検査 10 と 11 は、セグメント仕様の到達列が `<データセット id>.<field 名>` の 2 部で書かれることを成立させる。両方でドットを禁じると、参照トークンに含まれるドットは 0 個か 1 個に定まる（[`segment-spec.md`](./segment-spec.md) の Reachable Fields）。

検査 8 は「テーブルが population への関わり方を複数もつなら、その数だけデータセットを宣言する。各データセットは population への経路をちょうど 1 本だけ持つ」（Relationships の Important Notes）を検査に昇格させたものである。関係を `from` / `to` の向きを無視した無向グラフとして見て判定する。有向グラフに閉路が無くても（検査 7 を満たしても）、同じデータセットが 2 つの異なる経路から共有されると無向グラフには閉路ができる。例えば `fact_order_lines` と `fact_returns` が両方とも同じ `dim_products` に結合し、かつ両方とも同じ `fact_orders` 経由で population に届く場合、`dim_products` から population への単純路が `fact_order_lines` 経由と `fact_returns` 経由の 2 本になる。回避は `dim_products_ordered` / `dim_products_returned` のように、関わり方の数だけデータセットを分けて宣言することである（Relationships の Examples）。

検査 9 の前提は、population 対象のデータセットが基準時刻に 1 行だけを持つ（SCD 構造を持たない）ことである。この前提は `CONTEXT.md` の用語「基準時刻」（セグメントが評価される時刻。`CURRENT_DATE` / `CURRENT_TIMESTAMP` になる）と「サブドメイン一覧」（本ツールは Authoring サブドメインに限る）から成り立つ。Authoring の外（例えば配信当時の母集団を扱う Analytics）では崩れうるため、**未検査**として扱う。

---

## Apache Ossie との差分

### 拡張（Ossie に無いものを足す）

| Field | 置き場所 |
|---|---|
| `population_key` | `datasets[]` |
| `on` | `relationships[]`（Ossie はequalしか指定できない） |
| `cardinality` | `relationships[]`（Ossie は `from` を多側と規定し、宣言の順序で表す。pickset は明示宣言にする。Ossie の ROADMAP「Make Relationship Cardinality Explicit」（discussion #50）と同方向） |

### 制約（Ossie で書けるが受け付けない）

| # | 制約 |
|---|---|
| 1 | `semantic_model` は 1 件のみ |
| 2 | `datatype` は必須（Ossie では任意） |
| 3 | `expression` は単純な文字列（Ossie の `dialects[]` 配列は受けない） |

### 無視するフィールド

宣言されていてもエラーにしない。読まない。

`ai_context` / `label` / `description` / `unique_keys` / `dimension.is_time` / `primary_key` / `custom_extensions`

### 表現しないもの

以下の制約は、利用者がデータモデリングを行いdbt等で事前加工により解決する必要がある。このツールでは解決策を提供しない。

| 問題 | 逃がし先 |
|---|---|
| 複合キー | サロゲートキーを事前生成し、単一列として宣言する |
| キーの変更 | 旧値を新値にマップする view |
| 計算による列の追加 | その列を作る view |

---

## Complete Example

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
          - name: AGE_GROUP
            expression: AGE_GROUP
            datatype: String

      - id: fact_rental_progress
        name: fact_rental_progress
        source: warehouse.fact_rental_progress
        fields:
          - name: MEMBER_ID
            expression: MEMBER_ID
            datatype: String
          - name: RENTAL_DATE
            expression: RENTAL_DATE
            datatype: Date
          - name: DVD_BLURAY_ITEMS
            expression: DVD_BLURAY_ITEMS
            datatype: Integer

    relationships:
      - name: rental_to_member
        from: fact_rental_progress
        to: dim_members
        cardinality: many_to_one
        on:
          - {from: MEMBER_ID, op: eq, to: MEMBER_ID}

    metrics:
      - name: dvd_bluray_items
        dataset: fact_rental_progress
        datatype: Integer
        default_value: 0
        expression: SUM(fact_rental_progress.DVD_BLURAY_ITEMS)
```
