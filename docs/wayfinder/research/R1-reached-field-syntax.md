# R1 到達列の参照構文の先行事例

- チケット: [R1 到達列の参照構文の先行事例を調べる](../tickets/R1-prior-art-reached-field-syntax.md)
- 調査日: 2026-09-22
- 一次情報のみを根拠とし、推測は「推測」と明記する。

## 要約

- Apache Ossie には、述語から到達列を参照する構文が存在しない。Ossie の core spec には filter / predicate / segment の概念そのものが無く、これらは ROADMAP の将来項目になっている。クロスデータセット参照は、metric の**集約式の中の `dataset.field`（2 部・平坦）だけ**である。式言語仕様は識別子を `FieldExpr: Field | Field '.' Field` と 2 部に明示的に限っており、path 表現も `via` 相当も無い。
- したがって pickset-cdp の到達列参照は、必然的に「Ossie に無い拡張」になる。ただし、Ossie が縛るのは**参照トークンの形（`dataset.field` の 2 部ドット）**であり、そこに揃えることは可能である。
- 記法は 2 系統に割れる。ひとつは平坦な 2 部参照で、Ossie の metric 式や Looker の `${view.field}` がこれに当たる。もうひとつは経路を明示する path で、Cube views の `join_path: a.b.c`、Malloy の `a.b.c`、MetricFlow の `entity__dimension` がこれに当たる。前者は経路が一意であることを前提にし、後者は経路を参照側に書かせる。
- 曖昧性解決の方式は 2 通りある。ひとつは事前固定で、Looker explore の `from:` 別名や Cube views の `join_path` がこれに当たる。もうひとつは検証時エラーで、MetricFlow の ambiguous path 検査と 2 ホップ上限がこれに当たる。**黙って最短経路を選ぶのは Cube の Dijkstra だけ**であり、そのため diamond 構造では views が必要になる。
- 1:N 方向の到達をそのまま許す製品は無い。MetricFlow は fan-out を禁止し、Cube は `sub_query: true` と集約を要求する。Looker と Malloy は symmetric aggregate で補正し、Hightouch は「N 件以上」の件数述語を強制する。**述語の到達を N:1 に限り、1:N は集約サブセグメントに寄せる**という現行の pickset 構造は、先行事例に広く支持される。

---

## 製品ごとの調査結果

### 1. Apache Ossie (incubating) — `main`（0.2.x 系）

出典:
- <https://github.com/apache/ossie/blob/main/core-spec/spec.md>
- <https://github.com/apache/ossie/blob/main/core-spec/expression_language.md>
- <https://github.com/apache/ossie/blob/main/core-spec/ossie-schema.json>
- <https://github.com/apache/ossie/blob/main/examples/tpcds_semantic_model.yaml>
- <https://github.com/apache/ossie/blob/main/ROADMAP.md>
- <https://github.com/apache/ossie/discussions/4>, <https://github.com/apache/ossie/discussions/5>, <https://github.com/apache/ossie/discussions/24>

**relationships の宣言**（spec.md `## Relationships`）:

```yaml
- name: orders_to_customers
  from: orders
  to: customers
  from_columns: [customer_id]
  to_columns: [id]
```

| Field | 説明（spec.md の原文訳） |
|---|---|
| `from` | 関係の**多側**の論理データセット |
| `to` | 関係の**一側**の論理データセット |
| `from_columns` | `from` 側の列名の配列（外部キー列） |
| `to_columns` | `to` 側の列名の配列（主キーまたは一意キー列） |

- 「Relationships define how logical datasets are connected through **foreign key constraints**. They support both simple and composite keys.」
- 複合キーは、配列の順序対応で表す。
- 結合は等値結合のみである（`op` 相当のプロパティが無い）。

**(a) 記法**

クロスデータセット列参照の形は、metric の集約式の中の `dataset.field` だけである。

```yaml
# spec.md "Cross-Dataset Metric"
- name: avg_orders
  expression:
    dialects:
      - dialect: ANSI_SQL
        expression: SUM(orders.amount) / COUNT(DISTINCT customers.id)
```

式言語仕様が識別子の文法を明示している（expression_language.md「Namespacing and Identifier Resolution」）:

```
Field: <SQL Identifier>
FieldExpr: Field | Field '.' Field
```

> 「Identifiers will be able to be multi-part and the parts will be separated by the '.' characters, E.g. `dataset.field` This matches SQL conventions.」

