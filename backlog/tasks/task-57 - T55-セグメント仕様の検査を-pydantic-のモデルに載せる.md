---
id: TASK-57
title: T55 セグメント仕様の検査を pydantic のモデルに載せる
status: Done
assignee: []
created_date: '2026-12-26T18:16:48Z'
updated_date: '2026-12-26T18:42:20Z'
field_updated_at:
  labels: '2026-12-26T18:39:10.944Z'
  content: '2026-12-26T18:42:20.919Z'
labels:
  - wayfinder:grilling
milestone: m-0
dependencies: []
references:
  - spec
  - segment-spec-parser
  - resolver
  - テストケースと-golden
decisions:
  - decision-153
  - decision-154
  - decision-155
  - decision-156
  - decision-157
ordinal: 57000
workflow_history:
  - at: '2026-12-26T18:16:49Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

T53（TASK-55） で semantic model に行った見直しを、セグメント仕様（`segment_spec_parser.py`、Stage 1 の検査 1〜4・16〜18）にも行うか。

### 背景

- `segment_spec_parser.py` は手書きの検査で、dict を歩きながら型付きの値を作っていた。
- 各ノードは `path`（仕様の文書の中の位置）を持っていた。使うのは `resolver.py` の Stage 2 のエラーメッセージだけだった（`node.path` の約 14 か所）。
- Stage 1 の検査は、semantic model を使わず、仕様の文書だけで行う。Stage 2 は semantic model と突き合わせる。

### 決めること

1. Stage 1 の検査を pydantic に載せるか。Stage 2 はどうするか。
2. ノードの `path` をどう持つか。
3. 手書きの検査が暗黙に持っていた規則のうち、どれを引き継ぐか。
4. 検査を通らない `SegmentSpec` を作れなくすることの、テストへの影響。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| `node.path` は、Stage 2 のエラーの位置を組むためだけに使われる | `resolver.py`・`planner.py`・`renderer.py`・`exists_boundaries.py` の `path` の grep | 検査で保証される（読んで確認） |
| Stage 2 のエラーは、パースが終わったあとに出るので、pydantic の `loc` が残っていない | `tasks.py` の呼び出し順、`resolver.py` の `_fail` | 検査で保証される |
| 実装が、旧実装と同じ結果（種類と検査番号）を返す | 旧の `parse_segment` との突き合わせ。golden 37 件、1 か所を壊した入力 30,000 件（乱数の種は固定） | 検査で保証される（突き合わせの実行。自動テストは無い）。2 か所以上同時に壊した入力は未検査 |

---
元ファイル: `docs/wayfinder/tickets/T55-segment-spec-in-pydantic.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Stage 1 の検査を pydantic に載せるか、Stage 2 をどうするか決める
- [x] #2 ノードの path の持ち方を決める
- [x] #3 手書きの検査が暗黙に持っていた規則のうち、引き継ぐものを決める
- [x] #4 検査を通らない SegmentSpec を作れなくすることの、テストへの影響を確かめる
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

Stage 1 の検査は pydantic のモデルに載せた。Stage 2 は `resolver.py` に残した。

- `path` はモデルに持たせず、`resolver.py` が組む。
- `offset: "1"` や `offset: true` を弾く規則は引き継がない。実用上の問題が無いためである。
- 2種類のエラーは、`path` が1階層上になる。検査番号は変わらない。
- `canonical_json` と `subsegment_hash_input` は `segment_spec.py` に移した。
- テストは238件すべて通った。2か所以上を同時に壊した入力は、旧実装と突き合わせていない。

### Resolution

**Stage 1 を pydantic のモデルに載せる。Stage 2 は `resolver.py` に残し、位置は `resolver.py` が組む。**

#### 決定1: 構成

| モジュール | 役割 |
| --- | --- |
| `segment_spec.py` | pydantic のモデル。検査 2〜4・16〜18 とエスケープハッチの構文を、フィールドの検証に持つ |
| `segment_spec_parser.py` | 検査 1（version）と、pydantic のエラーから `ValidationError`・`EscapeHatchSyntaxError` への変換 |
| `resolver.py` | 再帰しながら位置を組み、引数で渡す（`path` をモデルから外した） |

形のエラー（必須キーの欠け、型の違い）は、仕様の検査 2 に収まる。T53 のような仮の番号は要らない。

#### 決定2: `path` はモデルに持たせない

Stage 1 のエラーの位置は pydantic の `loc` から作る。Stage 2 は `resolver.py` が `set_expression` から始めて、`.nodes[i]`・`.where`・`.node`・`.having` を足しながら渡す。

#### 決定3: 引き継ぐ規則

| 旧実装の規則 | 引き継ぐか |
| --- | --- |
| `offset` があるとき `unit` が必須（`segment-spec.md` の Value Nodes） | 引き継ぐ |
| 値が要る op で `value: null` は検査 3 | 引き継ぐ |
| `where: null` と明示するのは検査 2 | 引き継ぐ |
| `having.value` にリストを書くと検査 3（メッセージは「value はスカラーか Value Node で書きます」） | 引き継ぐ |
| `offset: "1"` や `offset: true` を整数でないとして弾く | **引き継がない。** 実用上の問題が無いため、pydantic の既定の変換に任せる |

#### 決定4: 位置の詳しさの低下を受け入れる

次のエラーの `path` は、1 階層上の位置になる。検査番号は変わらない。

- `in` / `not_in` のリストの要素のエラー（旧: `value[1]`、新: `value`。メッセージに「n 番目」を入れた）
- `relative_date` の `unit` の欠け（旧: `value.unit`、新: `value`）

#### 決定5: `hash_input` の関数を `segment_spec.py` に移す

`identifiers.py` にあった `canonical_json` と `subsegment_hash_input` を `segment_spec.py` に移した。モデルが検証の前に `hash_input` を作るため、`segment_spec.py` が `identifiers.py` を import すると、`resolver.py` を通して `planner.py` が `identifiers.py` を import してしまい、契約「論理プランまでは識別子を持たない」に反する。

#### 確認結果

- `uv run pytest` が 238 件すべて通った（実装前は 226 件。`unit` の規則、`null` の扱い、位置の確認を足した）。
- `lint-imports` は 5 契約すべて維持された。`ruff` は通った。`ty` の診断は 6 件で、実装前と同じ。
- 旧実装との突き合わせで、1 か所を壊した入力 30,000 件のうち 29,666 件は、結果の種類・検査番号・`path` が一致した。318 件は結果と検査番号が同じで `path` だけ違う（決定4）。16 件は `offset: true` を通すようになった（決定3）。

#### 残っていること

| 項目 | 内容 |
| --- | --- |
| 2 か所以上同時に壊した入力 | 旧実装との突き合わせをしていない。報告される検査は、順序を決めない扱いである |
| `model_construct` | 検査を通さずにモデルを作れる。禁じる検査は無い |
<!-- SECTION:FINAL_SUMMARY:END -->
