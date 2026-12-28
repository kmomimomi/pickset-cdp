---
id: TASK-76
title: ルール棚卸しの通知に気づく手順を決める
status: 対応待ち
assignee: []
created_date: '2026-12-28T07:22:03Z'
labels: []
dependencies: []
ordinal: 76000
workflow_history:
  - at: '2026-12-28T07:22:03Z'
    status: 対応待ち
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
TASK-70 の試験で、backlog task edit で10件目を Done にしても通知の文が画面に出なかった。backlog/rule-review/notices.md を誰がいつ確認するかも決まっていない。counted.tsv は Done のたびに変わるため、コミットの扱いも決める。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 【下書き・発注者チェック待ち】notices.md を確認する担当とタイミングを文書に書く
- [ ] #2 【下書き・発注者チェック待ち】counted.tsv の変更をいつコミットするかを文書に書く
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
