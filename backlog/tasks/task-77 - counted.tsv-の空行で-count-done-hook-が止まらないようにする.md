---
id: TASK-77
title: counted.tsv の空行で count-done hook が止まらないようにする
status: 対応待ち
assignee: []
created_date: '2026-12-28T07:45:36Z'
updated_date: '2026-12-28T07:45:47Z'
field_updated_at:
  content: '2026-12-28T07:45:47.611Z'
labels: []
dependencies: []
ordinal: 77000
workflow_history:
  - at: '2026-12-28T07:45:37Z'
    status: 対応待ち
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
TASK-70 の受入試験で見つかった。backlog/rule-review/counted.tsv に空行があると backlog/hooks/count-done.py が IndexError で止まり、Done の件数が記録されない。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 【下書き・発注者チェック待ち】counted.tsv に空行があっても count-done.py がエラーにならず、件数が正しく数えられる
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
ネクストアクション: 発注者が受け入れ条件の下書きを確認して承認する。
<!-- SECTION:NOTES:END -->
