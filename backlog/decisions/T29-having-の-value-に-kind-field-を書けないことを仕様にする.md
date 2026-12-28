---
updated_date: '2026-12-26T18:38:28Z'
id: decision-128
title: 'T29 having の value に {kind: field} を書けないことを仕様にする'
date: '2026-12-26T18:37:07Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-28（T29）

仕様の Values は、having の value に {kind: field} を書けると読めた。実装は検査 9 で落としていた。右辺に列を書けると、0 行キーの判定が会員ごとに変わる。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
segment-spec.md の Having の Important Notes と検査 9 に「having の value には {kind: field} を書けない」を足す。仕様を実装に合わせる。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
having の右辺は定数になる。tests/test_resolver.py に N9hvr を足した。

### 決定の関係

- この決定は decision-127（T29 「同じ集合を返す」のは、移す部分と having の条件がそろうときに限る）に前提にされた。having の右辺が定数であることを導出に使う
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
population の列と、そこから一側へ辿った先の列に限って許す。セグメントを書く人が理解できなくなるため採らない。
<!-- SECTION:ALTERNATIVES:END -->