つまり、識別子は 2 部のドット記法のみである。path 配列も、関係名で `via` する形も、二重アンダースコアも無い。`relationships[].name` は宣言されるが、式から名指しする用途が一切無い。tpcds の例でも、関係名は `ai_context.synonyms` を紐づけるためのラベルとしてしか使われていない。

**(b) 曖昧性解決**

規定が無い。expression_language.md は、名前空間の詳細を「covered in the semantics document」として外部の Google Doc（`Ossie Discussion Point: Core Analytic Abstractions`）に委ねている。この文書はリポジトリ内には存在しない。discussion #24「Relationship Semantics」では、次の問いが立てられている。

> 「Are there any restrictions on the graph of relationships? (E.g. Are undirected cycles allowed?)」
> 「Is aligning on some actual query semantics for relationships a goal or non-goal?」

この問いは未回答のままである。ROADMAP も「Ambiguity in how entities, joins, and grain are represented limits interoperability.」として、この欠落を認めている。

**(c) N:1 に限るか**

`from` は多側、`to` は一側と定義されており、関係そのものは常に N:1 である。リポジトリ紹介文にも「Relationships are always many-to-one (from the referencing dataset to the referenced dataset)」とある。ただし、式が関係をどちら向きに辿るか、1:N 方向に辿ったときに集約を要求するかは規定が無い。ROADMAP には将来項目として「Make Relationship Cardinality Explicit」（discussion #50）が挙がっている。これは、現状の cardinality が `from`/`to` の慣習以上には明示されていないことを示唆する。

**(d) 事前宣言の要否**

`relationships[]` の宣言は必要である。ただし、Looker の explore に相当する「クエリごとの結合スコープ」は無い。metric は semantic model レベルに置かれ、複数データセットに跨がれる（spec.md: 「Metrics are defined at the semantic model level and can span multiple datasets.」）。metric に、dataset に紐づく `dataset:` フィールドは無い。

**(e) 生成 SQL の JOIN 導出**

規定していない。expression_language.md の「Not Supported in Expressions」表には、次のようにある。

| Construct | Reason |
|---|---|
| `SELECT` / `FROM` / `JOIN` | Handled by semantic layer |
| `GROUP BY` | Controlled by grain specification |
| `WHERE` | **Use filter property instead** |
| Subqueries | Use field references instead, or **EXISTS_IN()** for filtering based on a subquery. |

ただし、`filter` プロパティも `EXISTS_IN()` も、リポジトリのどこにも定義が無い。`core-spec/spec.md` と `ossie-schema.json` を grep しても、`filter` / `exists` のキーは存在しない。JOIN 導出は、converter（各ベンダ）側の責務になっている。

**Ossie における「述語」の現状（この調査の最重要点）**

- core spec に filter / predicate / segment の構造が一切無い。
- ROADMAP「Phase: Semantic Expressiveness」に「The current model lacks sufficient support for metrics at different grains, **filters**, aggregation semantics, and relationships between metrics.」とあり、成果物として「Reusable semantic filter definitions」が挙がっている。
- ROADMAP の後段に「**Audience / segment definitions as first-class constructs**」が将来項目として明記されている（geospatial / time-series と並ぶ）。
- discussion #5「Semantic Filters」の提案は、`column, operator, values` を semantic-model / dataset スコープに置く最小構成である。クロスデータセット参照は、この提案に含まれない。参加者は「One challenge for portability is defining how these filters flow throughout（データセット間をどう伝播するか）」と、cardinality 依存の難所を指摘している。この論点は未解決のままである。
- discussion #4「Complex Relationship Definitions」は、現行が「limited to equi joins between columns」であることを問題視している。range join、ASOF join、SCD-2 の有効日ウィンドウ、結合への filter 付与を将来課題としている。**pickset-cdp の `relationships[].on`（非等値可）は、この未解決課題を先に埋めた拡張に当たる。**

---

### 2. Cube

出典:
- <https://docs.cube.dev/reference/data-modeling/joins>
- <https://docs.cube.dev/docs/data-modeling/joins>
- <https://docs.cube.dev/reference/data-modeling/view>
- <https://docs.cube.dev/reference/data-modeling/dimensions>
- <https://docs.cube.dev/docs/data-modeling/measures>

**(a) 記法**

joins は cube ごとに宣言する。

```yaml
joins:
  - name: target_cube
    relationship: one_to_one || one_to_many || many_to_one
    sql: SQL ON clause
```

参照は波括弧テンプレートで書く。`{CUBE}` は宣言側の cube を指し、`{other_cube.member}` は結合先の member を指す。

```
{CUBE}.customer_id = {customers.id}
```

