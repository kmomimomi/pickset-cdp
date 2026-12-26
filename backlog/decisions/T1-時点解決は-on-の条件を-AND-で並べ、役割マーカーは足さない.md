---
updated_date: '2026-12-26T18:37:36Z'
id: decision-14
title: T1 時点解決は on の条件を AND で並べ、役割マーカーは足さない
date: '2026-12-26T18:35:54Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-7（T1）

SCD の期間結合に、別の宣言が必要かを決める必要があった。pickset には MetricFlow の `metric_time` にあたるものが無い。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
`on` の条件をそのまま AND で並べて `LEFT JOIN` する。`ASOF JOIN` は正規形にしない。`VALID_TO` が NULL のときもツール側では何もしない。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
時点の選択は関係の宣言が固定する。`many_to_one` の宣言が、有効期間が重ならないという約束になる。`VALID_TO` が NULL の最新バージョンは結合から外れるので、データモデル側で対処する。

### 決定の関係

- この決定は decision-4（R2 調査結論: 時点解決は on の範囲条件で妥当であり、ASOF JOIN は正規形にしない）を前提にする。R2 の調査結論に沿って範囲条件 JOIN を採った。
- この決定は decision-16（T2 到達列は 2 部ドット <データセット id>.<field 名> で参照する）に前提にされた。時点解決を on に書く決定に依拠し、仕様側に時点を書かない
- この決定は decision-113（T25 既存の制約をガイドに集め、4 項目を足す）に前提にされた。時点解決と `VALID_TO` の制約を載せた
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
MetricFlow の `validity_params` は採らない。`is_time` の読み取り、役割の宣言、時点を問い側から渡す仕組みの 3 つが必要になる。`ASOF JOIN` は無い dialect があり、不等号を 1 本しか受けず、tie が非決定的である。
<!-- SECTION:ALTERNATIVES:END -->

