---
updated_date: '2026-12-26T18:38:34Z'
id: decision-140
title: T51 test_version を削除する
date: '2026-12-26T18:37:14Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-53（T51）

`--version` の出力を `__version__` と比べるだけのテストがあった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`test_version` を削除する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
`--version` の終了コード0と、sqlglot の版の表示を、テストで見なくなる。
<!-- SECTION:CONSEQUENCES:END -->

