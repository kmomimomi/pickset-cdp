---
id: TASK-79
title: archive/trial-beads タグを push するか決める
status: 対応待ち
assignee: []
created_date: '2026-12-28T07:45:38Z'
updated_date: '2026-12-28T07:45:48Z'
field_updated_at:
  content: '2026-12-28T07:45:48.707Z'
labels: []
dependencies: []
ordinal: 79000
workflow_history:
  - at: '2026-12-28T07:45:38Z'
    status: 対応待ち
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
TASK-71 で見つかった。不採用にした trial/beads の内容はタグ archive/trial-beads (afa5b2e) にだけ残るが、タグはローカルにしかない。このリポジトリは公開されている。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 【下書き・発注者チェック待ち】タグを push するかローカルだけに置くかを決め、決定どおりの状態を git ls-remote --tags origin で確認する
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
