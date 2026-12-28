---
id: TASK-68
title: why-this-test-structure.mdの古い記述を直す
status: In Progress
assignee:
  - '@職人-68'
created_date: '2026-12-28T03:36:22Z'
updated_date: '2026-12-28T07:13:29Z'
field_updated_at:
  status: '2026-12-28T07:13:08.723Z'
  assignee: '2026-12-28T07:13:08.723Z'
  content: '2026-12-28T07:13:29.784Z'
labels: []
dependencies: []
ordinal: 68000
workflow_history:
  - at: '2026-12-28T03:36:23Z'
    status: To Do
  - at: '2026-12-28T06:22:26Z'
    from: To Do
    status: 対応待ち
  - at: '2026-12-28T07:13:08Z'
    from: 対応待ち
    status: In Progress
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
「CI は置かない」などの記述が現状と合わない。TASK-67の対象外だった。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 現状と一致している
- [ ] #2 why-this-test-structure.md の CI の記述が .github/workflows の内容と一致する
- [ ] #3 テストの構成と件数の記述が tests/ の実際の内容と一致し、test-structure.md と矛盾しない
- [ ] #4 直した箇所と根拠を Final Summary に一覧で書く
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
created: 2026-12-28T06:59:28Z

---

この受け入れ条件の通りではあるんですけど、ただ、この「現状と一致している」が何を指すのかは、発注者に対して説明してくださいね。

---

author: @班長
created: 2026-12-28T07:12:58Z

---

発注者が 2026-12-28 の Comment で受け入れ条件を承認した。「現状と一致している」が何を指すかを発注者に説明する。説明: CI の記述が .github/workflows の内容と同じで、テストの構成と件数の記述が tests/ の中身と同じであること。

---
<!-- COMMENTS:END -->
