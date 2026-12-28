---
updated_date: '2026-12-26T18:38:12Z'
id: decision-95
title: T19 qualify に渡す直前に識別子の引用符を外す
date: '2026-12-26T18:36:45Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-17（T19）

引用符付きの識別子は qualify で小文字化されないことを実測した。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
中間SQLは引用符付きで書き、qualify に渡す直前に全て外す。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
T15が想定した全部小文字の golden file になる。

### 決定の関係

- この決定は decision-86（T15 golden比較は qualify 後の文字列一致にする）を一部を更新する。比較手順に、qualify の前に引用符を外す処理を追加した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
引用符を付けたまま渡すと小文字化が働かない。
<!-- SECTION:ALTERNATIVES:END -->

