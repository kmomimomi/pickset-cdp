---
updated_date: '2026-12-26T18:38:22Z'
id: decision-117
title: T26 `dialect` フィールドをトップレベルに予約し、値は定めない
date: '2026-12-26T18:37:00Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-25（T26）

投入先の warehouse が未定で、値を決めても検証できない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`Segment` と `Semantic Model` の Schema に、`version` と同じ階層で `dialect` を足す。型・許容値・必須かどうか・既定値は決めない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
このチケットで両仕様書に追記済みである。値は将来の dialect 対応チケットが決める。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
`semantic_model[]` の中に置く: 要素は 1 件のみで意味が無い。別ファイルにする方針とも逆になる。
<!-- SECTION:ALTERNATIVES:END -->

