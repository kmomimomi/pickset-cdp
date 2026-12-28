---
updated_date: '2026-12-26T18:38:44Z'
id: decision-160
title: T56 import-linter の契約をパッケージ単位の9つにする
date: '2026-12-26T18:37:27Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-58（T56）

ファイルの移動で契約の対象が変わる。T52 で契約にしていない規則もあった。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
cli の逆 import の禁止に `tasks` を含める。「コアは tasks を import しない」を分ける。「Click を import するのは cli だけ」、`semantic_model` と `segment_spec` の依存禁止を新設する。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
`lint-imports` は9契約すべて維持された。

### 決定の関係

- この決定は decision-147（T52 import-linter の契約を tasks に合わせて直す）を一部を更新する。契約をパッケージ単位に書き直し、T52 の積み残しを足した
<!-- SECTION:CONSEQUENCES:END -->

