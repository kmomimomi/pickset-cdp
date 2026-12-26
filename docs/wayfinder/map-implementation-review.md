# 実装レビューで決める構成と命名

`wayfinder:map` / local-markdown tracker

チケットは [`tickets/`](./tickets/) 配下の 1 ファイル 1 件。ファイル名の先頭が id。このマップのチケットは、`parent:` 行がこのファイルを指す。

## tracker のルール

[SQL 生成規則の確定と期待 SQL の反映](./map-sql-generation.md) の「tracker のルール」と同じ。frontier は `bash docs/wayfinder/frontier.sh` で探す。

## Destination

`src/pickset/` の各モジュールを 1 つずつ人と一緒にレビューし、見つかった構成・命名・依存の論点が、チケットで決まって `docs/architecture/` に反映されている。

## Notes

- 対象は実装コード（`src/pickset/`）である。仕様（`docs/spec/`）の変更はこのマップの外で行う。
- レビューは 1 度に 1 ファイルを、人と一緒に確認する。論点が出たら、決めてからチケットに記録する。
- 決定は、`docs/architecture/code-structure.md`（構成）、`why-this-structure.md`（理由）、`test-structure.md`（テスト）に反映する。
- **ADR は作らない。**
- 前提を根拠にするときは、[`.claude/rules/premises.md`](../../.claude/rules/premises.md) の 3 列の表で書く。
- 公開名（`pickset` から import される名前）を変えるときは、`src`・`tests`・`docs` に加えて `demo/` も確かめる。

## Decisions so far

<!-- 閉じたチケットごとに 1 行 -->

- [T51 パッケージの版を Git タグで決める](./tickets/T51-version-from-git-tag.md)
  - 版は Git タグ（`v0.1.0` の形）を一次情報にし、hatch-vcs が `pyproject.toml` のメタデータに反映する。`__version__` の取り方は変えない。
- [T52 CLI を Click に載せ替え、ユースケース層をタスク層に替える](./tickets/T52-click-and-task-layer.md)
  - CLI は Click で組み、サブコマンド名と Python API の名前を一致させる（`pickset compile` と `tasks.compile`）。ユースケース層を廃止し、CLI・タスク・コア・入出力の 4 層にする。

- [T53 semantic model の検査を pydantic のモデルに載せる](./tickets/T53-semantic-model-in-pydantic.md)
  - 検査を全部 pydantic のモデルに載せ、検査を通らない `SemanticModel` を作れなくする。宣言で書けない検査（2・5〜9・12）は `semantic_model_checks.py` に置く。問題が複数あるときの報告順は決めない。
- [T54 sql_expressions を、式を調べる処理と組み立てる処理に分ける](./tickets/T54-split-sql-expressions.md)
  - `sql_inspection.py`（利用者の式を調べる。pickset の他のモジュールに依存しない）と `sql_builder.py`（sqlglot の式を組み立てる）に分ける。実行時の import の循環が無くなる。
- [T55 セグメント仕様の検査を pydantic のモデルに載せる](./tickets/T55-segment-spec-in-pydantic.md)
  - Stage 1 を pydantic のモデルに載せ、ノードの `path` をモデルから外す。Stage 2 の位置は `resolver.py` が組む。`hash_input` の関数を `segment_spec.py` に移した。
- [T56 src/pickset のファイル構成をディレクトリで分ける](./tickets/T56-directory-structure.md)
  - コアを処理の段階ごとに `semantic_model/`・`segment_spec/`・`compile/` の3パッケージに分ける。`references.py` を `segment_spec/tags.py` と `compile/references.py` に割る。import-linter の契約をパッケージ単位の9つに書き直し、T52 の積み残し（Click は cli だけ、tasks は cli を import しない）も入れた。
- [T57 resolver と planner の境界を引き、レビューで見つけた EXISTS 境界の規則の誤りを直す](./tickets/T57-resolver-planner-boundary-and-exists-rule.md)
  - resolver は事実を作り、planner は SQL の形だけを決める。規則2・3が同じ展開先を持つ兄弟を別々の `EXISTS` に分け、仕様の基準（`LEFT JOIN` と同じ集合）に反していたので、同じ行で判定するように直した。80件（1,306式のうち）は直っていない。

## Not yet specified

- **残りのモジュールのレビュー。** `__init__.py`・`cli.py`・semantic model とセグメント仕様のパースは済んだ。`tasks.py` 以下の各段階のモジュール、`errors.py`、`yaml_loader.py` が残っている。論点が出た時点でチケットにする。
- **EXISTS 境界の規則に残る食い違い。** 完全な b' と DNF、基準そのものを描く案のどれにするか。`not` と NULL に影響される op の基準の決め方。仕様の変更を伴うので、[SQL 生成規則の確定と期待 SQL の反映](./map-sql-generation.md) の側で扱う。詳細は [T57](./tickets/T57-resolver-planner-boundary-and-exists-rule.md) の「残っていること」。

## Out of scope

なし。
