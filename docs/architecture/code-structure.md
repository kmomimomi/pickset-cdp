# コードの構成

pickset のコードは、4つの層と3つのパッケージに分かれる。semantic model とセグメント仕様の2つの YAML を受け取り、SQL 文字列を1つ返す。

## 層

`cli.py` は `tasks.py` と `yaml_loader.py` を呼ぶ。`tasks.py` はコアを呼ぶ。逆向きの呼び出しはない。

```mermaid
flowchart TD
    subgraph l_interface["インターフェース層"]
        m_cli["cli.py"]
    end
    subgraph l_task["タスク層"]
        m_tasks["tasks.py"]
    end
    subgraph l_core["コア"]
        m_stages["パース・解決・論理プラン・描画の各モジュール"]
    end
    subgraph l_io["入出力層"]
        m_loader["yaml_loader.py"]
    end

    m_cli --> m_tasks
    m_cli --> m_loader
    m_tasks --> m_stages
```

| 層 | モジュール | やること |
| --- | --- | --- |
| インターフェース | `cli.py` | 引数の解釈、ファイルの読み込み、標準出力と標準エラーへの書き出し、終了コード |
| タスク | `tasks.py` | サブコマンドと同じ名前の関数。コアの各段階を順に呼ぶ。Python から呼ぶ入口でもある |
| コア | パース・解決・論理プラン・描画の各モジュール | 変換そのもの |
| 入出力 | `yaml_loader.py` | ファイルを読んで dict にする |

## ディレクトリ構成

```
src/pickset/
├── cli.py  tasks.py  yaml_loader.py  errors.py
├── semantic_model/    semantic model の型・検査・パース
├── segment_spec/      セグメント仕様の型・パース
├── compile/           解決・論理プラン・描画
└── datatypes.py  dialect.py  sql_inspection.py  check_errors.py
                       共有の部品
```

## パッケージの依存の向き

矢印は「import する」を表す。

```mermaid
flowchart TD
    cli["cli.py"]
    tasks["tasks.py"]
    yaml_loader["yaml_loader.py"]
    semantic_model["semantic_model/"]
    segment_spec["segment_spec/"]
    compile["compile/"]
    shared["共有の部品<br/>(datatypes・dialect・sql_inspection・check_errors)"]

    cli --> tasks
    cli --> yaml_loader
    tasks --> semantic_model
    tasks --> segment_spec
    tasks --> compile
    compile --> semantic_model
    compile --> segment_spec
    compile --> shared
    semantic_model --> shared
    segment_spec --> shared
```

共有の部品は、3つのパッケージの外に置いたモジュールである。

semantic model とセグメント仕様を突き合わせるのは、`compile/` だけである。

## compile の処理の流れ

`tasks.compile` は、2つの dict を5つの関数で SQL 文字列にする。

```mermaid
flowchart TD
    D1["dict<br/>(semantic model)"]
    D2["dict<br/>(セグメント仕様)"]
    M["SemanticModel と ReachGraph"]
    S1["SegmentSpec"]
    R["ResolvedSegment<br/>(ResolvedSetExpression の木)"]
    L["LogicalPlan<br/>(LogicalNode の木)<br/>EXISTS 境界と JOIN の構成を含む"]
    Q["SQL 文字列"]

    D1 -->|"semantic_model/parser.parse_semantic_model<br/>(検査1〜13)"| M
    D2 -->|"segment_spec/parser.parse_segment<br/>(検査1〜4・16〜18)"| S1
    S1 -->|"resolver.resolve_segment<br/>(検査5〜15)"| R
    M --> R
    R -->|"planner.plan_segment<br/>(exists_boundaries.place_exists_boundaries を使う)"| L
    L -->|"renderer.render_sql<br/>(識別子の確定と描画)"| Q
    M --> Q
```

関数ごとに、データを持つ型が変わる。各関数の出力が持つものと、まだ持たないものは次のとおりである。

| 出力の型 | 持つもの | 持たないもの |
| --- | --- | --- |
| dict | YAML に書かれたままの宣言 | 型、検査の結果 |
| `SemanticModel` と `ReachGraph` | 型付きのデータセット・関係・メトリックと、データセット間の経路 | ― |
| `SegmentSpec` | 型付きのセグメント仕様と、サブセグメントごとのハッシュの入力 | semantic model との対応 |
| `ResolvedSegment` | 参照ごとの到達先と経路、集約のキー解決の経路、メトリック式の参照 | EXISTS 境界、識別子 |
| `LogicalPlan` | EXISTS 境界、`FROM` ごとの一側への JOIN の並び、キー列 | 識別子（CTE 名・別名・列名） |
| SQL 文字列 | 識別子が確定した ANSI の SQL | ― |

## 関連文書

| 知りたいこと | 文書 |
| --- | --- |
| この構成を選んだ理由 | [`why-this-structure.md`](./why-this-structure.md) |
| 各段階の中間の値と、規則が要る理由 | [`compile-sequence.md`](./compile-sequence.md) |
| 生成する SQL の形 | [`sql-generation.md`](../spec/sql-generation.md) |
| 用語の定義 | [`CONTEXT.md`](../../CONTEXT.md) |
