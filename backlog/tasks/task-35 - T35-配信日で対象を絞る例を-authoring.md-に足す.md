---
id: TASK-35
title: T35 配信日で対象を絞る例を authoring.md に足す
status: To Do
assignee: []
created_date: '2026-12-26T18:16:33Z'
updated_date: '2026-12-28T07:13:24Z'
field_updated_at:
  labels: '2026-12-26T18:39:03.075Z'
  content: '2026-12-28T07:13:24.377Z'
labels:
  - wayfinder:task`（AFK）
milestone: m-1
dependencies:
  - TASK-43
references:
  - 利用ガイド
  - 仕様書
ordinal: 35000
workflow_history:
  - at: '2026-12-26T18:16:34Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

「配信日の『日』が 24〜28 のときだけ、会員 ID の末尾ごとに対象を出す」条件の書き方を、`docs/guide/authoring.md` に足す。T42 で Orchestration の責務と決まった場合は、このチケットを閉じて Out of scope に移す。T42 で仕様に入れないと決まった場合は、エスケープハッチの例として書く。

### 背景

T42 の背景を参照。例は T42 と同じ形（24〜28 日、末尾 1 桁を 2 値ずつ）にそろえる。

通販モデルの会員 ID は `M1`〜`M6` で、末尾で 10 通りに分けられない。例のデータでは、会員 ID の形を変える（`M0001` など）。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| エスケープハッチの式の意味は検査されない | `segment-spec.md` Escape Hatches | **検証しないと明記されている** |

### やること

1. T42 の決定に合わせて、通販モデルの抜粋で例を組む。
2. 一致しない日は 0 件になることを書く。
3. compile と DuckDB で結果を確かめる。DuckDB には `CURRENT_DATE` を固定する設定が無い。生成 SQL の `CURRENT_DATE` を `DATE '2026-10-23'` などに置き換えて実行する（T42 の背景の表は、この方法で確かめた）。T31 が閉じていれば、同じ方法でテストに足す。

---
元ファイル: `docs/wayfinder/tickets/T35-guide-delivery-day-gating.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 T42 の決定に合わせて、通販モデルの抜粋で配信日の例を組む（Orchestration の責務なら閉じて Out of scope へ、仕様に入れないならエスケープハッチの例）
- [ ] #2 一致しない日は 0 件になることを書く
- [ ] #3 CURRENT_DATE を日付リテラルに置き換えて、compile と DuckDB で結果を確かめる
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