> 「It allows you to specify columns' names in cubes without any ambiguity.」

member 側でも同じ形でクロス cube 参照ができる（calculated member / proxy dimension）:

```yaml
measures:
  - name: purchases_to_users_ratio
    sql: "1.0 * {orders.purchases} / NULLIF({CUBE.count}, 0)"
```

> 「Cube generates the necessary joins automatically.」

さらに、view では経路を明示する `join_path`（ドット連結の cube 名列）がある。

```yaml
views:
  - name: orders
    cubes:
      - join_path: base_orders
        includes: [status, created_date]
      - join_path: base_orders.users
        includes: "*"
      - join_path: base_orders.line_items.products
        includes: [name]
```

つまり、Cube は 2 部参照（`{cube.member}`）と多段 path（`join_path`）の 2 系統を併用している。

**(b) 曖昧性解決**

- 結合グラフは有向である。「Join graph is directed and `a → b` join is different from `b → a`.」
- 経路探索は Dijkstra による（「Cube automatically takes care of transitive joins」）。クエリの member からルート cube を決める優先順は、measures → dimensions → segments → time dimensions である。
- 経路が複数ある diamond subgraph の場合は曖昧になる。公式の解決策は、view の `join_path` で経路を明示的に固定することである。つまり「自動導出、必要なら事前固定」という 2 段構えになっている。

**(c) N:1 / 1:N**

- `many_to_one` / `one_to_one` / `one_to_many` の 3 種がある。
- すべて `LEFT JOIN` になり、宣言側の cube が左に置かれる。
- 推奨は、fact 側に `many_to_one` を宣言することである。「Define joins on the fact table (e.g., `orders`) pointing toward the dimension table (e.g., `customers`) using `many_to_one`.」
- `one_to_many` には fan-out リスクがあると明記されている。「Cube uses primary keys to avoid fanouts — when rows get duplicated during joins and aggregates are over-counted.」
- 1:N 方向の値を dimension として使うには、`sub_query: true` が必要である。この場合、参照先は measure（集約）でなければならない。

```yaml
dimensions:
  - name: users_count
    sql: "{users.count}"
    type: number
    sub_query: true
```

`propagate_filters_to_sub_query: true` でサブクエリに filter を伝播できる。

**(d) 事前宣言の要否**

joins の宣言は必須である。「This syntax requires the join to be pre-defined.」 view は任意だが、曖昧性解決の単位として機能する。

**(e) JOIN 導出**

`{cube.member}` の参照は、結合グラフ上の有向経路を経て、宣言側を左に置いた `LEFT JOIN` の連鎖に変換される。`join_path` は、その経路を参照側から直接指定する形である。

---

### 3. dbt Semantic Layer / MetricFlow

出典:
- <https://docs.getdbt.com/docs/build/join-logic>
- <https://docs.getdbt.com/docs/build/entities>

**(a) 記法**

記法は二重アンダースコア（dunder）である。

> 「To query dimensions _without_ a multi-hop join involved, you can use the fully qualified dimension name with the syntax entity double underscore (dunder) dimension, like `entity__dimension`.」

例: `user_id__type`。

多段（2 ホップ）については、次のようにある。

> 「For dimensions retrieved by a multi-hop join, you need to additionally provide the entity path as a list」

ただし、ドキュメントの当該箇所の例が崩れており、2 ホップ名の正確な綴りは確定できなかった。本文には `customer__country_country_name` は許され、`customer__country__region_name` は許されないという記述が現れる。しかし、前者のアンダースコア数が本文中で一貫していない。読み取れる設計意図は、entity path を明示列挙することである（推測）。

結合キーは、entity 名の一致で決まる。`relationships` に相当する明示的な結合宣言は無い。semantic model 側で、同名の entity を `primary` / `unique` / `foreign` / `natural` として宣言することが、グラフの辺になる。同じ列に別の役割で複数回到達したい場合は、役割ごとに別の entity 名を宣言する（`ordered_at_entity` / `delivered_at_entity`）。

```yaml
# date_categories 側
entities:
  - name: ordered_at_entity
    type: unique
    expr: date_day
  - name: delivered_at_entity
    type: unique
    expr: date_day
# orders 側
entities:
  - name: ordered_at_entity
    type: foreign
    expr: ordered_at
  - name: delivered_at_entity
    type: foreign
    expr: delivered_at
```

> これにより「the same dimension (`fiscal_year_name`) through different entity paths without ambiguity」が可能になる。

