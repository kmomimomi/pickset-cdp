---
updated_date: '2026-12-26T18:38:00Z'
id: decision-69
title: T12 in / not_in の value リストに NULL を含めない
date: '2026-12-26T18:36:29Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-10（T12）

NOT IN の右辺に NULL があると全行が落ちる。Values Schema の scalar に NULL はない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Stage 1 検査18を追加し、リスト要素が scalar の値域外なら検出する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
未設定も含めたい場合は or(in, is_null) と書く。segment-spec.md に反映済み。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
既存の検査12に任せる案。リスト要素まで見るかが明記されていないため、別の検査にした。
<!-- SECTION:ALTERNATIVES:END -->

