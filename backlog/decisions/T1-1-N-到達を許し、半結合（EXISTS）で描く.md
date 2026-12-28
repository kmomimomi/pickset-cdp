---
updated_date: '2026-12-26T18:37:33Z'
id: decision-6
title: T1 1:N 到達を許し、半結合（EXISTS）で描く
date: '2026-12-26T18:35:49Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-7（T1）

多側へ `JOIN` で辿ると行が増える。最終出力は `population_key` の重複なし集合だが、メトリックは重複が畳まれる前に計算される。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`relationships` を多側へ辿ることを許す。`JOIN` ではなく `EXISTS` の相関サブクエリで描く。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
行が増えないので、`SUM` / `COUNT` / `AVG` の二重計上が起きない。

### 決定の関係

- この決定は decision-3（R1 調査結論: 到達列の参照は Ossie に無い拡張になり、2 部ドット記法と経路一意性の検査を推奨する）を前提にする。R1 が調べた各製品の 1:N 到達の扱いを比較の根拠にした。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
1:N を禁じる案は、先行事例の理由である fan-out 対策が pickset にはそのまま当てはまらないので採らない。`JOIN` で描く案はメトリックが二重計上になり、`DISTINCT` でも直らない。
<!-- SECTION:ALTERNATIVES:END -->