pickset-cdp の「テーブルが population への関わり方を複数もつなら、その数だけデータセットを宣言する」という考え方と同じ思想が、entity 名の多重宣言という形で現れている。

（注: 上記 YAML の `derived_semantics:` ブロックは、取得したページに現れた新しめの記法である。旧来の `semantic_models[].entities` との関係は確認できなかった。構造の要点は entity 名と type であり、そこは変わっていないと読める。）

**(b) 曖昧性解決**

- 曖昧性は検証時エラーで検出される。`explain` クエリによる semantic validation の一項目に「Checking for ambiguous joins or paths in multi-hop joins.」が明記されている。
- ホップ数には上限がある。「MetricFlow can join up to three tables, supporting multi-hop joins with a limit of two hops.」「While direct three-hop paths are limited to prevent confusion from multiple routes to the same data, MetricFlow does allow joining more than three tables if the joins don't exceed two hops to reach a dimension.」

**(c) N:1 / 1:N**

entity type の組み合わせで、許す結合を表で固定している。これにより、fan-out を構造的に禁止している。

| Table A | Table B | Join Type |
|---|---|---|
| Primary | Primary | Left |
| Primary | Unique | Left |
| Primary | Foreign | **不可（Fan-out）** |
| Unique | Primary | Left |
| Unique | Unique | Left |
| Unique | Foreign | **不可（Fan-out）** |
| Foreign | Primary | Left |
| Foreign | Unique | Left |
| Foreign | Foreign | **不可（Fan-out）** |

> 「Fan-out and chasm joins: Blocked/Not allowed to prevent risky data duplication.」

つまり、到達先は必ず primary 側または unique 側でなければならない。これは N:1 方向のみを許すということである。1:N の値が欲しい場合は、metric（集約）を定義するしかない。

**(d) 事前宣言の要否**

entity の宣言が必要である。explore に相当するスコープ単位は無く、グラフは全 semantic model から自動構成される。

**(e) JOIN 導出**

> 「MetricFlow creates a graph using the semantic models as nodes and the join paths as edges to perform joins automatically. MetricFlow chooses the appropriate join type and avoids fan-out or chasm joins with other tables based on the entity types.」

fct → dim は `LEFT JOIN` になり、複数の fct を含むクエリは `FULL OUTER JOIN` になる。

---

### 4. Looker（LookML）

出典:
- <https://docs.cloud.google.com/looker/docs/reference/param-explore-join>

**(a) 記法**

記法は `${view_name.field_name}` である。常に 2 部・平坦で、経路の長さに関わらず形が変わらない。

```lookml
explore: order {
  join: customer {
    from: person
    sql_on: ${order.customer_id} = ${customer.id} ;;
  }
  join: representative {
    from: person
    sql_on: ${order.representative_id} = ${representative.id} ;;
  }
}
```

join の主なパラメータ: `from` / `view_name` / `sql_on` / `sql_table_name` / `sql_where` / `relationship` / `type` / `required_joins` / `fields` / `view_label` / `outer_only` / `foreign_key` / `required_access_grants`。

**(b) 曖昧性解決**

explore 定義時に事前固定する。同じ view に複数経路で到達する場合は、`from:` で別名を付けて 2 回 join し、参照はその別名で行う。

> 「In cases where a single table contains different types of entities, it is possible to join a view to an Explore more than once. To do so you'll need to use the `from` parameter.」

これは、pickset-cdp の「同一物理テーブルを 2 つのデータセットとして宣言し、経路を分ける」という手法と同一である。加えて、`required_joins` によって、あるフィールドを使うとき必ず通す join を強制できる。

**(c) N:1 / 1:N**

`relationship:` には `one_to_one` / `many_to_one`（既定）/ `one_to_many` / `many_to_many` がある。1:N は禁止せず、symmetric aggregates で集約の重複を補正する。dialect が symmetric aggregates を持たない場合は、次のようになる。

> 「If you are not using symmetric aggregates, most measure types are excluded from joined views.」

この場合、持ち込めるのは `COUNT DISTINCT` のみである。回避策として、one-to-many の join を避け、derived table で先に集約することが推奨されている。

**(d) 事前宣言の要否**

explore が必須のスコープ単位である。explore に join されていない view のフィールドは参照できない。

**(e) JOIN 導出**

各 `join` ブロックが 1 個の JOIN に 1:1 で対応する。`sql_on` はそのまま `ON` 句になり、`type:` が JOIN 種別（既定 `left_outer`）になる。自動導出は無く、宣言がそのまま SQL になる。

---

### 5. Malloy

出典:
- <https://docs.malloydata.dev/documentation/language/join>

