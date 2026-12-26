---
updated_date: '2026-12-26T18:38:01Z'
id: decision-72
title: T12 String の順序比較に COLLATE を付けない
date: '2026-12-26T18:36:31Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-10（T12）

投入先の warehouse が未定である。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
照合順序は対象列のDBの既定に任せる。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
非ASCII文字列の順序比較はDBの既定に依存する。spec に注記する。

### 決定の関係

- この決定は decision-40（T6 正規形の dialect は ANSI (sqlglot の中立 dialect) にする）を前提にする。投入先 warehouse が未定であることを前提にした
<!-- SECTION:CONSEQUENCES:END -->

