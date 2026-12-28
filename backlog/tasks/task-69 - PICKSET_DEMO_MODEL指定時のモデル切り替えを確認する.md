---
id: TASK-69
title: PICKSET_DEMO_MODEL指定時のモデル切り替えを確認する
status: 対応待ち
assignee: []
created_date: '2026-12-28T03:36:23Z'
updated_date: '2026-12-28T06:22:27Z'
field_updated_at:
  content: '2026-12-28T06:22:27.285Z'
  status: '2026-12-28T06:22:27.285Z'
labels: []
dependencies: []
ordinal: 69000
workflow_history:
  - at: '2026-12-28T03:36:23Z'
    status: To Do
  - at: '2026-12-28T06:22:27Z'
    from: To Do
    status: 対応待ち
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
指定すると --model が2回渡る。後ろの指定が効くことを、claude を実際に起動して確認していない（TASK-66）。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 指定したモデルで起動することを確認した
- [ ] #2 【下書き・発注者チェック待ち】PICKSET_DEMO_MODEL に既定と異なるモデルを指定して claude を実際に起動し、そのモデルで応答することを確認する
- [ ] #3 【下書き・発注者チェック待ち】実行したコマンドと、使われたモデル名を示す出力を Final Summary に書く
- [ ] #4 【下書き・発注者チェック待ち】指定が効かない場合は、修正して再確認するか、修正のチケットを起票する
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
ネクストアクション: 発注者が受け入れ条件の下書き（【下書き・発注者チェック待ち】の項目）と、既存の項目をチェックして承認する。
<!-- SECTION:NOTES:END -->