**(a) 記法**

join 名が名前空間になり、ドットの連鎖が経路そのものを表す。

```malloy
join_one: users on user_id = users.id
join_one: users with user_id          -- 相手の primary_key に対する外部キー結合
join_many: order_items on order_items.id = id
```

参照:

```malloy
group_by: carriers.nickname
aggregate: carriers.carrier_count
group_by: aircraft.aircraft_models.manufacturer   -- 多段 path
```

path の長さに制限はなく、中間の join 名がすべて現れる。Cube の `join_path` と同型だが、参照そのものが path になっている点が違う。

**(b) 曖昧性解決**

そもそも曖昧になり得ない。経路の各要素が join 名であり、同じテーブルへの 2 本目の経路は別の join 名になる（`is` で別名を付ける）。ドキュメントに経路推論の記述が無いのは、推論そのものを行っていないためである。

**(c) N:1 / 1:N**

`join_one:` / `join_many:` / `join_cross:` の 3 種があり、1:N 方向の到達をそのまま許す。

> 「Malloy retains the graph nature and hierarchy of the data relationships」「Aggregate calculations navigate this graph to deduce the locality of computation, so they are always computed correctly regardless of join pattern.」

集約の locality は path で指定する。たとえば `aggregate: order_items.total` なら、`order_items` の粒度で集約される。集約を明示的には要求しないが、評価粒度が path で決まるという設計になっている。

**(d) 事前宣言の要否**

source の中で join を宣言する必要がある。explore に相当するスコープ単位は source そのものである。ネストの深さ制限は無い。

**(e) JOIN 導出**

path は join の連鎖に変換される。symmetric aggregate に相当する補正は、Malloy が自動で入れる。

---

### 6. CDP（Hightouch / Segment / Braze）

#### Hightouch Customer Studio

出典:
- <https://hightouch.com/docs/customer-studio/schema>
- <https://hightouch.com/docs/customer-studio/audience-filters>

**(a) 記法**

記法は GUI のみである。テキストや API の式構文はドキュメントに無い。schema は Git Sync で管理できるが、audience filter の式文法は公開されていない。

audience filter の種別:

| 種別 | 説明（原文訳） |
|---|---|
| Properties | 親モデル上の列 |
| Relations | 親に関連するレコード |
| Events | タイムスタンプ付きの顧客行動 |
| Audiences | 別オーディエンスへの所属 |
| Journeys | journey への参加 |
| Traits | 再利用可能な計算値 |

到達列に相当する経路は 2 つある。

1. Relations フィルタ（1:N 方向）。「Set how many related records must match, then add conditions on the related model's fields.」 UI 上の表示は `has Purchase where amount > 100` の形になる。件数の述語が必ず付く。
2. Merge columns（N:1 方向）。「In a `many:1` relationship, you can merge columns from the `1` side into the `many` side」とあり、マージした列は「read-only copies in the target model and are filterable like native fields」となる。つまり、N:1 到達列を親モデルの疑似列として事前に宣言し、述語からはネイティブ列と同じ扱いで参照させる。

**(b) 曖昧性解決**

同一 2 モデル間に複数の関係を張れるか、張れた場合にどう区別するかは、ドキュメントに記述が無く分からなかった。関係には名前が付く（`has Purchase` の `Purchase`）。UI 上は関係を選択してから条件を書くため、経路は選択操作で固定される。

**(c) N:1 / 1:N**

cardinality は `1:many` / `1:1` / `many:1` / `many:many` を宣言する。1:N 到達には件数述語が強制される。これは集約に相当する。N:1 は merge column として述語に直接持ち込める。

**(d) 事前宣言の要否**

宣言は必要である。「Related filters require a schema relationship to exist first.」 merge columns も、Relationships タブで列を選んで明示的に有効化する許可リスト方式になっている。「Don't merge everything from adjacent models. Keep it to the fields marketers need.」

**(e) JOIN 導出**

JOIN 導出は非公開である。ネストには上限があり、「Nested filtering supports up to three levels from the parent model.」とされる（User → Purchases → Items）。

#### Segment（Twilio Engage）

出典: <https://segment.com/docs/personas/audiences/>, <https://segment.com/docs/unify/Traits/custom-traits>, <https://segment.com/docs/personas/computed-traits/>

関係到達の構文は存在しない。モデルはフラットな profile（traits）と event で構成され、別テーブルへの N:1 到達という概念が無い。他テーブル由来の値は、computed trait として事前計算し、profile の trait に落とす。述語は、その trait を参照する。また「Traits located in the `context.traits` object of a Track event aren't available in the Event Properties section of the Audience Builder. You can only use top-level event properties」とあり、ネスト参照すら許していない。つまり、平坦化を強制している。

