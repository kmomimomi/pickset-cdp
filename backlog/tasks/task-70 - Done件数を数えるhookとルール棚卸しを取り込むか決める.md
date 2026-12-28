---
id: TASK-70
title: Done件数を数えるhookとルール棚卸しを取り込むか決める
status: 対応待ち
assignee: []
created_date: '2026-12-28T03:36:23Z'
updated_date: '2026-12-28T06:22:27Z'
field_updated_at:
  content: '2026-12-28T06:22:27.960Z'
  status: '2026-12-28T06:22:27.960Z'
labels: []
dependencies: []
ordinal: 70000
workflow_history:
  - at: '2026-12-28T03:36:24Z'
    status: To Do
  - at: '2026-12-28T06:22:27Z'
    from: To Do
    status: 対応待ち
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
trial/backlog-md の worktree に未コミットで残っている。対象は .claude/settings.json、backlog/config.yml、backlog/hooks/、backlog/rule-review/、groma の pickset-count-done。main には入っていないので、main で Done にしたチケットは数えられない。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 取り込むか破棄するかを発注者が決めた
- [ ] #2 【下書き・発注者チェック待ち】取り込む場合は対象ファイルを main にマージし、main で Done にしたチケットが数えられることを確認する
- [ ] #3 【下書き・発注者チェック待ち】破棄する場合は対象の未コミット変更が worktree に残っていないことを確認する
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
ネクストアクション: 発注者が受け入れ条件の下書き（【下書き・発注者チェック待ち】の項目）と、既存の項目をチェックして承認する。
<!-- SECTION:NOTES:END -->
