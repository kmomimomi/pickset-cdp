---
updated_date: '2026-12-26T18:38:38Z'
id: decision-148
title: T53 semantic model の検査は全部 pydantic のモデルに載せる
date: '2026-12-26T18:37:20Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-55（T53）

検査1〜13が、dict を歩く手書きの関数11個だった。型付きの値は検査を通さずに作れた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`semantic_model.py` にモデルを置き、検査3・4・10・11・13はフィールドの検証にする。検査2・5・6・7・8・9・12は `semantic_model_checks.py` の関数にする。`semantic_model_parser.py` は検査1とエラーの変換を担う。`build_semantic_model` は消す。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
`model_construct` を使えば、検査を通さずにモデルを作れる。禁じる検査は無い。

### 決定の関係

- この決定は decision-153（T55 Stage 1 の検査は pydantic のモデルに載せ、Stage 2 は resolver に残す）に前提にされた。semantic model と同じ見直しをセグメント仕様に行った
- この決定は decision-158（T56 コアを処理の段階ごとに3パッケージに分ける）に一部を更新された。semantic model のモジュールを semantic_model/ に移した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
手書きのまま、局所の検査だけ pydantic にする案が選択肢だった。却下の理由は記録が無い。
<!-- SECTION:ALTERNATIVES:END -->

