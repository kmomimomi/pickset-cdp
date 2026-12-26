---
id: TASK-58
title: T56 src/pickset のファイル構成をディレクトリで分ける
status: Done
assignee: []
created_date: '2026-12-26T18:16:49Z'
updated_date: '2026-12-26T18:42:21Z'
field_updated_at:
  labels: '2026-12-26T18:39:11.341Z'
  content: '2026-12-26T18:42:21.314Z'
labels:
  - wayfinder:grilling
milestone: m-0
dependencies: []
references:
  - pickset-pickset
  - semantic-model-parser
  - model
  - checks
  - reach-graph
  - segment-spec-parser
  - spec
  - tags
  - resolver
  - references
  - resolved
  - planner
  - exists-boundaries
  - renderer
  - identifiers
  - sql-builder
decisions:
  - decision-158
  - decision-159
  - decision-160
  - decision-161
ordinal: 58000
workflow_history:
  - at: '2026-12-26T18:16:50Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`src/pickset` に平らに並ぶ 19 ファイルを、ディレクトリで分けるか。分けるなら、レイヤーごとか、パイプラインの段階ごとか。

### 背景

- レイヤーで振ると、CLI・タスク・入出力は各 1 ファイルで、コアが 14 ファイルを占める。コアの中を分けないと、ディレクトリを作る意味が薄い。
- 段階ごとの案は次のとおりである（T54（TASK-56） の分割を前提にする）。

```
pickset/
  __init__.py  errors.py  cli.py  tasks.py  yaml_loader.py
  semantic_model/   model.py  checks.py  parser.py  reach_graph.py
  segment_spec/     spec.py  parser.py  references.py
  compile/          resolver.py  exists_boundaries.py  planner.py  renderer.py  sql_builder.py  identifiers.py
  datatypes.py  sql_inspection.py
```

- `identifiers.py` を使うのは `renderer.py` だけになった（T55（TASK-57） で `hash_input` の関数を `segment_spec.py` に移した）。`compile/` に置ける。
- 型検査専用の import による双方向の依存が 2 組残っている（T54 の「残っていること」）。
- 移動のたびに、`src`・`tests`・`docs`・`demo/` の import と、import-linter の契約を直す。

### 決めること

1. 分け方（段階ごと、レイヤーごと、分けない）。
2. `datatypes.py`・`sql_inspection.py` の置き場所（`identifiers.py` は `compile/` に置く案）。
3. import-linter の契約を、パッケージ単位に書き直す形。
4. テストのディレクトリを、`src` に合わせるか。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 上のまとまりは、モジュール間の import の関係に沿う | `src/pickset/*.py` の import の確認 | 検査で保証される（grep で直接確認） |
| ファイルを動かす前に、セグメント仕様の見直しを済ませる | 済んだ（T55） | 検査で保証される |

---
元ファイル: `docs/wayfinder/tickets/T56-directory-structure.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 src/pickset の分け方を決める（段階ごと、レイヤーごと、分けない）
- [x] #2 datatypes.py と sql_inspection.py の置き場所を決める（identifiers.py は compile/ に置く案）
- [x] #3 import-linter の契約をパッケージ単位に書き直す形を決める
- [x] #4 テストのディレクトリを src に合わせるか決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

コアを処理の段階ごとに、`semantic_model`・`segment_spec`・`compile` の3パッケージに分けた。テストは平らのままにした。

- `datatypes.py` と `sql_inspection.py` は `pickset/` の直下に置く。
- `references.py` は、タグの文字列処理（`segment_spec/tags.py`）と参照の解決（`compile/references.py`）に割った。
- import-linter の契約は9つにした。
- レイヤーで分けると、コアに14ファイルが集まる。コアの中を分けないと、ディレクトリを作る意味が薄い。

### Resolution

**コアを処理の段階ごとに3パッケージに分ける。テストは平らのまま。**

#### 決定1: 構成

```
src/pickset/
├── cli.py  tasks.py  yaml_loader.py  errors.py  datatypes.py  sql_inspection.py
├── semantic_model/   model.py  checks.py  parser.py  reach_graph.py
├── segment_spec/     spec.py  parser.py  tags.py
└── compile/          references.py  resolver.py  exists_boundaries.py  planner.py
                      renderer.py  sql_builder.py  identifiers.py
```

#### 決定2: `references.py` を割る

`{{ }}` タグの文字列の処理（`tag_tokens`・`replace_tags`・`TAG_PATTERN`）を `segment_spec/tags.py` に移した。参照を semantic model に当てて解決する処理（`FieldReference`・`resolve_reference`・`reachable_field_names`）は、`compile/references.py` に残した。これで `segment_spec` は `semantic_model` に依存しなくなった。

#### 決定3: import-linter の契約をパッケージ単位の9つにする

| 契約 | 備考 |
| --- | --- |
| cli より下の層は、cli を import しない | 旧「コアと入出力層は、上の層を import しない」。`tasks` も対象に足した（T52 の積み残し） |
| コアは tasks を import しない | 旧契約から分けた |
| コアは入出力をしない | |
| CLI は tasks と yaml_loader だけを呼ぶ | |
| Click を import するのは cli だけ | 新設（T52 の積み残し） |
| semantic model は、セグメント仕様と compile を import しない | 新設 |
| セグメント仕様は、semantic model と compile を import しない | 新設 |
| sqlglot を import するのは sql_inspection・sql_builder・renderer だけ | |
| 論理プランまでは識別子を持たない | |

#### 決定4: テストは平らのまま

ファイルが 14 本で、`src` の構成に合わせる利点が小さい。

#### 確認結果

- `uv run pytest` が 238 件すべて通った。`lint-imports` は 9 契約すべて維持された。`ruff` は通った。`ty` の診断は 6 件で、移動前と同じ。
- 依存の向きの図は、`src/pickset/` の import から作り直した。

#### 残っていること

| 項目 | 内容 |
| --- | --- |
| 型検査専用の import による双方向の依存 | `semantic_model` パッケージの中に 2 組残る（`model` と `checks`、`model` と `reach_graph`）。パッケージ間の契約には影響しない |
| `pickset.semantic_model` などの公開名 | `__init__.py` は空。`from pickset.semantic_model.model import SemanticModel` の形で読む |
<!-- SECTION:FINAL_SUMMARY:END -->
