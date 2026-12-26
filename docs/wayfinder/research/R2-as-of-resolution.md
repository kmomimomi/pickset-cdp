# R2 時点解決（as-of / SCD Type 2）の宣言方法の先行事例

- 調査日: 2026-09-22
- 対応チケット: [R2 時点解決（as-of / SCD）の宣言方法の先行事例を調べる](../tickets/R2-prior-art-as-of.md)
- 調査方法: WebSearch / WebFetch。一次情報（公式ドキュメント・SQL リファレンス・仕様リポジトリ）を優先した。二次情報に依拠した箇所はその旨を明記する。

---

## 要約

- 先行事例は 2 系統に分かれる。時点（as-of の瞬間）を**問い側**から取るのは (B) だけで、(A) はすべて宣言側に固定される。

| 型 | 定義 | 採用例 |
|---|---|---|
| (A) | ON 句に任意 SQL を書かせる | Looker `sql_on` / Cube `joins[].sql` / Malloy `on <boolean expression>` |
| (B) | 有効期間列を「役割マーカー」として宣言し、結合条件は engine が生成する | dbt MetricFlow の `validity_params` |

- pickset-cdp の `relationships[].on` に非等値を並べる方式は **(A) を構造化した中間形**で、先行事例から外れていない。
- Apache Ossie 本体は `from_columns` / `to_columns` の等値ペアのみで、非等値をまだ表現できない。SCD-2 / ASOF は公開討論中で、暫定的に `custom_extensions` に逃がす扱いになっている。Ossie 準拠を名乗るなら「拡張」であることの明示が必要になる。
- **有効期間の重複を検知する先行事例は 1 つも見つからなかった。**

| 実装 | 重複期間への対応 |
|---|---|
| MetricFlow | 「非重複であること」を利用者の責務として文書化するだけ |
| Looker / Malloy / Cube | 黙って fan-out する（Malloy は "explodes silently" と明言） |
| `ASOF JOIN` | tie のとき**非決定的に 1 行**を返す（Snowflake は明文、DuckDB は再現報告あり） |

- 生成 SQL の正規形として **`ASOF JOIN` は採れない**。

| dialect | `ASOF JOIN` の有無 |
|---|---|
| Snowflake / DuckDB / ClickHouse / Apache Doris | あり |
| BigQuery / PostgreSQL / Trino | なし |
| Databricks | SQL 表層に文書化された構文が見つからない |

MetricFlow も範囲条件つき `LEFT OUTER JOIN` を生成する。

---

## 調査結果

### 1. Apache Ossie（apache/ossie）

