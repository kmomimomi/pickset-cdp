---
id: TASK-55
title: T53 semantic model の検査を pydantic のモデルに載せる
status: Done
assignee: []
created_date: '2026-12-26T18:16:47Z'
updated_date: '2026-12-26T18:42:20Z'
field_updated_at:
  labels: '2026-12-26T18:39:10.166Z'
  content: '2026-12-26T18:42:20.160Z'
labels:
  - wayfinder:grilling
milestone: m-0
dependencies: []
references:
  - model
  - checks
  - semantic-model-parser
  - テストケースと-golden
decisions:
  - decision-148
  - decision-149
  - decision-150
  - decision-151
ordinal: 55000
workflow_history:
  - at: '2026-12-26T18:16:48Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`semantic_model_parser.py` は、13 個の検査を `parse_semantic_model` で直列に呼んでいる。もっと宣言的で、検査を通らない値を作れない形にできるか。

### 背景

`semantic_model_parser.py` のレビューで出た論点である。

- 検査 1〜13 が、dict を歩く手書きの関数 11 個になっている。検査 1〜6 は dict の上で、7〜13 は型付きの値の上で行う。
- 必須キーの欠けと型の違いには検査が無く、`KeyError` などで落ちる（`test-structure.md` の既知の欠け）。
- 型付きの値（`build_semantic_model`）は、検査を通さずに作れる。テストの 2 ファイルがそれを使っていた。

### 決めること

1. 検査を何で書くか（手書きのまま、局所の検査だけ pydantic、全部 pydantic）。
2. 問題が複数あるときの報告順をどうするか。
3. 形のエラーの検査番号と、`op` の扱い。
4. pydantic を依存に加えてよいか。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 全部 pydantic にした試作で、既存の Negative 26 件の検査番号が一致する | 試作の実行（スクラッチ） | 検査で保証される（実装後は `tests/test_semantic_model_parser.py` の `test_negative`） |
| フィールドの検証がモデルの検証より先に走るので、複数の問題があると報告が変わる（検査 2 と 3 は、現行が 2、pydantic が 3） | 試作の実行（5 組の入力） | 検査で保証される（自動テストは無い） |
| `ValidationError`（`ValueError` でない）は pydantic を素通りする | 実装後の Negative（検査 7・8・9・12）が通ること | 検査で保証される |
| `op` は、検査にも描画前の確認にも無かった | `src` の `JOIN_OPS` の参照が定義だけ | 検査で保証される（grep の結果） |

---
元ファイル: `docs/wayfinder/tickets/T53-semantic-model-in-pydantic.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 検査を何で書くか決める（手書きのまま、局所の検査だけ pydantic、全部 pydantic）
- [x] #2 問題が複数あるときの報告順を決める
- [x] #3 形のエラーの検査番号と op の扱いを決める
- [x] #4 pydantic を依存に加えてよいか決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

semantic model の検査は、全部 pydantic のモデルに載せた。モデルを作れた時点で、検査を通ったことが保証される（`model_construct` は除く）。

- 検査 7・8・9・12 は宣言で書けないので、手書きのまま検証から呼ぶ。
- 報告順は決めない。どれか1件を報告する。
- 形のエラーは仮の番号14、`op` の誤りは検査3で報告する。
- `pydantic>=2.7` を依存に加えた。
- `semantic-model.md` には、番号14と `op` の enum をまだ書いていない。

### Resolution

**検査を全部 pydantic のモデルに載せる。** モデルを作れた時点で、検査を通ったことが保証される。

#### 決定1: 構成

| モジュール | 役割 |
| --- | --- |
| `semantic_model.py` | pydantic のモデル。1つの値で決まる検査（3・4・10・11・13）はフィールドの検証。複数の値にまたがる検査は `SemanticModel` の検証が番号順に呼ぶ |
| `semantic_model_checks.py`（新） | 検査 2・5・6・7・8・9・12 を、番号ごとの関数にしたもの。内容は従来の手書きの検査のまま |
| `semantic_model_parser.py` | 検査 1、pydantic のエラーから `ValidationError` への変換、`parse_semantic_model` |

検査 7・8・9・12 は宣言では書けないので、手書きのまま検証から呼ぶ。`build_semantic_model` は消した。

#### 決定2: 報告順は決めない

フィールドの検証が先に走るので、検査 2 と 3 が同時に落ちる入力では 3 を報告する。ユーザーに直す点を示せれば足りる。`code-structure.md` の「番号順に行い、最初の失敗で止める」は、「どれか 1 件を報告する」に直した。

#### 決定3: 形のエラーは仮の番号 14、`op` は検査 3

必須キーの欠けと型の違いは、`SHAPE_CHECK = 14` で報告する。`op` が `JOIN_OPS` に無い場合は、検査 3 で報告する。どちらも `semantic-model.md` にまだ書いていない。

#### 決定4: 依存に pydantic を加える

`pydantic>=2.7` を加えた。

#### 確認結果

- `uv run pytest` が 226 件すべて通った（実装前は 220 件。形のエラー、`op`、`has_default` のテストを足した）。
- `lint-imports` は 5 契約すべて維持された。`semantic_model_checks` を契約の対象に加えた。
- `ruff` は通った。`ty` の診断は 6 件で、実装前と同じ（`demo/server.py`、`tests/test_exists_boundaries.py` ほか）。

#### 残っていること

| 項目 | 内容 |
| --- | --- |
| 仕様の更新 | `semantic-model.md` の検査に、形のエラー（仮の番号 14）と `op` の enum（検査 3）を足す。仕様の変更はこのマップの外 |
| セグメント仕様のパーサー | T55（TASK-57） で同じ見直しを行った |
| 検査 7・8 の簡素化 | 検査 7 は `graphlib.TopologicalSorter`、検査 8 は無向グラフが森で、木ごとに population がちょうど 1 つ、という同値の検査に替えられる（40,000 件の総当たりで一致を確認した）。今回は替えていない |
| `model_construct` | 検査を通さずにモデルを作れる。禁じる検査は無い |
<!-- SECTION:FINAL_SUMMARY:END -->
