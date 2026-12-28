---
id: TASK-72
title: Definition of Done の共通項目案を承認する
status: 対応待ち
assignee: []
created_date: '2026-12-28T06:59:21Z'
updated_date: '2026-12-28T06:59:27Z'
field_updated_at:
  content: '2026-12-28T06:59:27.755Z'
labels: []
dependencies: []
documentation:
  - doc-1
ordinal: 72000
workflow_history:
  - at: '2026-12-28T06:59:22Z'
    status: 対応待ち
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Pickset のテスト基準になる definition_of_done の共通項目を、発注者が承認する。下書きは doc-1（backlog/docs/Definition-of-Done-共通項目の下書き.md）。

## 共通項目の案

1. 受け入れ条件をすべて確認した
2. uv run pytest、uv run ruff check、uv run lint-imports、uv run ty check、backlog doctor が成功する
3. 決定を伴う場合は、決定と理由を Final Summary か backlog decision に記録した（チケット本文の「Resolution」は Final Summary に書く）
4. Final Summary に、変更点、理由、実行した確認と結果、申し送りを書いた
5. 未回答の質問が無い
6. 残った問題を新しいチケットにした
7. 工場長が受入試験のケースを消化し、受入OKにした

main へのマージ、push、CI の成功は含めない。マージの条件が DoD の全チェックを求めるためである。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 発注者が共通項目案を確認し、承認または修正指示をCommentに残すこと。クローズをもって承認とし、承認後に definition_of_done へ設定する
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
ネクストアクション: 発注者（トモミ）が共通項目案を確認し、承認または修正指示を Comment に残す。承認ならチケットをクローズする。クローズ後に班長が definition_of_done へ設定する。
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
承認待ち。definition_of_done はまだ設定していない。
<!-- SECTION:FINAL_SUMMARY:END -->
