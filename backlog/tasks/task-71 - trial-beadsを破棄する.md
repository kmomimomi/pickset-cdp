---
id: TASK-71
title: trial/beadsを破棄する
status: In Progress
assignee:
  - '@職人-71'
created_date: '2026-12-28T03:36:24Z'
updated_date: '2026-12-28T07:13:30Z'
field_updated_at:
  status: '2026-12-28T07:13:10.403Z'
  assignee: '2026-12-28T07:13:10.403Z'
  content: '2026-12-28T07:13:30.481Z'
labels: []
dependencies: []
ordinal: 71000
workflow_history:
  - at: '2026-12-28T03:36:25Z'
    status: To Do
  - at: '2026-12-28T06:22:28Z'
    from: To Do
    status: 対応待ち
  - at: '2026-12-28T07:13:03Z'
    checked: {ac: [1]}
  - at: '2026-12-28T07:13:10Z'
    from: 対応待ち
    status: In Progress
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Backlog.md を main に採用した今の状態で進むと発注者が決めた。版管理プロセスの不採用の手順で trial/beads を破棄する。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 発注者が不採用を決めた
- [ ] #2 archive/trial-beads タグを打ち、ブランチと worktree を削除する。未コミットの変更の扱いを記録する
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

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
ネクストアクション: 班長が割り当てた職人が作業する。
<!-- SECTION:NOTES:END -->

## Comments

<!-- COMMENTS:BEGIN -->
created: 2026-12-28T07:03:55Z

---

このチケットは「Trial/Beadsの破棄」についてのチケットとしてください。
結論として、Backlog.mdの今のこのMainマージされた状態で進みたいです。

---

author: @班長
created: 2026-12-28T07:13:03Z

---

発注者が 2026-12-28 の Comment で破棄を決めた。指示に合わせて題と条件を直した。延長の条件は不要になったので削除した。

---
<!-- COMMENTS:END -->
