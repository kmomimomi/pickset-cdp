---
updated_date: '2026-12-26T18:38:17Z'
id: decision-106
title: T23 `many_to_many` は検査 3 で弾き、専用検査を足さない
date: '2026-12-26T18:36:53Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-22（T23）

T1 で `cardinality` を必須にし、値域を 3 つにした。`many_to_many` を弾く検査を別に持つかが残っていた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`semantic-model.md` の検査 3（enum の値域）の対象を `cardinality` に広げる。専用の検査は追加しない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
`many_to_many` は検査 3 で落ちる。文書の反映は T5 が実施した。

### 決定の関係

- この決定は decision-13（T1 関係に cardinality を必須で宣言させる）を前提にする。`cardinality` の必須化と値域に依拠する
- この決定は decision-34（T5 cardinality の enum は検査 3 の拡張で見る）を前提にする。検査 3 の拡張で見る判断に依拠する
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
専用の検査: 値域が 3 つだけなので、enum 検査で足りる。
<!-- SECTION:ALTERNATIVES:END -->

