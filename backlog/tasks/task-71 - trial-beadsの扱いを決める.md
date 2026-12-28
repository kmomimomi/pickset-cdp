---
id: TASK-71
title: trial/beadsの扱いを決める
status: 対応待ち
assignee: []
created_date: '2026-12-28T03:36:24Z'
updated_date: '2026-12-28T06:22:28Z'
field_updated_at:
  content: '2026-12-28T06:22:28.643Z'
  status: '2026-12-28T06:22:28.643Z'
labels: []
dependencies: []
ordinal: 71000
workflow_history:
  - at: '2026-12-28T03:36:25Z'
    status: To Do
  - at: '2026-12-28T06:22:28Z'
    from: To Do
    status: 対応待ち
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Backlog.md を main に採用した。trial/beads の worktree には未コミットの変更がある。版管理プロセスの実験ブランチの手順で判断する。期限は2027-01-04。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 発注者が不採用か延長を決めた
- [ ] #2 【下書き・発注者チェック待ち】不採用の場合は archive/trial-beads タグを打ち、ブランチと worktree を削除する。未コミットの変更の扱いを記録する
- [ ] #3 【下書き・発注者チェック待ち】延長の場合は新しい期限をチケットに記録する
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
ネクストアクション: 発注者が受け入れ条件の下書き（【下書き・発注者チェック待ち】の項目）と、既存の項目をチェックして承認する。
<!-- SECTION:NOTES:END -->
