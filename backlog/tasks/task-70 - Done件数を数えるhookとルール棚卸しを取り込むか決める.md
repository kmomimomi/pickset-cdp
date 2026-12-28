---
id: TASK-70
title: Done件数を数えるhookとルール棚卸しを取り込むか決める
status: In Progress
assignee:
  - '@職人-70'
created_date: '2026-12-28T03:36:23Z'
updated_date: '2026-12-28T07:13:30Z'
field_updated_at:
  status: '2026-12-28T07:13:09.529Z'
  assignee: '2026-12-28T07:13:09.530Z'
  content: '2026-12-28T07:13:30.145Z'
labels: []
dependencies: []
ordinal: 70000
workflow_history:
  - at: '2026-12-28T03:36:24Z'
    status: To Do
  - at: '2026-12-28T06:22:27Z'
    from: To Do
    status: 対応待ち
  - at: '2026-12-28T07:12:58Z'
    checked: {ac: [1]}
  - at: '2026-12-28T07:13:09Z'
    from: 対応待ち
    status: In Progress
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
trial/backlog-md の worktree に未コミットで残っている。対象は .claude/settings.json、backlog/config.yml、backlog/hooks/、backlog/rule-review/、groma の pickset-count-done。main には入っていないので、main で Done にしたチケットは数えられない。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 取り込むか破棄するかを発注者が決めた
- [ ] #2 取り込む場合は対象ファイルを main にマージし、main で Done にしたチケットが数えられることを確認する
- [ ] #3 破棄する場合は対象の未コミット変更が worktree に残っていないことを確認する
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
created: 2026-12-28T07:02:12Z

---

受け入れ条件#1の回答です。取り込んでおいてください。
2と3の条件は承認します。それで進めてください。

---

author: @班長
created: 2026-12-28T07:12:58Z

---

発注者が 2026-12-28 の Comment で取り込みを決め、条件 #2 と #3 を承認した。

---
<!-- COMMENTS:END -->
