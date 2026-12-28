---
updated_date: '2026-12-26T18:38:20Z'
id: decision-112
title: T25 列を population に寄せるかはガイドで決めない
date: '2026-12-26T18:36:56Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-24（T25）

寄せると起点の選択が消える。一方で再計算が要り、SCD の時点解決が効かなくなる。どちらが適切かは組織で変わる。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
判断材料だけを示す。列を、別テーブルの属性・履歴を持つ属性・全期間の集計・最後の日付・期間を区切った集計の 5 種類に分ける。種類ごとに寄せる前後の YAML を並べる。寄せた列と元の関係は両方宣言してよい。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
両方宣言しても検査 8 に当たらない（1 つのモデルで compile して確認）。寄せた値は鮮度の分だけ元とずれる。Resolution の表は指針を「推奨として書く」とも記す。これは「推奨はしない」という本文と食い違う。
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
特定の寄せ方を推奨する: ツール側では適否を決められない。
<!-- SECTION:ALTERNATIVES:END -->

