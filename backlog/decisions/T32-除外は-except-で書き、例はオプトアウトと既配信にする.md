---
updated_date: '2026-12-26T18:38:31Z'
id: decision-134
title: T32 除外は except で書き、例はオプトアウトと既配信にする
date: '2026-12-26T18:37:11Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-32（T32）

ガイドに except で除外する例が 1 つも無かった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
authoring.md の「別のデータセットの列で絞る」の直後に節を足す。先頭を残す側のノード、2 つ目以降を外す側のノードと呼ぶ。外す側には外したい人を書く。例はオプトアウトと既配信にする。EMAIL_OPT_OUT が NULL の会員には is_null を足す形を示す。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
目次の 4 番目に節が増えた。例はテストに入っていない。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
既配信を not で包んだ形の結果を表に載せる。2 つの誤りが重なるため、既存の節へのリンクにした。
<!-- SECTION:ALTERNATIVES:END -->

