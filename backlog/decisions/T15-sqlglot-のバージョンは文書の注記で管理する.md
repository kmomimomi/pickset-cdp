---
updated_date: '2026-12-26T18:38:09Z'
id: decision-89
title: T15 sqlglot のバージョンは文書の注記で管理する
date: '2026-12-26T18:36:41Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-13（T15）

チケット時点ではPythonの依存を固定するファイルがなかった。実装はマップの範囲外だった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
test-cases.md に、30.18.0で検証済みでマイナー版が変わったら出力を再確認する、と書く。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
30.19.0との出力差は観測していない。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
固定ファイルを作る案。このマップでは実行可能な固定ファイルを作らない。
<!-- SECTION:ALTERNATIVES:END -->