#### Braze

出典: <https://www.braze.com/docs/user_guide/audience/segments/segment_with_nested_custom_attributes>, <https://www.braze.com/docs/user_guide/data/activation/custom_data/custom_attributes/array_of_objects>

profile ドキュメントモデルである。関係到達ではなく、nested custom attribute の path をドット記法で書く。配列に入るときは `[]` で始めて `.field` を続ける。path は UI で「plus ボタン → オブジェクトの表現から選択」して挿入し、事前に生成したスキーマで型とパスを検証する。リレーショナルな N:1 到達の構文は無い。逃げ道としては、生 SQL を書く Segment Extensions がある。

---

## 比較表

| 製品 | (a) 記法 | (b) 複数経路 | (c) 1:N 到達 | (d) 事前宣言 | (e) JOIN 導出 |
|---|---|---|---|---|---|
| **Apache Ossie** | `dataset.field`（**2 部固定**、`FieldExpr: Field \| Field '.' Field`）。metric の集約式のみ。**述語の構文自体が無い** | **規定なし**（未解決 discussion #24） | 規定なし（cardinality 明示化は ROADMAP 項目） | `relationships[]` は必要。explore 相当なし | **規定なし**（`JOIN` は「Handled by semantic layer」）。converter 任せ |
| **Cube** | `{cube.member}`（2 部）＋ view の `join_path: a.b.c`（多段 path） | Dijkstra で自動導出。diamond は view の `join_path` で事前固定 | `one_to_many` 可だが fan-out 注意。dimension から 1:N を使うには `sub_query: true`＋**measure（集約）必須** | joins 必須。view は任意 | 有向グラフ経路 → 宣言側を左にした `LEFT JOIN` 連鎖 |
| **MetricFlow** | `entity__dimension`（**二重アンダースコア**）。多段は entity path を列挙 | **検証時エラー**（`explain` で ambiguous path を検査）＋**2 ホップ上限** | **禁止**（Foreign×Foreign 等は fan-out として不可）。到達先は primary/unique のみ | entity 宣言必須。結合は**同名 entity の一致**で自動。explore なし | entity type 表で join 種別決定。fct→dim は `LEFT`、複数 fct は `FULL OUTER` |
| **Looker** | `${view_name.field_name}`（**2 部固定**、経路長に依らず平坦） | **explore 定義時に事前固定**。同一 view は `from:` 別名で複数 join。`required_joins` で強制 | 可。**symmetric aggregates** で補正。非対応 dialect では joined view の measure を除外 | **explore が必須スコープ** | `join` ブロック 1 個 = JOIN 1 個。`sql_on` がそのまま `ON`、`type:` が種別（既定 `left_outer`） |
| **Malloy** | `join.field` / `a.b.c`（**参照そのものが path**、深さ無制限） | **原理的に曖昧なし**（path 要素 = join 名。同一テーブル 2 経路は別 join 名） | `join_many:` で可。集約は path が locality を決め、自動で正しく計算 | source 内の join 宣言が必要 | path → join 連鎖＋symmetric aggregate 補正 |
| **Hightouch** | **GUI のみ**。N:1 は **merge column**（親の疑似列として事前宣言し、以後ネイティブ列と同じ）、1:N は Relations フィルタ（件数述語が必須） | 記述なし（**分からなかった**）。UI で関係を選択して固定 | Relations で可、ただし「N 件以上」の件数述語が強制 | **必要**。関係の宣言＋merge する列の許可リスト | 非公開。ネストは親から **3 階層まで** |
| **Segment** | **存在しない**（フラット profile）。他テーブル値は computed trait に事前計算 | — | — | — | — |
| **Braze** | nested attribute の **path 文字列**（`[].field`）。関係到達ではない | — | — | スキーマ生成でパス検証 | — |

---

## この仕様への示唆

### 大前提: Ossie との差分表に何を書くか

`segment-spec.md` は、Ossie の対象範囲の外にある。Ossie の core spec には filter / predicate / segment が無い。ROADMAP では「Semantic Filters」「Audience / segment definitions as first-class constructs」が将来項目として挙がっている段階である。したがって、次のように整理できる。

