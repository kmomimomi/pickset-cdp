# セマンティックレイヤー製品（Cube / MetricFlow）のSQL生成アーキテクチャ調査

- 対応チケット: 無し。[P1](../tickets/P1-events-and-commands.md)のイベントストーミングと並行して行った、アーキテクチャ比較の切り口からのアドホック調査
- 調査日: 2026-10-02

## 要約

- Cube・MetricFlowともに、自前の分散SQLエンジンは持たない。最終的なファクトデータのスキャンは裏のDWHへのプッシュダウンで行う。例外はCubeのプリアグリゲーション読み出しで、ここだけは自前の分散OLAPストレージ「Cube Store」が実行する。
- join解決の設計思想が異なる。Cubeは開発者がcube間の`joins`を宣言し、MetricFlowはentityの型（primary/foreign/unique）から結合方向を自動推論する。
- Pickset CDPのたたき台（`segment-spec.md`・`semantic-model.md`・`sql-generation.md`の読み込みからSQL描画まで）と対応づけると、どちらの製品も「モデル定義の読み込みと検査」はビルド時またはコンパイル時に1回だけ行い、「join解決・プラン構築・最適化・SQL描画」はクエリ時に毎回行う、という2フェーズ構成を取る。Pickset CDPのたたき台はCLIの1回実行で全工程が完結する設計のため、この2フェーズの区別がない。
- 識別子の決定的ハッシュ命名（Pickset CDPのたたき台のE9）、エスケープハッチのタグ解析・展開（ETAG1/ETAG2）に直接対応する仕組みは、両製品のどちらにも見つからなかった。

## 調査の背景とスコープ

Pickset CDPのP1チケットでは、処理パイプライン（読み込み→論理プラン作成→最適化→描画）のドメインイベントを、時系列順のたたき台として次のように整理した。

```mermaid
flowchart LR
    E1["セグメント仕様が<br/>読み込まれた"]
    E2["semantic modelが<br/>読み込まれた"]
    E3["semantic modelが<br/>検査された<br/>(単体検査1-13)"]
    E4["セグメント仕様が<br/>検査された<br/>(Stage1: 単体)"]
    E5["セグメント仕様とsemantic modelが<br/>突き合わせ検査された<br/>(Stage2)"]
    ETAG1["エスケープハッチのタグが<br/>解析された<br/>(参照先データセットの特定)"]
    E6["到達グラフが<br/>解決された<br/>(JOIN経路導出)"]
    E7["論理プランが<br/>構築された"]
    E9["識別子が<br/>確定した<br/>(ハッシュ命名)"]
    ETAG2["エスケープハッチのタグが<br/>生成SQL側の別名に<br/>展開された"]
    E8["最適化ルールが<br/>評価された"]
    E10["SQLが<br/>描画された"]

    E1 --> E4
    E2 --> E3
    E3 --> E5
    E4 --> E5
    E5 --> ETAG1
    ETAG1 --> E6
    E6 --> E7
    E7 --> E9
    E9 --> ETAG2
    ETAG2 --> E8
    E8 --> E10
```

このたたき台の各ステップを、既存のセマンティックレイヤー製品ではどのコンポーネントが担っているかを対応づける。対象はオープンソースのCube（Cube Core）とdbt Semantic Layer / MetricFlowの2製品。両製品とも、前段の調査でコンポーネント単位のアーキテクチャをGitHubリポジトリのコードと公式ドキュメントで裏取りしてある。本文書はその調査結果と、たたき台ステップとの対応図をまとめたもの。

## たたき台ステップとの対応：Cube

