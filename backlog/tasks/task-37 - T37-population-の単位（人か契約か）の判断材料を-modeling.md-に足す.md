---
id: TASK-37
title: T37 population の単位（人か契約か）の判断材料を modeling.md に足す
status: To Do
assignee: []
created_date: '2026-12-26T18:16:35Z'
updated_date: '2026-12-28T07:13:24Z'
field_updated_at:
  labels: '2026-12-26T18:39:03.864Z'
  content: '2026-12-28T07:13:24.797Z'
labels:
  - wayfinder:task`（HITL。下の「ユーザーに確かめること」を聞く）
milestone: m-1
dependencies: []
references:
  - 利用ガイド
  - 仕様書
  - resolver
ordinal: 37000
workflow_history:
  - at: '2026-12-26T18:16:35Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

1 人が複数の契約を持つ業種で、population を人の単位にするか、契約の単位にするか。`docs/guide/modeling.md` の「population を宣言する」に、判断の材料を足す。決めるのはデータチームである。

### 背景

1 人が複数の契約を持つ業種では、受信者の親モデルが契約と人に分かれやすい。条件に使える関連テーブルの範囲が、親モデルごとに変わる。出力のキーで分けると、単位は次の 2 つになる。

| 単位 | 例 |
| --- | --- |
| 契約（回線） | 契約コード。顧客情報は 1 契約 1 行 |
| 人 | 会員 ID。配信履歴、決済履歴、行動ログは人に付く |

起きやすいことは 3 つある。

- 同じ条件を、親モデルだけ替えて複製する。
- 人の単位で出すときに、同じ人が複数行に出ないよう「1 人 1 行に絞る」Trait（`ROW_NUMBER() OVER (PARTITION BY …) = 1`）を使う。
- 単位が違う部品は流用できない。

### 確かめたこと

レビューで、小さなモデルを使って次の 3 点を確かめた。

| 確かめたこと | 結果 |
| --- | --- |
| 1 つのモデルに population を 2 つ宣言し、契約 → 会員の関係でつなぐ | モデル全体が semantic-model の検査 8 で落ちる。2 つの population は、関係でつながない限り並べて宣言できる |
| 契約を population にし、人に付く注文を `attribute_subsegment` で使う（`fact_orders.AMOUNT`） | segment-spec の検査 15 で落ちる。契約 → 会員（一側へ）→ 注文（多側へ）は、経路の形 `(1:N)* → (N:1)*` を満たさない |
| 契約を population にし、`aggregate_subsegment` の `dataset: fact_orders` を書く | segment-spec の検査 7 で落ちる。「fact_orders から population dim_accounts へ、一側へ（N:1）のホップだけの経路がありません」 |

つまり、契約を population にすると、人に付く履歴を条件に使えない。

`population_key` があるので、生成 SQL は 1 人 1 行に絞る処理を自分で持つ。ただし、一側へのホップの結合相手が 1 行に決まらない宣言（有効期間が重なる履歴など）では、キーが重複しうる（`sql-generation.md` の属性サブセグメントの節）。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 親モデルが契約と人に分かれ、出力のキーも分かれる | どの文書にも書かれていない | **未検査。** 一般的なユースケースについての仮説 |
| 2 つの population を関係でつなぐと検査 8 で落ちる | `semantic-model.md` の検査 8。レビューで compile して確かめた | 検査で保証される |
| 経路は `(1:N)* → (N:1)*` の形でなければならない | `segment-spec.md` の検査 15 | 検査で保証される |
| `aggregate_subsegment` の `dataset` から population へ、一側へのホップだけの経路が要る | `src/pickset/compile/resolver.py` の検査 7。`segment-spec.md` の検査 7 は「宣言済みである」としか書いていない | **未検査。** 実装だけの規則で、仕様に無い。T44 検査 7 に一側へのホップだけの経路の条件を書くか決める（TASK-45） で扱う |

### ユーザーに確かめること

1. 判断の材料の中心に「契約を population にすると、人に付く履歴を条件に使えない」を置いてよいか。
2. 人の単位と契約の単位の両方で配信したい組織に、何を勧めるか。担当者の案は「別の semantic model を 2 つ作る」。

### やること

1. マップの Notes に従い、共通の通販モデルは変えない。粒度が違うので、別の schema を節の中に載せる。
   - 人を population にするモデル: 会員の下に契約（`dim_accounts`）を置く。
   - 契約を population にするモデル: 契約の上に会員を置く。
2. 2 つのモデルで、人に付く注文と契約に付くプランの両方を使う問いを書き比べる。上の「確かめたこと」のエラーをそのまま載せる。
3. 2 つの population を関係でつなげないことを、検査 8 のエラー文とともに書く。マップの Not yet specified の「同じ条件を population ごとに複製する運用」に、結果を申し送る。
4. compile と DuckDB で結果を確かめる。T31 が閉じていれば、テストに足す。

---
元ファイル: `docs/wayfinder/tickets/T37-guide-population-grain.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 判断の材料の中心に「契約を population にすると、人に付く履歴を条件に使えない」を置くか決める
- [ ] #2 人と契約の両方の単位で配信したい組織に何を勧めるか決める（案は semantic model を 2 つ作る）
- [ ] #3 人を population にするモデルと契約を population にするモデルを modeling.md に載せ、同じ問いを書き比べる
- [ ] #4 2 つの population を関係でつなげないことを検査 8 のエラー文とともに書き、マップに結果を申し送る
- [ ] #5 compile と DuckDB で結果を確かめる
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
