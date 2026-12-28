---
updated_date: '2026-12-26T18:37:34Z'
id: decision-10
title: T1 EXISTS の境界を置く前に述語木を NNF に正規化する
date: '2026-12-26T18:35:52Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-7（T1）

`not` が境界を跨ぐと、`LEFT JOIN` で描いた場合と結果がずれる。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
De Morgan で `not` を原子の位置まで押し下げる。`op` は反転させない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
手で確かめた例では 4 件すべてが基準と一致した。実 DB では実行していない。

### 決定の関係

- この決定は decision-67（T12 not() で包まれた原子は常に NOT (...) にする）に前提にされた。NNFで op を反転しない決定をSQL生成にも適用した
- この決定は decision-109（T24 多側への到達を `not` で包む形の注意をガイドに足す）に前提にされた。NNF 正規化の結果を説明した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
NNF なしで境界規則を適用する案は、例の 4 件中 2 件でずれるので採らない。`op` の反転は `not_like` が無いので行わない。
<!-- SECTION:ALTERNATIVES:END -->