- `semantic-model.md` の「Apache Ossie との差分」表に、行を足す必要は無い。到達列参照は segment-spec 側の構文であり、semantic model の宣言形式を変えないなら差分は生じない。
- 一方、Ossie が縛るのは参照トークンの形である。`FieldExpr: Field | Field '.' Field` が 2 部に限られているという事実は、差として効く。pickset-cdp が `dataset.field` の 2 部ドットを選べば「Ossie の式言語と同形」と言える。path 配列や 3 部以上を選べば「Ossie の式言語には無い形」になる。
- なお `semantic-model.md` の `relationships[].on`（非等値可）は、Ossie の discussion #4「Complex Relationship Definitions」で未解決課題として議論中の領域を先に埋めたものである。差分表の既存 1 行はこの意味で正しく、「Ossie 側も同方向に向かっている」と注記できる。

### 案 1: 2 部ドット記法 `field: "<dataset id>.<field name>"`（推奨）

```yaml
{kind: predicate, field: "dim_products.CATEGORY", op: eq, value: DVD}
```

Ossie に同等表現がある。metric 式の `SUM(orders.amount)` / `COUNT(DISTINCT customers.id)` と完全に同形であり、`FieldExpr: Field | Field '.' Field` の文法にも収まる。Looker の `${view.field}` とも同型である。

- pros
  - `semantic-model.md` の Metrics Expression が、既に `<テーブル名>.<field名>` を要求している。そのため、T2 と T4 で名前空間規則を 1 本化できる。「参照トークンは `<dataset>.<field>`、修飾なしは自データセット」という 1 行で、両方を覆える。
  - `field: AGE_GROUP` という既存の書き方は、「修飾を省略した形」として無改造で生き残る（後方互換）。version は `0.0.1` を書き換える運びだが、既存の golden ケースは壊れない。
  - 検査の追加は 3 つで済む。dataset id が実在するか、その dataset に field が実在するか、起点から `from → to` 方向で到達可能か、の 3 つである。
  - 経路が一意であることは、`semantic-model.md` の既存不変条件「各データセットは population への経路をちょうど 1 本だけ持つ」が担保している。この不変条件を検査に昇格させれば、平坦参照でも曖昧性は構造的に発生しない。
- cons
  - 中間 dataset が参照に現れない。そのため、多段（`dim_members → fact_orders → dim_products`）のとき、読んだだけでは経路が分からない。Looker も同じ性質を持つが、実運用で許容されている。
  - 経路が複数あるモデルを書かれた瞬間に壊れる。回避策は、Looker の `from:` 別名と同じ「同一物理テーブルを 2 つの dataset として宣言する」ことである。pickset-cdp は既にこの手法を採用済みである（`fact_service_by_holder` / `fact_service_by_payer` の例）。先行事例の裏付けも強い（Looker の `from:`、MetricFlow の entity 多重宣言、Cube の `base_orders` 分割）。
  - dataset の `id` と `name` は独立に宣言できる。そのため、左側をどちらにするか決めないと壊れる（T4 と共通の論点）。

### 案 2: 構造化参照 `{dataset: <id>, field: <name>}`

```yaml
{kind: predicate, dataset: dim_products, field: CATEGORY, op: eq, value: DVD}
# 右辺も同形
{kind: predicate, field: RETURN_DATE, op: gt,
 value: {kind: field, dataset: fact_orders, name: DUE_DATE}}
```

Ossie に同等表現は無い。Ossie の参照は常に文字列式の中にあり、構造化された参照ノードという概念が無い。

- pros
  - `segment-spec.md` は、既に全ノードを YAML オブジェクトで表している。そのため構文的に一貫する。`{kind: field, name: X}` と対称に、`dataset:` を足すだけで済む。
  - パーサが文字列分割をしない。dataset の `name` に `顧客` のような多バイト文字やドットが入っても壊れない（`semantic-model.md` は `name` の文字種を制限していない）。
  - `value: {kind: field, ...}` 側への拡張が自然にできる。
- cons
  - metric 式（文字列 `SUM(fact_rental_progress.DVD_BLURAY_ITEMS)`）と表現が 2 系統に割れる。同じ「到達列」概念に 2 つの書き方が生じ、T4 の規則と重複する。
  - 冗長である。述語 1 個あたりキーが 1 つ増える。
  - 記法としての先行事例が薄い。近いのは MetricFlow の entity path（ただし文字列）と、Cube の `join_path`（ただし配列でなくドット連結）である。

### 案 3: path / `via` で経路を明示する

```yaml
# path 配列（関係名の列）
{kind: predicate, via: [orders_to_products], field: CATEGORY, op: eq, value: DVD}
# あるいは dataset 名のドット連結（Cube の join_path 型）
{kind: predicate, field: "fact_orders.dim_products.CATEGORY", op: eq, value: DVD}
```