**relationships の表現力**（[core-spec/spec.md](https://github.com/apache/ossie/blob/main/core-spec/spec.md)）

- `relationships[]` のフィールドは `name` / `from`（多側）/ `to`（一側）/ `from_columns`（FK の配列）/ `to_columns`（PK・一意キーの配列）/ `ai_context` / `custom_extensions`。
- 「`from_columns` の列順は `to_columns` の列順に対応しなければならない」「両配列は同じ列数でなければならない」とある。したがって**列対列の等値対応しか書けない**。非等値演算子についての記述は無い。
- 「Relationships are always many-to-one (from the referencing dataset to the referenced dataset)」（[docs/index.md](https://github.com/apache/ossie/blob/main/docs/index.md)）。

**時間次元の扱い**

- `dimension.is_time` は "a *temporal-role marker*: whether the field should be treated as a time dimension for time-series analysis or temporal filtering, regardless of its data type" と定義され、未指定時は `datatype` が `Date` / `Time` / `DateTime` / `DateTimeTz` なら `true`。
- spec.md に **SCD / 有効期間 / as-of / point-in-time の記述は無い**。fan-out・多対多・一意性検証の記述も無い。

**式言語**（[core-spec/expression_language.md](https://github.com/apache/ossie/blob/main/core-spec/expression_language.md)）

- 比較演算子は `=`, `<>`, `!=`, `<`, `>`, `<=`, `>=` を持つ。
- ただし "Not Supported in Expressions" の表に「`SELECT` / `FROM` / `JOIN` | Handled by semantic layer」があり、**結合は式言語の射程外**。仕様は論理層のみを対象とする。サブクエリ・CTE・**arbitrary join expressions** は将来提案に委ねると明記している。

**議論の現状**（[ROADMAP.md](https://github.com/apache/ossie/blob/main/ROADMAP.md) / [discussion #4](https://github.com/apache/ossie/discussions/4)）

- ROADMAP の Current Efforts には次が並ぶ。
  - "Relationship Semantics"（#24）
  - "Complex Relationship Definitions"（#4）
  - "Make Relationship Cardinality Explicit"（#50）
  - "Inner join in relationships"（#11）

  Future Efforts には "Dimensions, Hierarchies, and Time Semantics"（"Standardized time semantics" / Date Spine #47 / calendar #44）がある。**join 意味論と時間意味論はどちらも未確定。**
- discussion #4 では、等値結合のみという制限に対して 5 つの課題（範囲結合 / 結合時の関数適用 / 結合条件のフィルタ / 複数テーブル結合 / AI 条件）が挙げられている。逐語引用:
  - djwaldo（2026-07-30）: "ThoughtSpot supports range and ASOF joins (timezone bridges, SCD-2 effective-date windows, point-in-time lookups)"
  - 同: "Interim guidance we received was to carry the non-equality predicates in custom_extensions on the relationship"
  - 同: "Expression_language.md already anticipates 'arbitrary join expressions'"
  - ibrahimbhuiya-dev（2026-09-15）: "Filter on joins is incredibly important for SCD2 tables"

**(a)/(b)/(c) のまとめ**

| 観点 | Ossie |
|---|---|
| (a) 時点解決の置き場所 | **表現できない**。暫定指針は関係の `custom_extensions` に非等値述語を持たせること（= 宣言側に埋める方向） |
| (b) 重複期間 | 記述なし（fan-out・一意性の言及自体が無い） |
| (c) 生成 SQL | 等値 join のみ。多対一の向き固定 |

> 示唆: pickset-cdp の `on`（`{from, op, to}` のリスト）は、Ossie が「将来提案」に送った部分を**先に小さく決めた**格好になる。Ossie が `custom_extensions` に逃がす案を採っているのに対し、pickset は第一級の構造にしている。`semantic-model.md` の「Apache Ossie との差分」に `on` が拡張として既に書かれているのは正しい。

---

### 2. dbt: snapshot（SCD2）と Semantic Layer / MetricFlow

**dbt snapshot**（[Add snapshots to your DAG](https://docs.getdbt.com/docs/build/snapshots)）

- snapshot はミュータブルなソースに対する SCD Type 2 を実装する。メタ列 `dbt_valid_from` / `dbt_valid_to` を付ける。
- 既定では現行行の `dbt_valid_to` は `NULL`。dbt v1.9+ の `dbt_valid_to_current` 設定で `9999-12-31` のような番兵値にできる。
- 点時刻結合そのものに専用構文は無い。慣行は「fact の日付が `dbt_valid_from` と `COALESCE(dbt_valid_to, ...)` の間にある」という**ON 句の範囲条件**（[bluu.dev の解説](https://bluu.dev/scd2-with-dbt-snapshots)、二次情報）。

**MetricFlow の `validity_params`**（[Dimensions | dbt Developer Hub](https://docs.getdbt.com/docs/build/dimensions)）

- "MetricFlow supports joins against dimensions values in a semantic model built on top of a slowly changing dimension (SCD) Type II table."
- 宣言は時間ディメンション側に置く。結合条件そのものは書かない:

```yaml
columns:
  - name: start_date
    granularity: day
    dimension:
      type: time
      name: tier_start
      validity_params:
        is_start: true
  - name: end_date
    granularity: day
    dimension:
      type: time
      name: tier_end
      validity_params:
        is_end: true
```

- キーは主キーではなく `natural` キーとして宣言する: "Use a `natural` key as an entity `type`, which means you don't need a `primary` key. In most instances, SCD tables don't have a logically usable `primary` key because `natural` keys map to multiple rows."
- **生成 SQL は範囲条件つき `LEFT OUTER JOIN`**（ドキュメント掲載の形）:

```sql
select metric_time, dimensions_1, sum(1) as num_events
from events a
left outer join scd_dimensions b
on   a.entity_key = b.entity_key
 and a.metric_time >= b.valid_from
 and (a.metric_time < b.valid_to or b.valid_to is null)
group by 1, 2
```

- **時点は問い側から来る**。結合に使われるのは `a.metric_time` である。これはクエリの時間粒度に応じて決まる集計時間ディメンションを指す。宣言側には「どの列が valid_from / valid_to か」しか書かない。粗い粒度で問うたときの縮約規則もドキュメントが定めている: "MetricFlow associates the metric with the earliest available dimension value within a coarser time window, such as a month. By default, it uses the group valid at the start of this time granularity."
- 重複期間についての規範（逐語）:
  - "The `valid_from` and `valid_to` properties must be specified exactly once per SCD table configuration."
  - "The `valid_from` and `valid_to` properties shouldn't be used or specified on the same time dimension."
  - "The `valid_from` and `valid_to` time dimensions must cover a non-overlapping period where one row matches each natural key value (meaning they must not overlap and should be distinct)."
  - → **非重複は利用者の責務として文書化されているだけで、検知・警告の記述は無い。**
- 欠損期間は既定値で埋めず `NA` に落ちる: "if sales_person_id 456 is Tier 2 from 2022-03-08 onwards, but there is no associated tier level dimension for this person from 2022-03-01 to 2022-03-08, then all transactions associated with sales_person_id 456 for the month of March will be grouped under 'NA'".
- 制限: "Currently, semantic models with SCD Type II dimensions cannot contain simple metrics."

**`join_to_timespine` は別物**（[MetricFlow time spine](https://docs.getdbt.com/docs/build/metricflow-time-spine) / [Creating metrics](https://docs.getdbt.com/docs/build/metrics-overview)）

- time spine は「1 日 1 行の日付表」で、累積メトリックや**穴埋め**（`join_to_timespine` + `fill_nulls_with`）に使う。SCD の時点解決とは無関係。R2 の文脈で両者を混ぜないこと。

| 観点 | dbt / MetricFlow |
|---|---|
| (a) | **ハイブリッド**。宣言側に「どの列が有効期間か」というマーカーのみ。時点は問い側（`metric_time`）。結合条件は engine が生成 |
| (b) | 非重複を**要件として文書化**。検知の記述なし。欠損期間は `NA` |
| (c) | 範囲条件つき `LEFT OUTER JOIN`（`>=` と `< ... or is null`）。`ASOF JOIN` は使っていない |

---

### 3. Cube

**joins の宣言**（[Joins | Cube documentation](https://docs.cube.dev/reference/data-modeling/joins)）

- `sql` は ON 句相当: "`sql` is necessary to indicate a related column between cubes. It is important to properly specify a matching column when creating joins."（YAML では `"{orders}.customer_id = {customers.id}"`、JS では `${CUBE}.customer_id = ${customers.id}`）
- `relationship` は `one_to_one` / `one_to_many` / `many_to_one`（旧 `hasOne` / `hasMany` / `belongsTo`）。
- "All joins are generated as `LEFT JOIN`"。
- `primary_key` が必須: "In order for a join to work, it is necessary to define a `primary_key` as specified below. It is a requirement when a join is defined so that Cube can handle row multiplication issues."（[Joins between cubes](https://cube.dev/docs/product/data-modeling/concepts/working-with-joins) でも chasm / fan trap の処理に必要と説明）
- **非等値条件の明示的な許可・例はドキュメントに無い。** `sql` が生の SQL 断片であることから書ける可能性は高いが、これは推測。
- ただし engine 自身は範囲条件のみの join を生成する。rolling window の生成 SQL は等値述語を持たない日付範囲 join になる（[issue #11770](https://github.com/cube-js/cube/issues/11770)）:

```sql
FROM time_series LEFT JOIN cte_0 AS rolling_source
  ON rolling_source.activity_date_day >= TIMESTAMP(TIMESTAMP_SUB(time_series.date_from, INTERVAL 7 DAY))
 AND rolling_source.activity_date_day <  TIMESTAMP(time_series.date_from)
```

- 同 issue は「等値述語が無いため中間行数が（entities × window length × anchors）の積になる」という性能上の落とし穴を報告している。**非等値 join は書けても、Cube の最適化・集約前提と噛み合わないことがある**という実例。

**time dimension と rollup**（[Pre-aggregations](https://cube.dev/docs/reference/data-model/pre-aggregations)）

- rollup は選んだディメンションで事前集約したもの。`time_dimension` を使うときは `granularity` が必須（`second` … `year` または custom）。
- `rollup_join` は別データソースの rollup 同士を Cube Store 内で結合する ephemeral な事前集約。複数 cube にまたがる rollup は "the join query will be built according to the standard rules of cubes joining"。
- **SCD / as-of / 有効期間についての宣言は Cube のドキュメントに見つからなかった。** 非等値 join を含む関係が pre-aggregation 化できるかについての明示的な記述も見つからなかった。

| 観点 | Cube |
|---|---|
| (a) | **宣言側**（`joins[].sql`）。時点を問い側から指定する仕組みは無い |
| (b) | `primary_key` を必須にして「行の多重化」を扱うとするが、有効期間の重複検知の記述は無い |
| (c) | すべて `LEFT JOIN`。rolling window では範囲条件のみの join を生成する |

---

### 4. Looker（LookML）

**`sql_on`**（[sql_on | Looker](https://docs.cloud.google.com/looker/docs/reference/param-explore-join-sql-on) / [Working with joins in LookML](https://docs.cloud.google.com/looker/docs/working-with-joins)）

- `sql_on` は生成 SQL の ON 句そのもの。単純な等値以外も書ける。ドキュメント掲載の例（逐語）:
  - `sql_on: ${order.customer_id} = ${customer.id} ;;`
  - `sql_on: ${order_items.order_id} = ${orders.id} AND ${orders.id} > 1000` ─ "you may want to join only orders with `id` greater than 1000"
  - conditional joins: `sql_on: ${order.customer_id} = ${customer.id} AND {% condition customer.creation_date_filter %} customer.created_at {% endcondition %} ;;` ─ **問い側のフィルタ値を ON 句に流し込む**仕組み（時点を問い側から与える手段として使える）
- `sql_on` / `sql_foreign_key` / `foreign_key` は同一 join 内で併用できない。
- `relationship` は join 条件とは独立のパラメータで `one_to_one` / `many_to_one` / `one_to_many` / `many_to_many`。
- fan-out は **symmetric aggregates** で集計の正しさを保つ。前提は "To have measures (aggregations) come through joins, you must define primary keys in all views that are involved in the join."。symmetric aggregates の対応は dialect によって異なる。
- **SCD 用の専用宣言は無い。** 期間条件を `sql_on` に直書きするのが定石（[Multitable SCD2 Joins](https://infinitelambda.com/multitable-scd2-joins/) は「timeline join → validity period 再計算 → 重複排除」の 3 段構成を推奨。二次情報）。

| 観点 | Looker |
|---|---|
| (a) | **宣言側**（`sql_on`）が基本。ただし conditional joins で問い側のフィルタ値を ON 句に注入できる |
| (b) | 重複期間の検知は無い。`relationship` の宣言と実データの食い違いを検証する記述も無い。symmetric aggregates は measure の二重計上を防ぐが、次元値が複数行に分裂すること自体は防がない（後半は推論） |
| (c) | 宣言した ON 句がそのまま JOIN に落ちる |

---

### 5. Malloy

（[Joins | Malloy Documentation](https://docs.malloydata.dev/documentation/language/join) / [Troubleshooting](https://docs.malloydata.dev/documentation/user_guides/troubleshooting)）

- 構文（逐語）:
  ```
  join_one: source name [is source] on boolean expression
  join_one: source name [is source] with foreign key expression
  join_many: source name [is source] on boolean expression
  join_cross: source name [is source] [on boolean expression]
  ```
- `on` は「boolean expression」と規定されているので、不等号を含む条件も書けるはず。ただし**ドキュメントの例はすべて等値だった**。不等号・期間結合の例や明示的な許可の記述は見つからなかった（「書ける」は仕様文からの推論）。
- "Malloy's joins are left outer joins by default."
- `join_one` の一意性は**検証しない**。"If a `join_one` isn't actually one-to-one, your dataset explodes silently." / 診断は利用者の手作業: "If `joined_count > source_count` for a `join_one`, your join key isn't unique."
- 一方で集約は join graph 上の locality を解析して計算されるため、fan / chasm trap による集計の壊れは避けられる: "Aggregate calculations navigate the graph to deduce the locality of computation, so they are always computed correctly regardless of join pattern"。
- **時間結合（as-of / SCD）の専用構文は見つからなかった。**

| 観点 | Malloy |
|---|---|
| (a) | **宣言側**（`on` の boolean 式）。時点を問い側から与える仕組みは見つからなかった |
| (b) | `join_one` の一意性を検証しない（"explodes silently"）。ただし集約の正しさは graph 解析で守る |
| (c) | 既定で `LEFT JOIN` |

---

### 6. warehouse の `ASOF JOIN`

#### Snowflake（[ASOF JOIN | Snowflake Documentation](https://docs.snowflake.com/en/sql-reference/constructs/asof-join)）

```sql
FROM <left_table> ASOF JOIN <right_table>
  MATCH_CONDITION ( <left_table.timecol> <comparison_operator> <right_table.timecol> )
  [ ON <table.col> = <table.col> [ AND ... ] | USING ( <column_list> ) ]
```

- `MATCH_CONDITION` の演算子は `>=` / `<=` / `>` / `<` のみ。`=` は不可。**`MATCH_CONDITION` はちょうど 1 つ**。
- 対応型: `DATE` / `TIME` / `DATETIME` / `TIMESTAMP` / `TIMESTAMP_LTZ` / `TIMESTAMP_NTZ` / `TIMESTAMP_TZ` と互換の `NUMBER`。
- `ON` は**等値条件のみ**。`OR` 不可、`AND` 可。各条件は 1 つのテーブルのみを参照すること。
- **tie は非決定的**: 同じタイムスタンプ値の行が複数適合した場合、いずれかの行が返り、同じクエリを複数回実行すると異なる結果になりうる。
- 一致が無ければ右表の列は null padding。
- 制限: `LATERAL` テーブル関数 / `LATERAL` インラインビューとの結合では使えない。再帰 CTE の自己参照では使えない。
- GA 告知（[Snowflake blog](https://www.snowflake.com/en/blog/time-series-analytics-asof-join-generally-available/)）は、`ASOF JOIN` が無い場合の従来手法を "complex workarounds involving multiple subqueries, window functions, range joins, etc." と述べている。`LEFT OUTER JOIN` 回避策比で 12〜16 倍速いとしている。

#### DuckDB（[AsOf Join – DuckDB](https://duckdb.org/docs/current/guides/sql_features/asof_join)）

- `ON` 句形式: `ASOF JOIN prices p ON h.ticker = p.ticker AND h.when >= p.when`。`ASOF LEFT JOIN` も可。
- 順序列に**不等号がちょうど 1 つ**必要。不等号は任意（`>=` / `>` / `<=` / `<`）で任意の型に使えるが、最も一般的なのは時間型に対する `>=`。**他の条件は等値（または `NOT DISTINCT`）でなければならない**。
- `USING` 形式は、リストの**最後の列が不等号**になり、その不等号は `>=` に固定される。
- `SELECT *` と `USING` を併用すると左（probe）側の列値が返るので、右側の時刻を取りたいなら列を明示すること。
- **右側から最大 1 行**: "Because AsOf produces at most one match from the right hand side"（[DuckDB blog 2023-09-15](https://duckdb.org/2023/09/15/asof-joins-fuzzy-temporal-lookups)）。
- 同 blog は等価な書き換えを 2 つ示す。
  1. `LEAD()` で有効期間を作って範囲条件 join する「state join」
  2. 不等式 join（IEJoin）

  ベンチマーク結果は次の通り。

  | 方式 | 実行時間 |
  |---|---|
  | AsOf | 0.425s |
  | IEJoin | 3.522s |
  | State Join | 192.460s |

- **tie は非決定的**という再現報告がある（[issue #25536](https://github.com/duckdb/duckdb/issues/25536)）。同じ静的テーブルに対する `sum()` が実行ごとに `502097880` / `473037880` / `565717880` と変わる。`SET threads = 1` で安定する。tie 行の選ばれ方は経路によって異なる。

  | 経路 | 選ばれる tie 行 |
  |---|---|
  | `SET asof_loop_join_threshold = 0`（nested loop 経路） | 最初の tie 行 |
  | 通常の `ASOF_JOIN` 経路 | 最後の tie 行（傾向） |

#### ClickHouse（[JOIN - ClickHouse Documentation](https://clickhouse.com/docs/sql-reference/statements/select/join)）

- `SELECT ... FROM table_1 ASOF LEFT JOIN table_2 ON equi_cond AND closest_match_cond`
- `USING` 形式: `USING (equi_column1, ... equi_columnN, asof_column)`（最後が asof 列）
- "Conditions supported for the closest match: `>`, `>=`, `<`, `<=`."
- "You can use any number of equality conditions and exactly one closest match condition."
- asof 列は順序列である必要があり、型は `Int` / `UInt` / `Float` / `Date` / `DateTime` / `Decimal`。`hash` アルゴリズムでは asof 列が `JOIN` 句の唯一の列であってはならない。
- `ASOF JOIN` は `hash` と `full_sorting_merge` アルゴリズムのみ対応。`Join` テーブルエンジンでは非対応。

#### Databricks

- SQL の [JOIN リファレンス](https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-syntax-qry-select-join)（2026-09-11 更新）が定める `join_type` は `[INNER]` / `LEFT [OUTER]` / `[LEFT] SEMI` / `RIGHT [OUTER]` / `FULL [OUTER]` / `[LEFT] ANTI` / `CROSS` と `NATURAL` のみ。**`ASOF JOIN` の記述は無い**（AWS 版の同ページも同じ）。`ON boolean_expression` なので不等号は書ける。
- 一方で [`AS_OF_JOIN` エラークラス](https://docs.databricks.com/aws/en/error-messages/as-of-join-error-class)（SQLSTATE 42604, "Invalid as-of join"）が存在する。サブクラスは `TOLERANCE_IS_NON_NEGATIVE` / `TOLERANCE_IS_UNFOLDABLE` / `UNSUPPORTED_DIRECTION` / `UNSUPPORTED_MATCH_CONDITION_OPERAND`（"MATCH_CONDITION operands ... require multi-column sort-merge ASOF join execution" は未対応）。**内部に as-of join の実装と `MATCH_CONDITION` の概念はあるが、SQL 表層の公開構文としては文書化を確認できなかった。**
- Spark 側の実装は `RewriteAsOfJoin` 最適化規則が `AsOfJoin` 論理ノードを Join + Aggregate に書き換えるもので、専用の物理演算子は無く `MIN_BY` を使った相関スカラサブクエリに落ちる（[waitingforcode](https://www.waitingforcode.com/apache-spark-sql/asof-join-apache-spark-sql/read)、二次情報 / [SPARK-22947](https://issues.apache.org/jira/browse/spark-22947)）。
- Feature Store の [point-in-time feature join](https://docs.databricks.com/aws/en/machine-learning/feature-store/time-series) は主キー + タイムスタンプキーで as-of join を行う、と文書化されている（SQL 構文ではなく API）。

#### BigQuery

- 公式の [Work with time series data](https://docs.cloud.google.com/bigquery/docs/working-with-time-series) は、時系列の結合手段として `ASOF JOIN` ではなく次の 2 つを案内している:
  - **窓結合**: `TIMESTAMP_BUCKET(t1.ts, INTERVAL 15 SECOND) = TIMESTAMP_BUCKET(t2.ts, INTERVAL 15 SECOND)`
  - **範囲結合**: `LEAD()` で有効期間を作り `RANGE` 型にして `RANGE_CONTAINS` で包含判定
    ```sql
    RANGE(ts, LEAD(ts) OVER (PARTITION BY sensor_id ORDER BY ts ASC))
    ...
    RANGE_CONTAINS(t2.ts_range, t1.ts) AND t1.sensor_id = t2.sensor_id
    ```
- `RANGE` 型は「行の temporal validity を開始・終了時刻で表す」ものと説明されており、**SCD2 の有効期間そのものに対応する第一級の型**が BigQuery にはある。
- `ASOF JOIN` 構文の有無は、query-syntax ページの一次取得に失敗したため**直接確認できていない**。ただし時系列専用ドキュメントが上記の回避策を案内していることから、無いと判断した（推論）。

#### PostgreSQL

- [SELECT のドキュメント](https://www.postgresql.org/docs/current/sql-select.html)の `join_type` は `[INNER]` / `LEFT [OUTER]` / `RIGHT [OUTER]` / `FULL [OUTER]` のみで、**`ASOF` という語は現れない**。
- pgsql-hackers に [[RFC] ASOF Join](https://www.postgresql.org/message-id/CALzhyqwuVz0FJZ-oCYQ9d%2ByrPrbF5a9HDyAjxuSUdgq8n7nshQ%40mail.gmail.com)（2021-11-18）があり、提案段階。同メールが等価な代替を示している（逐語）:
  ```sql
  SELECT bids.ts timebid, bid, ask
  FROM bids,
  LATERAL (select * from asks
  WHERE asks.instrument = bids.instrument AND asks.ts <= bids.ts
  ORDER BY ts DESC LIMIT 1) t;
  ```
- `LATERAL` は "allows the sub-`SELECT` to refer to columns of `FROM` items that appear before it in the `FROM` list"。`DISTINCT ON` も代替として使われる。

#### その他（参考）

- **Trino**: 未サポート。[issue #21759](https://github.com/trinodb/trino/issues/21759)（2024-04-30）が open している。実装 PR が 2025-12 に提出されたとの報がある（二次情報）。
- **Apache Doris**: 4.x に [ASOF JOIN](https://doris.apache.org/docs/4.x/query-data/asof-join/) がある。
- **Apache DataFusion**: SQL 構文の [PR #23830](https://github.com/apache/datafusion/pull/23830) が進行中（二次情報）。
- Amazon Redshift の対応は調べていない。

---

## ASOF JOIN の dialect 対応表

| dialect | `ASOF JOIN` | 構文 | 不等号 | 等値条件 | tie（同値複数一致） | 出典 |
|---|---|---|---|---|---|---|
| Snowflake | あり（GA） | `ASOF JOIN t MATCH_CONDITION (l.c <op> r.c) [ON ... \| USING (...)]` | `>=` `<=` `>` `<`（`=` 不可、ちょうど 1 つ） | `ON` は等値のみ・`OR` 不可 | **非決定的**（明文）。実行ごとに結果が変わりうる | [docs](https://docs.snowflake.com/en/sql-reference/constructs/asof-join) |
| DuckDB | あり | `ASOF [LEFT] JOIN t ON <equalities> AND <one inequality>` / `USING (k..., ts)` | 任意の不等号 1 つ（`USING` 形式は `>=` 固定・最後の列） | 他は等値または `NOT DISTINCT` | **非決定的**（再現報告 #25536。`threads=1` で安定、経路により first/last が変わる） | [docs](https://duckdb.org/docs/current/guides/sql_features/asof_join), [blog](https://duckdb.org/2023/09/15/asof-joins-fuzzy-temporal-lookups), [#25536](https://github.com/duckdb/duckdb/issues/25536) |
| ClickHouse | あり | `ASOF [LEFT] JOIN t ON equi_cond AND closest_match_cond` / `USING (k..., ts)` | `>` `>=` `<` `<=`（ちょうど 1 つ） | 等値は任意個 | ドキュメントに記述なし | [docs](https://clickhouse.com/docs/sql-reference/statements/select/join) |
| Databricks / Spark SQL | **SQL 表層では確認できず** | `join_type` に `ASOF` は無い。`AS_OF_JOIN` エラークラスと `MATCH_CONDITION` / `tolerance` の概念は存在 | ─ | ─ | ─ | [JOIN](https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-syntax-qry-select-join), [AS_OF_JOIN](https://docs.databricks.com/aws/en/error-messages/as-of-join-error-class) |
| BigQuery | なし（推論） | 代替は `TIMESTAMP_BUCKET` 窓結合 / `RANGE` + `RANGE_CONTAINS` | ─ | ─ | ─ | [time series](https://docs.cloud.google.com/bigquery/docs/working-with-time-series) |
| PostgreSQL | なし | 代替は `LATERAL (... ORDER BY ts DESC LIMIT 1)` / `DISTINCT ON` | ─ | ─ | `LIMIT 1` が 1 行を選ぶ（どの行かは `ORDER BY` が完全でなければ不定） | [SELECT](https://www.postgresql.org/docs/current/sql-select.html), [RFC](https://www.postgresql.org/message-id/CALzhyqwuVz0FJZ-oCYQ9d%2ByrPrbF5a9HDyAjxuSUdgq8n7nshQ%40mail.gmail.com) |
| Trino | なし（開発中） | ─ | ─ | ─ | ─ | [#21759](https://github.com/trinodb/trino/issues/21759) |
| Apache Doris 4.x | あり | ─（詳細未調査） | ─ | ─ | ─ | [docs](https://doris.apache.org/docs/4.x/query-data/asof-join/) |

**構文の共通形**: どの実装も「任意個の等値条件 + **ちょうど 1 つ**の不等号（順序列）」であり、pickset-cdp の SCD 例のように **`gte` と `lt` の 2 本を並べる形は `ASOF JOIN` に直接は写らない**。`ASOF JOIN` では `VALID_TO` 側の条件が不要になる（最近傍が 1 行に決まるため）。

---

## この仕様への示唆

### 1. `on` に非等値を書く現行方式は妥当。ただし「(A) 型を選んだ」という自覚が必要

- Looker / Cube / Malloy はいずれも ON 句に任意条件を書かせる型で、SCD の期間結合はそこに直書きする。pickset-cdp の `on` は**それを `{from, op, to}` の構造化リストに制限した**もので、先行事例の主流から外れていない。むしろ「左右は必ず列」「リテラルも式も書けない」という制約により、Looker の生 SQL より検査可能性が高い。
- Ossie 本体は等値のみで、非等値は discussion #4 で未決。`custom_extensions` に逃がす暫定指針が示されている段階なので、pickset が `on` を第一級にしたことは**上流に先行した拡張**として扱えばよい。`semantic-model.md` の差分表の記述で足りている。
- 一方で、(B) 型（MetricFlow）を採らなかったことの帰結を意識すべき。(B) の利点は 2 つあり、どちらも pickset は自前で背負うことになる。
  1. **時点が問い側から来る**ので、同じ SCD データセットを「レンタル日時点」でも「今日時点」でも解決できる。(A) 型では関係を 2 本（＝データセットを 2 つ）宣言するしかない。`semantic-model.md` には「テーブルが population への関わり方を複数もつなら、その数だけデータセットを宣言する」という不変条件が既にある。この不変条件と整合するので、関係を 2 本宣言することは破綻ではない。**ただし「時点の選択は関係の宣言が固定する」ことを spec 本文に 1 行で明示すべき**。「同じ履歴表を別の時点で見たい」という要望は必ず出る。その答えは「データセットをもう 1 つ宣言する」になる。
  2. **`valid_from` / `valid_to` を engine が識別できれば**、重複検知・境界規約（`NULL` 扱い、半開区間）を engine が一括で定義できる。pickset の `on` は「ただの不等号 2 本」なので、engine から見て SCD かどうかが分からない。下記 2 に直結する。

### 2. 重複期間は「検知しない」が先行事例の全会一致。ただし pickset は "silently" で済まない立場にある

- 事実として、重複期間を検知する先行事例は 1 つも見つからなかった。

| 実装 | 対応 |
|---|---|
| MetricFlow | 要件として書くだけ |
| Malloy | "explodes silently" |
| Looker / Cube | 言及なし |
| `ASOF JOIN` | 非決定的に 1 行返す |

- しかし pickset-cdp の出力は**セグメントの母集団（`population_key` の重複なし集合）**であって、集計値ではない。fan-out しても最終出力は `DISTINCT` 相当で吸収される。したがって**属性到達の述語では重複期間が結果を壊さない**（「いずれかのバージョンが条件を満たす」という `EXISTS` 意味論になる）。壊れるのは**集約サブセグメント**である。メトリックが重複期間の分だけ二重計上される。
- したがって推奨は次の 3 つ。
  - **既定は検知しない**（先行事例に従い、`on` は宣言どおり AND で並べるだけ）。
  - ただし `sql-generation.md` に**「`on` が 1 行に定まらない場合の結果は宣言者の責任」と明文で書く**。MetricFlow の "must cover a non-overlapping period" に相当する 1 行。Malloy の "silently" を仕様の穴として繰り返さないため。
  - **意味論の違いを明文化する**: 属性到達では重複期間は `EXISTS`（or 的）に効き、集約では二重計上になる。この非対称は T1 の「JOIN の種別（`INNER` / `LEFT`）」の議論と同じ場所に置くべき。
- 検査を足すなら Validation ではなく**実行時の任意診断**（`SELECT` で重複を数える別クエリ）に寄せる。semantic model の静的検査では原理的に検知できない（データ依存）。

### 3. 正規形は**範囲条件 JOIN**。`ASOF JOIN` は正規形にしない

理由は次の 4 つで、いずれも事実に基づく。

1. **可用性が足りない**。BigQuery / PostgreSQL / Trino に無い。T6 の dialect 候補のうち DuckDB と Snowflake にはある。しかし ANSI には無い。BigQuery を候補に残すなら、`ASOF JOIN` は書けない。
2. **宣言を写せない**。`ASOF JOIN` は「等値 n 個 + 不等号 1 個」しか受けない。pickset の SCD 例は不等号 2 個（`gte VALID_FROM`, `lt VALID_TO`）を使う。`ASOF JOIN` に落とすには、どちらの不等号が最近傍条件でどちらが窓の上限かを engine が判別する必要がある。さらに上限側を捨てる（または `WHERE` に移す）変換も必要になる。`on` は SCD であることを宣言していないので、この判別は**できない**。
3. **意味が変わる**。範囲条件 JOIN は「区間に入る全バージョン」を返す。`ASOF JOIN` は「直前の 1 行」を返す。有効期間に穴がある（`VALID_TO` の後に次の `VALID_FROM` が来ない）データでは、範囲条件 JOIN は 0 行を返す。`ASOF JOIN` は古いバージョンを拾う。**正規形を `ASOF JOIN` にすると、宣言に書いた `lt VALID_TO` が無視されることになる**。
4. **tie が非決定的**。Snowflake は明文で確認できる。DuckDB には再現報告がある。golden 比較（T15）で期待 SQL を固定する方針と、非決定的な演算子は相性が悪い。
   - 逆に言えば、`ASOF JOIN` の「最大 1 行」保証は**重複期間の fan-out を構造的に消す**唯一の手段でもある。これは魅力的に見える。しかし非決定的にどれか 1 行を選ぶことで消しているだけである。宣言の誤りを黙って隠すことになるため、pickset が採るべき解ではない。
- よって正規形は `LEFT JOIN`（または `INNER JOIN` ─ T1 の決定）に `on` をそのまま AND で並べた形とする。MetricFlow の生成 SQL と同型になる。`ASOF JOIN` は T14（最適化の射程）で「特定 dialect での最適化として将来検討しうるが、正規形ではない」と位置づける。
- **`VALID_TO` の `NULL` 扱いは spec で決める必要がある**。MetricFlow は `(a.metric_time < b.valid_to or b.valid_to is null)` を生成する。dbt snapshot は `dbt_valid_to_current` 設定で番兵値（`9999-12-31`）を選べるようにしている。pickset の `on` は列対列の比較しか書けない。したがって `NULL` を `OR IS NULL` に展開する規則は、**engine が持つか、番兵値を使うよう宣言者に要求するか**の二択になる。後者（番兵値を要求する）は `semantic-model.md` の「複合キーはサロゲートキーを事前生成せよ」「計算列は view で作れ」という既存の逃がし方と一貫する。T12（`op` → SQL 写像と 3VL）で決めるべき論点。

---

## 分からなかったこと

- **BigQuery に `ASOF JOIN` 構文が無いことの一次確認**。`query-syntax` ページの取得に 2 回失敗した。`join_type` の一覧を直接読めなかった。時系列専用ドキュメントが窓結合と `RANGE_CONTAINS` を案内していることからの推論に留まる。
- **Databricks SQL の `ASOF JOIN` 構文の有無**。`AS_OF_JOIN` エラークラスと `MATCH_CONDITION` / `tolerance` / `UNSUPPORTED_DIRECTION` は公式ドキュメントにあるのに、`JOIN` 構文リファレンス（AWS / Azure 両方、2026-09 更新）には現れない。非公開プレビューか、DataFrame API 専用か、`merge_asof` 等からのみ到達する内部ノードなのかを判別できなかった。
- **Cube / Malloy で非等値 join が正式にサポートされているか**。どちらも「生の SQL」「boolean 式」と規定されているので書けるはずだが、ドキュメントに明示的な許可も期間結合の例も無い。Cube については issue #11770 で engine が範囲条件 join を生成している証拠を得た。しかし利用者が `joins[].sql` に不等号を書いた場合の扱い（pre-aggregation との整合、`primary_key` 前提の row multiplication 処理）は確認できなかった。
- **MetricFlow が有効期間の重複を実際に検知するか**。ドキュメントは "must not overlap" を要件として書くだけである。`dbt parse` / `mf validate-configs` が検査するかは確認できなかった（データ依存なので静的には検査できないはずだが、明文の確認が取れていない）。
- **ClickHouse の `ASOF JOIN` における tie の扱い**。公式ドキュメントに記述が無かった。
- **Looker の symmetric aggregates が SCD の重複期間で何をするか**。次元値が複数行に分裂する場合の挙動（measure は守られるが行が増えるのか）を明示した一次情報を見つけられなかった。
- **Ossie discussion #24 / #50 / #11 の中身**。ROADMAP 経由でタイトルのみ確認。#4 だけ読んだ。関係の意味論が最終的にどこに着地しそうかは分からない。
- **Amazon Redshift の `ASOF JOIN` 対応**。調べていない。
