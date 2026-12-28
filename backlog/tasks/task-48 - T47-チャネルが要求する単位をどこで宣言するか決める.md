---
id: TASK-48
title: T47 チャネルが要求する単位をどこで宣言するか決める
status: To Do
assignee: []
created_date: '2026-12-26T18:16:42Z'
updated_date: '2026-12-28T07:13:27Z'
field_updated_at:
  labels: '2026-12-26T18:39:07.785Z'
  content: '2026-12-28T07:13:27.678Z'
labels:
  - wayfinder:grilling
milestone: m-2
dependencies: []
references:
  - アーキテクチャ文書と用語集
  - 仕様書
ordinal: 48000
workflow_history:
  - at: '2026-12-26T18:16:43Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

アプリ Push は `user_id`、SMS は `contract_id` を要求する。この「チャネルが要求する単位」を、どこに宣言するか。

### 背景

候補は 3 つある。

| 候補 | 内容 |
| --- | --- |
| semantic model | コミュニケーション単位とそのキーを、データセットの列として宣言する |
| セグメントの出力契約 | セグメントが出す `delivery_key` の単位を宣言する |
| オーケストレーションのチャネル定義 | チャネルごとに、必要な単位を宣言する。本リポジトリの外 |

オーケストレーションがチャネル定義を持つ場合、契約の側には「どの単位のキーを出せるか」を表す情報が要る。これを決めると、`delivery_key` の中身が決まる。

配信先を選ぶ規則（代表契約など）は、オーケストレーションが持つ。契約の側には、規則が参照する列（`is_primary_contract`）が、semantic model にあることだけを求める。規則の記述形式は決めない。

### 決めること

1. 宣言場所を 3 候補から選ぶか、組み合わせるか。
2. `delivery_key` は、セグメントが出力する列か、オーケストレーションが後で付ける列か。
3. 1 つのセグメントが、複数のチャネル（`user_id` と `contract_id`）へ出せることを、契約でどう表すか。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| `delivery_key` は予約済みで、`population_key` とは別の列名である | `CONTEXT.md` の delivery_key の項 | 未検査。実装に使う箇所が無い |
| `output-contract.md` は未作成である | `docs/spec/` に無い。T16（TASK-14）、T19（TASK-17） が参照している | 未検査 |

### やること

1. 上の 3 点を grilling で決める。
2. 決定を Resolution に書く。

---
元ファイル: `docs/wayfinder/tickets/T47-delivery-unit-declaration.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 チャネルが要求する単位の宣言場所を決める（semantic model、セグメントの出力契約、オーケストレーションのチャネル定義、またはその組み合わせ）
- [ ] #2 delivery_key はセグメントが出力する列か、オーケストレーションが後で付ける列かを決める
- [ ] #3 1つのセグメントが複数のチャネル（user_id と contract_id）へ出せることを、契約でどう表すか決める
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