```mermaid
flowchart TD
    subgraph BUILD["コンパイル時（cube/view定義のロード。1回だけ行う）"]
        C1["Schema Compiler: YamlCompiler.ts / DataSchemaCompiler.ts<br/>対応: E1/E2相当（cube/view定義の読み込み）"]
        C2["Schema Compiler: CubeEvaluator.ts / CubeDictionary.ts<br/>対応: E3/E4/E5相当（定義の評価・検査）<br/>Stage1/Stage2のような検査フェーズの区切りは未検査"]
        C3["Schema Compiler: JoinGraph.ts<br/>対応: E6相当の一部（cube間joinの静的グラフ構築）"]
        C1 --> C2 --> C3
    end

    subgraph QUERY["クエリ時（リクエストごとに毎回行う）"]
        Q1["API Gateway（REST/GraphQL）<br/>cubesql（SQL API。Postgres wire protocol終端）<br/>対応: たたき台に無いステップ（クエリ受付）"]
        Q2["PreAggregations.canUsePreAggregationForTransformedQueryFn()<br/>対応: たたき台に無いステップ（rollupマッチング判定）"]
        Q3["Tesseract: join_planner.rs / join_tree_builder.rs<br/>対応: E6相当の残り（動的なjoin解決）"]
        Q4["Tesseract: logical_plan/<br/>対応: E7相当（論理プラン構築）"]
        Q5["Tesseract: physical_plan_builder/ / multi_stage/ / full_key_query_aggregate_planner.rs<br/>対応: E8相当（最適化・物理プラン構築）"]
        Q6["Tesseract: sql_call_builder.rs / sql_templates/<br/>対応: E10相当（SQL描画）"]
        Q7["QueryOrchestrator.fetchQuery() → QueryCache → QueryQueue<br/>対応: たたき台スコープ外（実行のキューイング・キャッシュ判定）"]
        Q8["Cube Store（ルーター/ワーカーノード）／裏のDWH<br/>対応: たたき台スコープ外（実行）"]
        Q9["QueryCacheへ格納 → クライアントへ返却<br/>対応: たたき台スコープ外（結果返却）"]
        Q1 --> Q2 --> Q3 --> Q4 --> Q5 --> Q6 --> Q7 --> Q8 --> Q9
    end

    C3 -.->|コンパイル済みcube定義を参照| Q3
```

E9（識別子の決定的ハッシュ命名）とETAG1/ETAG2（エスケープハッチのタグ解析・展開）に直接対応するコンポーネントは見つからなかった。CubeのSQL APIやカスタム式は生SQLをそのまま扱う形で、Pickset CDPのような`{{ field }}`タグ方式は確認できていない。

## たたき台ステップとの対応：MetricFlow

```mermaid
flowchart TD
    subgraph BUILD["ビルド時（dbtプロジェクトのコンパイル。1回だけ行う）"]
        M1["dbt本体: semantic_manifest.json生成<br/>対応: E1/E2相当（semantic model定義の確定）"]
        M2["metricflow_semantic_interfaces: YAMLパース・検証<br/>対応: E3/E4/E5相当（定義の検査）"]
        M1 --> M2
    end

    subgraph QUERY["クエリ時（リクエストごとに毎回行う）"]
        Q1["MetricFlowEngine.query()（OSS）<br/>MetricFlow Server（dbt Cloud、closed source）<br/>対応: たたき台に無いステップ（クエリ受付）"]
        Q2["metricflow_semantics/semantic_graph<br/>対応: E6相当の一部（到達グラフの構築・参照）"]
        Q3["dataflow/builder/node_evaluator.py: NodeEvaluatorForLinkableInstances<br/>SemanticModelJoinEvaluator<br/>対応: E6相当の残り（join候補の探索・fan-out判定）"]
        Q4["DataflowPlanBuilder → Dataflow Plan<br/>DataflowPlanBuilderCacheでLRU再利用<br/>対応: E7相当（論理プラン構築）"]
        Q5["dataflow/optimizer/: SourceScanOptimizer等<br/>対応: E8相当の一部（Dataflow Plan最適化）"]
        Q6["plan_conversion/convert_to_sql_plan.py → SQL Query Plan<br/>対応: E7→E10の中間（SQL構造への変換）"]
        Q7["sql/optimizer/: 列プルーニング・サブクエリ書き換え・エイリアス簡略化（レベルO0-O5）<br/>対応: E8相当の残り（SQL側の最適化）"]
        Q8["sql/render/配下のDWH別レンダラ<br/>対応: E10相当（SQL描画）"]
        Q9["execution/executor.py（OSS）<br/>Semantic Layer Gateway（dbt Cloud）<br/>対応: たたき台スコープ外（実行）"]
        Q10["結果をBIツールへ返却<br/>対応: たたき台スコープ外（結果返却）"]
        Q1 --> Q2 --> Q3 --> Q4 --> Q5 --> Q6 --> Q7 --> Q8 --> Q9 --> Q10
    end

    M2 -.->|semantic_manifest.jsonを参照| Q1
```

