---
id: TASK-34
title: T34 relative_date の基準日を authoring.md に書く
status: To Do
assignee: []
created_date: '2026-12-26T18:16:33Z'
updated_date: '2026-12-28T07:13:24Z'
field_updated_at:
  labels: '2026-12-26T18:39:02.697Z'
  content: '2026-12-28T07:13:24.031Z'
labels:
  - wayfinder:task`（AFK）
milestone: m-1
dependencies:
  - TASK-42
references:
  - 利用ガイド
  - 仕様書
ordinal: 34000
workflow_history:
  - at: '2026-12-26T18:16:33Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`relative_date` の `offset` が何日から数えるかを、`docs/guide/authoring.md` に書く。書く内容は T41 の決定で変わる。

### 背景

配信日が実行日の翌日になる運用では、セグメントの名前と条件の値が 1 日ずれやすい。名前の `N-30日以内` は、値では「29 日前〜0 日前」になる。名前の `N-14～N-28日` は「13〜27 日前」になる。マーケターは配信日から数えた日数を名前に書く。条件の値は実行日から数える。

pickset の `relative_date` は `CURRENT_DATE` だけを基準にする（`segment-spec.md` の Values）。マーケターが配信日から数えると、同じずれが起きる。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 名前の `N-k日` は値の「k−1 日前」である | どの文書にも書かれていない | **未検査。** 一般的なユースケースについての仮説 |
| `relative_date` の基準は `CURRENT_DATE` だけである | `segment-spec.md` Values の Important Notes | **未検査。** 仕様の定義で、専用の検査は無い |

### やること

1. T41 の決定に合わせて、基準日と `offset` の数え方を書く。「配信日の N 日前」を書きたいときの `offset` を、例で示す。境界の `gt` と `gte` の選び方も一緒に書く。1 日のずれは、境界の選び方でも生じたり消えたりする。たとえば `authoring-tutorial.md` の手順 4 は `gt` と `offset: -90` で書いており、`Date` 型の列では「89 日前〜今日」になる。
2. `authoring-tutorial.md` の「90 日」の手順にも、同じ説明が要るかを確かめる。
3. compile と DuckDB で結果を確かめる。T31 が閉じていれば、テストに足す。

---
元ファイル: `docs/wayfinder/tickets/T34-guide-relative-date-base.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 T41 の決定に合わせて、基準日、offset の数え方、gt と gte の選び方を authoring.md に例で書く
- [ ] #2 authoring-tutorial.md の「90 日」の手順にも同じ説明が要るか確かめる
- [ ] #3 compile と DuckDB で結果を確かめる（T31 が閉じていればテストに足す）
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 受け入れ条件をすべて確認した
- [ ] #2 uv run pytest、uv run ruff check、uv run lint-imports、uv run ty check、backlog doctor が成功する
- [ ] #3 決定を伴う場合は、決定と理由を Final Summary か backlog decision に記録した（チケット本文の「Resolution」は Final Summary に書く）
- [ ] #4 Final Summary に、変更点、理由、実行した確認と結果、申し送りを書いた
- [ ] #5 未回答の質問が無い
- [ ] #6 残った問題を新しいチケットにした
- [ ] #7 工場長が受入試験のケースを消化し、受入OKにした
<!-- DOD:END -->
