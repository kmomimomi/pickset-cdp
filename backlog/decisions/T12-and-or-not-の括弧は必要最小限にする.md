---
updated_date: '2026-12-26T18:38:03Z'
id: decision-76
title: T12 and / or / not の括弧は必要最小限にする
date: '2026-12-26T18:36:33Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-10（T12）

C1は出力テキストを規範にし、実装方法は問わない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
可読性のための括弧は付けない。sqlglot の生成器の既定を正規形にする。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
NOT (a = 1 AND b = 2) には括弧が付き、NOT x = 1 には付かない。

### 決定の関係

- この決定は decision-1（C1 生成 SQL は SQL テキストの正規形まで規範にする）を前提にする。出力テキストまでを規範にする決定を前提にした
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
可読性のための防御的な括弧を付ける案は採らない。
<!-- SECTION:ALTERNATIVES:END -->