Cubeと同様、E9（識別子の決定的ハッシュ命名）とETAG1/ETAG2（エスケープハッチ）に対応するコンポーネントは見つからなかった。MetricFlowの`expr`フィールドによる生SQL記述が近いが、タグによる列参照解析の仕組みではない。

## Cubeのコンポーネント一覧

| コンポーネント | 言語 | パス | 役割 |
| --- | --- | --- | --- |
| Schema Compiler | TypeScript | `packages/cubejs-schema-compiler/src` | cube/view定義（YAML/JS）のコンパイル・検査。`JoinGraph.ts`がcube間グラフを構築 |
| API Gateway | TypeScript | `packages/cubejs-api-gateway` | REST/GraphQL/SQL APIの受付 |
| cubesql | Rust | `rust/cubesql/cubesql/src` | Postgres wire protocol実装。DataFusion forkでパースし、eggベースの書き換えルールで変換 |
| Tesseract | Rust | `rust/cube/cubesqlplanner` | デフォルトのSQLプランナー。`logical_plan/`→`physical_plan/`の2段階構成で、join解決・クエリ分割・SQL生成を一貫して担う |
| Query Orchestrator | TypeScript | `packages/cubejs-query-orchestrator/src/orchestrator` | `QueryCache.ts`・`QueryQueue.ts`・`PreAggregations.ts`等。キャッシュ・キュー・pre-aggregation管理 |
| Cube Store | Rust | `rust/cubestore` | 分散OLAPストレージ。ルーター/ワーカーノード＋RocksDB（メタストア用、データ本体はParquet） |

