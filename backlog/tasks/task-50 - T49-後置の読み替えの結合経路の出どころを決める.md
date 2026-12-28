---
id: TASK-50
title: T49 後置の読み替えの結合経路の出どころを決める
status: To Do
assignee: []
created_date: '2026-12-26T18:16:44Z'
updated_date: '2026-12-28T07:13:28Z'
field_updated_at:
  labels: '2026-12-26T18:39:08.567Z'
  content: '2026-12-28T07:13:28.396Z'
labels:
  - wayfinder:grilling
milestone: m-2
dependencies:
  - TASK-47
  - TASK-48
references:
  - 仕様書
ordinal: 50000
workflow_history:
  - at: '2026-12-26T18:16:44Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

後置の読み替え（例: `contract_id` → 持ち主の `user_id`）は、対応表を結合する。この結合経路を、オーケストレーションはどこから得るか。

### 背景

配信先を人にする後置の SQL は、`user_contract_link` を結合する。

```sql
with target as (上のSQL)
select user_id
from target
left join user_contract_link using (contract_id)
```

オーケストレーションがこの結合を作るには、対応表と結合キーを知る必要がある。候補は 3 つある。

| 候補 | 内容 |
| --- | --- |
| semantic model を読む | 関係（relationships）を辿って経路を求める。オーケストレーションが semantic model に依存する |
| 契約に載せる | オーサリングが「この単位からこの単位への読み替え」を出力する |
| オーケストレーションが別に持つ | 独自の対応表定義を持つ。二重管理になる |

後置の読み替えで、1 対多になる向き（`user_id` → その人の全契約）は、受信者が増える。fan-out の扱いも、ここで決める。

### 決めること

1. 3 候補のどれか。
2. 読み替えで 0 件、複数件になるときの契約。
3. 経路が複数あるとき（例: 契約の持ち主と、支払者）、どれを使うか。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 到達できる経路の形は (1:N)* → (N:1)* である | `docs/spec/semantic-model.md` | 検査で保証される |
| 関係の cardinality は申告を信用する | どの文書にも書かれていない | **未検査** |

### やること

1. 上の 3 点を grilling で決める。
2. 決定を Resolution に書く。

---
元ファイル: `docs/wayfinder/tickets/T49-postfix-join-path.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 後置の読み替えの結合経路の出どころを決める（semantic model を読む、契約に載せる、オーケストレーションが別に持つ）
- [ ] #2 読み替えの結果が0件、複数件になるときの契約を決める（1対多の向きは受信者が増える）
- [ ] #3 経路が複数あるとき（例: 契約の持ち主と支払者）、どれを使うか決める
- [ ] #4 決定を Resolution に書く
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
