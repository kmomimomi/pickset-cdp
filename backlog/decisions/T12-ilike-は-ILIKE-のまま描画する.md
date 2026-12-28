---
updated_date: '2026-12-26T18:38:02Z'
id: decision-74
title: T12 ilike は ILIKE のまま描画する
date: '2026-12-26T18:36:32Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-10（T12）

ANSI、DuckDB、Snowflake は ILIKE の描画に実質の差がない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
dialect による書き換えをしない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
LOWER(x) LIKE LOWER(y) への書き換えはT26で扱う。

### 決定の関係

- この決定は decision-40（T6 正規形の dialect は ANSI (sqlglot の中立 dialect) にする）を前提にする。ANSI中立の正規形を前提にした
- この決定は decision-121（T26 T12・T14 の申し送りは対象 dialect の決定まで持ち越す）に前提にされた。`ilike` をそのまま描画する判断を維持した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
ILIKE を持たない dialect 向けの書き換え。0.0.1では行わない。
<!-- SECTION:ALTERNATIVES:END -->

