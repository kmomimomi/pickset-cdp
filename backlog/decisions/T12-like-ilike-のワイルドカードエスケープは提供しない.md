---
updated_date: '2026-12-26T18:38:02Z'
id: decision-73
title: T12 like / ilike のワイルドカードエスケープは提供しない
date: '2026-12-26T18:36:32Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-10（T12）

segment-spec.md の例は利用者がワイルドカードを書く前提である。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
value をLIKEパターンとしてそのまま使う。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
リテラルの % や _ は Escape Hatches（kind: sql）で扱う。
<!-- SECTION:CONSEQUENCES:END -->