Ossie に同等表現は無い。`FieldExpr` が 2 部に限られているため、3 部以上も `via` も Ossie の式言語から外れる。先行事例は、Cube の view `join_path` と Malloy の chained path である。

- pros
  - 経路が参照に書かれるので、複数経路のモデルをそのまま許せる。「各データセットは population への経路をちょうど 1 本」という不変条件を捨てられ、同一テーブルを複数 dataset として宣言する回避策が不要になる。
  - SCD の期間結合が、どの関係で起動されるかを読んで判断できる。T2 の想定ユースケースは、`SALES_DATE` 時点の商品情報に結合されるべきという、どの関係を使うかが意味を持つケースである。そのため、これは実利がある。
  - Malloy が示すように、経路を書かせると曖昧性解決の規則が不要になる。T1 の「経路が複数あるときどうするか」という論点も消滅する。
- cons
  - 冗長であり、単純な 1 ホップのケースでも経路を書かされる。Cube は `{cube.member}` を主とし、`join_path` を view に限ることでこれを避けている。
  - Ossie からの逸脱が最大になる。`semantic-model.md` の「構造は Ossie にできるだけ揃えている」という宣言と正面から衝突する。
  - T1 の「経路は自動導出か明示指定か」を、「明示指定」側に固定してしまう。決定順序は R1 → T1 → T2 である。そのため、T2 の記法選択が T1 を後追いで拘束する形になり、依存の向きが逆流する。
  - golden ケースの表記が長くなる。

### 推奨

案 1（2 部ドット）を基本とし、経路の一意性を検査に昇格させる。Ossie の式言語と同形であり、T4 の metric 式と名前空間規則を共有できる。Looker という大規模先行事例が、同じ設計で成立している。複数経路は、「同一物理テーブルを複数 dataset として宣言する」という既存手法で逃がす（Looker の `from:` / MetricFlow の entity 多重宣言と同じ）。

将来、複数経路を 1 dataset で扱う要求が出た場合に備えて、拡張点として案 3 の `via`（関係名を名指しする省略可能キー）を予約しておくと低コストである。Cube が `{cube.member}` を主、`join_path` を補助にしているのと同じ、二層構成になる。

---

## 分からなかったこと

1. Ossie の名前空間規則の詳細。`expression_language.md` は「Namespaces define how an identifier is looked up in an expression. They are covered in the semantics document.」と書いている。しかし、その semantics document はリポジトリに存在せず、参照先は Google Docs（`Ossie Discussion Point: Core Analytic Abstractions`）になっている。Ossie が多段到達や複数経路をどう扱う予定なのかは、公開一次情報からは確定できなかった。
2. Ossie の `filter` プロパティと `EXISTS_IN()`。`expression_language.md` の「Not Supported in Expressions」表は両方に言及している。しかし、`core-spec/spec.md` と `core-spec/ossie-schema.json` のどちらにも定義が無い。仕様に先行して書かれた予告と読めるが、確定した形は分からなかった。
3. MetricFlow の 2 ホップ dimension の正確な綴り。`docs.getdbt.com/docs/build/join-logic` の当該記述が崩れており、`entity__entity__dimension` なのか別の形なのかを確定できなかった。「entity path をリストで与える」という説明と、`customer__country__region_name` が許されない例が併記されている。そのため、dunder を 2 段重ねる形ではない可能性がある。
4. Hightouch で、同一 2 モデル間に複数の関係を張った場合の区別。schema ドキュメントに記述が無い。merge column の名前衝突（2 経路から同名列をマージしたとき）の扱いも不明である。
5. Hightouch / Segment の audience 条件のテキスト表現。Hightouch は Git Sync で schema を管理できるが、audience filter 式の文法は公開されていない。GUI のスクリーンショット上の `has Purchase where amount > 100` が、内部 DSL なのか表示用の文言なのかは判別できなかった。
6. Cube の proxy dimension が N:1 方向を要求するかの明文。`{other_cube.member}` を dimension の `sql` から参照できることと、`sub_query: true` が measure 参照専用であることは確認できた。しかし、「N:1 方向なら `sub_query` 不要」という規則を明文で述べた箇所は見つからなかった（例と fan-out 警告からの推論）。
7. Malloy が `join_many` の非集約フィールドを `group_by` に置いたときの扱い。fan-out が起きる形になる。しかし、ドキュメントに明示的な禁止も警告も見つからなかった。
