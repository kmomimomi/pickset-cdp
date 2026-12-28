---
updated_date: '2026-12-26T18:37:44Z'
id: decision-34
title: T5 cardinality の enum は検査 3 の拡張で見る
date: '2026-12-26T18:36:07Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-51（T5）

cardinality の値は many_to_one / one_to_many / one_to_one の 3 つである。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
semantic-model 検査 3 の対象を relationships[].cardinality にも広げる。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
many_to_many は検査 3 で落ちる。T23 は本チケットで完了にした。

### 決定の関係

- この決定は decision-13（T1 関係に cardinality を必須で宣言させる）を前提にする。cardinality の値域に依拠
- この決定は decision-106（T23 `many_to_many` は検査 3 で弾き、専用検査を足さない）に前提にされた。検査 3 の拡張で見る判断に依拠する
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
many_to_many を弾く専用の検査: 検査 3 の拡張で足りるので足さない。
<!-- SECTION:ALTERNATIVES:END -->

