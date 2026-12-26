---
updated_date: '2026-12-26T18:38:09Z'
id: decision-88
title: T15 期待SQLはケースIDごとの別ファイルに置く
date: '2026-12-26T18:36:41Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-13（T15）

qualify 後のSQLは複数行で、表セルに収まらない。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
docs/test-plan/golden/<ID>.sql に正規化済みの文字列を置く。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
G5のようにG11に含まれるケースはファイルを作らない。現在のリポジトリでは tests/golden/ にある。

### 決定の関係

- この決定は decision-94（T19 識別子ハッシュは commit しないスクリプトで計算する）に前提にされた。期待SQLの配置を使い、入力YAMLを同じ場所に置いた
- この決定は decision-119（T26 golden の dialect 分割は想定だけを残す）に前提にされた。現行の配置を維持した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
test-cases.md の表セルに書く案。長いSQLが収まらない。
<!-- SECTION:ALTERNATIVES:END -->

