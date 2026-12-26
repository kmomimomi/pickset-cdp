---
updated_date: '2026-12-26T18:38:19Z'
id: decision-111
title: T24 dialect 移行の手順を `authoring.md` に載せる
date: '2026-12-26T18:36:56Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-23（T24）

T26 決定 5 の申し送りを受けた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
節「dialect を移すとき」に 5 段の手順を書く。書き直すのは `{kind: sql}` とサブクエリ内の物理テーブル名である。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
`fields[].expression` は T25 のガイドで扱う。

### 決定の関係

- この決定は decision-120（T26 移行時の書き直し手順を 2 つのガイドに明記する）を前提にする。手順を明記する方針に従った
<!-- SECTION:CONSEQUENCES:END -->

