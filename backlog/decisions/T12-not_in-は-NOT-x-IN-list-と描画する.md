---
updated_date: '2026-12-26T18:38:00Z'
id: decision-70
title: T12 not_in は NOT x IN (list) と描画する
date: '2026-12-26T18:36:30Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-10（T12）

sqlglot に NOT IN 専用のASTノードはなく、NOT x IN (list) の語順で出力する。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
NOT x IN (list) を正規形にする。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
単一 dialect 前提の決定である。複数 dialect 対応では変わりうる。

### 決定の関係

- この決定は decision-118（T26 op の対応表は 1 列のままにし、dialect 依存の論点を注記する）に前提にされた。`NOT IN` の語順の論点を注記に含めた
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
x NOT IN (list) の語順にする案。専用の文字列テンプレートを作るコストに見合わない。
<!-- SECTION:ALTERNATIVES:END -->

