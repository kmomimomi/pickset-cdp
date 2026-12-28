---
updated_date: '2026-12-26T18:38:06Z'
id: decision-82
title: T13 DateTime / DateTimeTz の境界確認用 golden case を追加する
date: '2026-12-26T18:36:37Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-11（T13）

時点式の golden case は Date 型の RENTAL_DATE しか使っていなかった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
dim_members に ACCOUNT_CREATED_AT（DateTimeTz）を追加し、観点軸Jと G21〜G24 を追加する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
T17の範囲の field 追加を前倒しした。T17は再定義しない。

### 決定の関係

- この決定は decision-92（T17 テスト用 semantic model は単一のまま拡張する）に前提にされた。追加済みの ACCOUNT_CREATED_AT をそのまま使う
<!-- SECTION:CONSEQUENCES:END -->

