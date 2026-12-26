---
updated_date: '2026-12-26T18:37:40Z'
id: decision-23
title: T3 事前集約は最終ホップの to 側の列で GROUP BY する
date: '2026-12-26T18:36:00Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-29（T3）

dataset が population_key の列を持たない場合、明細から伝票、会員のように 2 ホップ以上でキーを解決する。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
GROUP BY には、最終ホップの to 側データセットの列を置く。population は内側で参照しない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
外側の LEFT JOIN は、この列を k0 として結合する。

### 決定の関係

- この決定は decision-2（C2 集約サブセグメントは LEFT JOIN の 1 テンプレートにし、0 行キーは default_value の宣言で扱う）を前提にする。population への LEFT JOIN という外側の形を前提に、内側を決めた
- この決定は decision-25（T3 1 ホップと多段で事前集約の形を分けない）に前提にされた。population を内側で参照しないことに基づく
- この決定は decision-100（T21 重複期間の影響は 3 場面で整理する）に前提にされた。キー解決が常に集約を伴う正規形に依拠する
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
population 側の列を GROUP BY に置く。
<!-- SECTION:ALTERNATIVES:END -->

