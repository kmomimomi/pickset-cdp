---
updated_date: '2026-12-26T18:38:01Z'
id: decision-71
title: T12 is_empty は x = '' とし NULL を含めない
date: '2026-12-26T18:36:30Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-10（T12）

空文字と NULL の扱いを決める必要がある。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
is_empty は x = ''、is_not_empty は x <> '' にする。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
未設定も含めたい場合は or(is_empty, is_null) と書く。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
LENGTH(x) = 0 は x = '' と結果が同じで、直接的でない。NULL を含める案は is_not_empty が複合式になる。
<!-- SECTION:ALTERNATIVES:END -->

