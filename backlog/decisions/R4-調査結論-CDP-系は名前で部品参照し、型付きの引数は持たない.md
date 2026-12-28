---
updated_date: '2026-12-26T18:38:46Z'
id: decision-165
title: 'R4 調査結論: CDP 系は名前で部品参照し、型付きの引数は持たない'
date: '2026-12-26T18:37:31Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-6（R4）

T39（部品参照）と T40（パラメータ）の判断材料として、先行製品を一次情報で調べた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
CDP 系の 4 製品は別のセグメントを名前で参照でき、含める・除外するの両方を持つ。循環は Engage が編集時にエラーにし、dbt は `Found a cycle` で止まる。Braze は入れ子を 1 段に限る。版を固定できるのは dbt の `ref(..., v=)` だけである。CDP 系は依存一覧と削除時の保護を持つ。Hightouch の Audience テンプレートは空欄を埋めて複製し、作成後は独立する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
pickset に最も近い SQL の形は dbt の ephemeral（CTE 展開）と推測する。Hightouch の参照が同じ population を必須にする点も推測である。Braze と Amplitude の引用は一部の切り出しなので、仕様の根拠にする前に原文で確かめる。
<!-- SECTION:CONSEQUENCES:END -->

