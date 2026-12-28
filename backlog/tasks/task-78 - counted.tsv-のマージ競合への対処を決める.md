---
id: TASK-78
title: counted.tsv のマージ競合への対処を決める
status: 対応待ち
assignee: []
created_date: '2026-12-28T07:45:37Z'
updated_date: '2026-12-28T07:45:48Z'
field_updated_at:
  content: '2026-12-28T07:45:48.135Z'
labels: []
dependencies: []
ordinal: 78000
workflow_history:
  - at: '2026-12-28T07:45:38Z'
    status: 対応待ち
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
TASK-70 で見つかった。counted.tsv は各 worktree の Done や Stop hook で追記されるため、並行するブランチのマージで競合する可能性がある。競合マーカーが残ると count-done.py はエラーになる可能性がある (未試験)。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 【下書き・発注者チェック待ち】競合を防ぐ方法か、競合したときの直し方を決めて記録する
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
