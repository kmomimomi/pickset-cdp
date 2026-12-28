---
updated_date: '2026-12-26T18:38:10Z'
id: decision-92
title: T17 テスト用 semantic model は単一のまま拡張する
date: '2026-12-26T18:36:43Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-15（T17）

到達、SCD時点解決、多段キー解決、経路の形、id と name の分離を書けるモデルが要る。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
5データセットを追加し、rental_count に default_value: 0 を足す。fact_payments は id: fact_payments、name: 決済 にする。新データセット向けのメトリックはT18とT22で足す。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Addendum（T18作業時）で dim_prefecture と dim_members.PREFECTURE_ID を追加した。Addendum（T22作業時）で fact_rental_shipments を追加した。

### 決定の関係

- この決定は decision-2（C2 集約サブセグメントは LEFT JOIN の 1 テンプレートにし、0 行キーは default_value の宣言で扱う）を前提にする。default_value 宣言の規則に合わせて rental_count を直した
- この決定は decision-82（T13 DateTime / DateTimeTz の境界確認用 golden case を追加する）を前提にする。追加済みの ACCOUNT_CREATED_AT をそのまま使う
- この決定は decision-93（T18 観点軸を3本足し、経路の形とは分けて管理する）に前提にされた。拡張したモデルを使い、不足分の dim_prefecture を追加させた
- この決定は decision-105（T22 経路の形を軸 N にし、5 パターンを Golden 3 件と Negative 2 件にする）に一部を更新された。テスト用モデルに `fact_rental_shipments` を追加した
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
ケース群ごとにモデルを分ける案。test-cases.md の単一モデル宣言と、T18・T22の前提を維持するため採らない。
<!-- SECTION:ALTERNATIVES:END -->

