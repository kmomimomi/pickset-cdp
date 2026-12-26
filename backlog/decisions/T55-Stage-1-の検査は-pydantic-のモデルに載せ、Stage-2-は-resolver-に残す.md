---
updated_date: '2026-12-26T18:38:40Z'
id: decision-153
title: T55 Stage 1 の検査は pydantic のモデルに載せ、Stage 2 は resolver に残す
date: '2026-12-26T18:37:23Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-57（T55）

`segment_spec_parser.py` は、dict を歩く手書きの検査だった。Stage 2 は semantic model と突き合わせる。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`segment_spec.py` のフィールドの検証に、検査2〜4・16〜18とエスケープハッチの構文を持たせる。`segment_spec_parser.py` は検査1とエラーの変換を担う。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
形のエラーは検査2に収まり、仮の番号は要らない。`model_construct` を禁じる検査は無い。

### 決定の関係

- この決定は decision-148（T53 semantic model の検査は全部 pydantic のモデルに載せる）を前提にする。semantic model と同じ見直しをセグメント仕様に行った
- この決定は decision-158（T56 コアを処理の段階ごとに3パッケージに分ける）に一部を更新された。セグメント仕様のモジュールを segment_spec/ に移した
<!-- SECTION:CONSEQUENCES:END -->

