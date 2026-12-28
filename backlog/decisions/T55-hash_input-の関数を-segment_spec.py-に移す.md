---
updated_date: '2026-12-26T18:38:42Z'
id: decision-157
title: T55 hash_input の関数を segment_spec.py に移す
date: '2026-12-26T18:37:25Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-57（T55）

モデルは検証の前に `hash_input` を作る。`segment_spec.py` が `identifiers.py` を import すると、「論理プランまでは識別子を持たない」契約に反する。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`canonical_json` と `subsegment_hash_input` を `identifiers.py` から `segment_spec.py` に移す。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
`identifiers.py` を使うのは `renderer.py` だけになった。

### 決定の関係

- この決定は decision-158（T56 コアを処理の段階ごとに3パッケージに分ける）に前提にされた。identifiers を使うのが renderer だけになり、compile/ に置けた
<!-- SECTION:CONSEQUENCES:END -->

