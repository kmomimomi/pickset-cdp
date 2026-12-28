---
id: TASK-74
title: 仕様と実装が食い違う検査の扱いを決める
status: 対応待ち
assignee: []
created_date: '2026-12-28T07:22:01Z'
labels: []
dependencies: []
ordinal: 74000
workflow_history:
  - at: '2026-12-28T07:22:02Z'
    status: 対応待ち
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
TASK-68 と TASK-60 の調査で見つかった。(1) 仮の番号の検査14が docs/spec/semantic-model.md に無い。(2) 集約関数を含む DELETE 文をメトリック式に書くと検査12を通る。(3) 仕様は field の expression を単純な列参照のみとするが、コードは検査していない。
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 【下書き・発注者チェック待ち】3件それぞれについて、仕様と実装のどちらを正とするか決める
- [ ] #2 【下書き・発注者チェック待ち】決定に合わせて直すか、直すチケットを起票する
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
