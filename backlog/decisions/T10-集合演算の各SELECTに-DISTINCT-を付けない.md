---
updated_date: '2026-12-26T18:37:56Z'
id: decision-61
title: T10 集合演算の各SELECTに DISTINCT を付けない
date: '2026-12-26T18:36:24Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-8（T10）

ALLなしの UNION / INTERSECT / EXCEPT は結果の重複を除く。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
サブセグメントと内部ノードのSELECTに防御的な DISTINCT を足さない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
到達JOINで population の行が増えた場合の宣言違反を、DISTINCTで隠さない。

### 決定の関係

- この決定は decision-66（T11 属性サブセグメントに DISTINCT を付けない）に前提にされた。T10が残した到達JOINの重複の扱いを決めた
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
各SELECTに DISTINCT を足す案。宣言違反が表に出なくなるため採らない。
<!-- SECTION:ALTERNATIVES:END -->

