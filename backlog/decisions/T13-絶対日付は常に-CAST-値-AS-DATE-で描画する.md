---
updated_date: '2026-12-26T18:38:05Z'
id: decision-80
title: T13 絶対日付は常に CAST('<値>' AS DATE) で描画する
date: '2026-12-26T18:36:36Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-11（T13）

segment-spec.md は CAST と素のリテラルの両方を例示していた。golden比較は CAST の有無を吸収しない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
コンパイラが date 型と ISO 8601 文字列を同じ内部表現にし、CAST 付きで描画する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
G16 と G17 が同じSQL文字列になる。正規化はコンパイラの責務になる。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
素の文字列リテラル。実行結果は同じだが、warehouse の暗黙変換に依存する。
<!-- SECTION:ALTERNATIVES:END -->

