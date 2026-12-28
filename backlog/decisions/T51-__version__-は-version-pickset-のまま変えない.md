---
updated_date: '2026-12-26T18:38:33Z'
id: decision-138
title: T51 __version__ は version("pickset") のまま変えない
date: '2026-12-26T18:37:13Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-53（T51）

`__version__` は `importlib.metadata.version("pickset")` で読んでいた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`__version__ = version("pickset")` のままにする。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
インストール済みのメタデータから読むので、版を手で書く場所が無い。
<!-- SECTION:CONSEQUENCES:END -->