キューイング方式は、メモリ（`LocalQueueDriver`）またはCube Store自体（`CubeStoreQueueDriver`）の2択。Redisドライバはv0.36.0で削除済み（[Bye, Redis!](https://cube.dev/blog/cube-core-v0-32-bye-redis)）。

## MetricFlowのコンポーネント一覧

| コンポーネント | パス | 役割 |
| --- | --- | --- |
| MetricFlowEngine | `metricflow/engine/metricflow_engine.py` | クエリ受付からSQL生成までの入口クラス（OSS側。dbt Cloudの「MetricFlow Server」はclosed sourceで対応関係は裏取り不可） |
| DataflowPlanBuilder / node_evaluator | `metricflow/dataflow/builder/` | Dataflow Plan（第1のIR）の構築。`node_evaluator.py`がエンティティのリンクを1段ずつ剥がす貪欲法でjoin候補を探索 |
| Dataflow Planのノード群 | `metricflow/dataflow/nodes/`（22ファイル） | `JoinOnEntitiesNode`・`ComputeMetricsNode`・`SemiAdditiveJoinNode`等 |
| plan_conversion | `metricflow/plan_conversion/` | Dataflow Plan → SQL Query Plan（第2のIR）への変換 |
| SQL Query Plan / render | `metricflow/sql/` | SQL文字列への最終レンダリング。DWH別レンダラ（`snowflake.py`・`big_query.py`等）を個別に持つ |
| execution | `metricflow/execution/` | SQLの実行器（第3のIR「Execution Plan」） |
| semantic_graph | `metricflow_semantics/semantic_graph/` | semantic modelをノード、entityを辺とするグラフ本体 |
| builder_cache | `metricflow/dataflow/builder/builder_cache.py` | Dataflow Plan構築結果のLRUキャッシュ（結果キャッシュではない） |

SQL最適化は`SqlOptimizationLevel`のO0〜O5（デフォルトO5）で段階づけられ、CTEを使うのはO5のみ。述語プッシュダウンは実装はあるがコードのコメント上「現状無効化」とされている。

## 比較表

| 観点 | Cube | MetricFlow |
| --- | --- | --- |
| メタデータ表現 | YAML/JS、cube/view＋`joins`宣言 | YAML、semantic model＋entity（DAGの部分構造） |
| join path解決 | 開発者が明示的に`joins`を宣言。動的解決はTesseractの`join_planner.rs` | entity型（primary/foreign/unique）から自動推論。`node_evaluator.py`が貪欲法で探索、最大2ホップ（ドキュメント記載、コード側の明示的上限は未確認） |
| プラン段階 | 論理計画→物理計画（Tesseract内の2段階） | Dataflow Plan→SQL Query Plan→Execution Plan（3段階） |
| 実行方式 | 裏のDWHへプッシュダウン。プリアグリゲーションのみCube Store自前実行 | 裏のDWHへプッシュダウン（OSSは`execution/executor.py`、dbt CloudはSemantic Layer Gateway） |
| キャッシュの対象 | クエリ結果そのもの（Cube Store、QueryCache） | プラン構築処理のみ（`DataflowPlanBuilderCache`）。クエリ結果キャッシュはOSSには無い |
| 最適化の無効化 | 不明（未検査） | 述語プッシュダウンが実装済みだが無効化中、とコードに明記 |

## 裏取りできなかった点

- cubesqlとTesseractの正確な連携経路（SQL API経由のクエリがTesseractをどう呼ぶか）
- Cube Schema Compilerの中間表現の正確な構造（グラフ/ASTの詳細）
- Cubeのpre-aggregationマッチングの比較アルゴリズムの詳細（粒度・フィルタの包含判定ロジック）
- dbt Cloud側の「MetricFlow Server」の内部実装（OSSの`MetricFlowEngine`をそのまま使うか、別実装か）
- dbt Cloud側のクエリ結果キャッシュの有無（公式ブログに記載なし）
- MetricFlowのmulti-hop join制限（最大2ホップ）のコード側の明示的な上限定数

## 出典

- Cube: [Architecture](https://docs.cube.dev/cube-core/architecture)、[Joins between cubes](https://cube.dev/docs/product/data-modeling/concepts/working-with-joins)、[SQL API reference](https://cube.dev/docs/reference/sql-api)、[Using pre-aggregations](https://cube.dev/docs/product/caching/using-pre-aggregations)、[Bye, Redis!](https://cube.dev/blog/cube-core-v0-32-bye-redis)、[Replacing Redis with Cube Store](https://cube.dev/blog/replacing-redis-with-cube-store)、GitHub `cube-js/cube`リポジトリのコード・ルート/`rust/cubestore`の`CLAUDE.md`
- MetricFlow: [About MetricFlow](https://docs.getdbt.com/docs/build/about-metricflow)、[Joins](https://docs.getdbt.com/docs/build/join-logic)、[Semantic manifest](https://docs.getdbt.com/reference/artifacts/sl-manifest)、[How the dbt Semantic Layer works with MetricFlow](https://www.getdbt.com/blog/how-the-dbt-semantic-layer-works)、GitHub `dbt-labs/metricflow`リポジトリのコード（`metricflow/dataflow/builder/node_evaluator.py`・`metricflow/sql/optimizer/optimization_levels.py`・`metricflow/dataflow/optimizer/dataflow_optimizer_factory.py`等を直接確認）
- Pickset CDPのたたき台: [`P1-events-and-commands.md`](../tickets/P1-events-and-commands.md)、[`sql-generation.md`](../../spec/sql-generation.md)、[`segment-spec.md`](../../spec/segment-spec.md)
