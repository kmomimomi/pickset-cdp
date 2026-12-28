---
updated_date: '2026-12-26T18:38:12Z'
id: decision-96
title: T19 G18の存在しない field を到達列タグに直す
date: '2026-12-26T18:36:46Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-17（T19）

G18は、どのデータセットにもない RENTAL_AT を参照していた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
{{ fact_rental_progress.RENTAL_DATE }} に直す。G19は既存の多段キー解決で書く。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
到達列タグを使う述語エスケープハッチの実例になる。モデルの追加は不要だった。
<!-- SECTION:CONSEQUENCES:END -->

