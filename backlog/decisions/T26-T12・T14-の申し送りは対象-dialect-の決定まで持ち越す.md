---
updated_date: '2026-12-26T18:38:24Z'
id: decision-121
title: T26 T12・T14 の申し送りは対象 dialect の決定まで持ち越す
date: '2026-12-26T18:37:02Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-25（T26）

`ilike` の書き換え、`not_in` の語順、`EXCEPT` → `NOT EXISTS`、`ASOF JOIN` の再検討が送られていた。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
将来の dialect 対応チケットに持ち越す。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
投入先の warehouse が決まるまで判断しない。

### 決定の関係

- この決定は decision-74（T12 ilike は ILIKE のまま描画する）を前提にする。`ilike` をそのまま描画する判断を維持した
- この決定は decision-83（T14 最適化は実行計画への効果で候補ごとに判断する）を前提にする。却下・保留した候補の再検討を持ち越した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
今判断する: 新しい判断材料が無い。
<!-- SECTION:ALTERNATIVES:END -->

