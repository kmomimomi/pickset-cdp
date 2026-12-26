---
updated_date: '2026-12-26T18:38:07Z'
id: decision-84
title: T14 同じ内容のCTEは1つだけ定義し、T7の正規形とする
date: '2026-12-26T18:36:38Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-12（T14）

内容から名前を決めるため、同じ内容のノードは同名になる。同じ WITH 節に同名のCTEは2つ書けない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
同じ内容のサブセグメントや集合式の子は、CTE定義を1つにする。T7にAddendumを足した。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
任意の最適化ではなく必須の処理になる。2回のスキャンが1回になる。

### 決定の関係

- この決定は decision-42（T7 全識別子を内容から決定的に名付け、連番は使わない）を一部を更新する。連番を使わない命名で同名が複数現れる場合の扱いを追加した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
最適化として許可するか判断する案。縮約しないと不正なSQLになるため、選べない。
<!-- SECTION:ALTERNATIVES:END -->

