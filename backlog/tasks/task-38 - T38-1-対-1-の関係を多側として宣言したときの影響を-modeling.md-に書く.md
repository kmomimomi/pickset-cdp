---
id: TASK-38
title: T38 1 対 1 の関係を多側として宣言したときの影響を modeling.md に書く
status: To Do
assignee: []
created_date: '2026-12-26T18:16:35Z'
updated_date: '2026-12-28T07:13:25Z'
field_updated_at:
  labels: '2026-12-26T18:39:04.241Z'
  content: '2026-12-28T07:13:25.176Z'
labels:
  - wayfinder:task`（AFK）
milestone: m-1
dependencies: []
references:
  - 利用ガイド
  - reach-graph
ordinal: 38000
workflow_history:
  - at: '2026-12-26T18:16:36Z'
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

1 対 1 のデータを `many_to_one` で宣言すると、マーケターが書ける問いがどう変わるか。`docs/guide/modeling.md` の「関係を宣言する」に書く。

### 背景

Hightouch では、受信者から関連テーブルへの関係を「多」で登録する使い方が多い。1 契約 1 行の顧客情報も同じである。Hightouch の条件は「関連テーブルに該当行が 1 件以上ある」の形なので、この登録でも困らない。

pickset では、`cardinality` が到達の向きを決める。population に 1 対 1 で付く会員プロフィール `dim_profiles`（`MEMBER_ID`, `REGION`）を `many_to_one`（プロフィールが多側）で宣言すると、population から見て多側へのホップになる。

### 確かめたこと

レビューで、`one_to_one` 版と `many_to_one` 版の 2 つのモデルを compile し、DuckDB で実行した。M3 はプロフィールの行が無い会員である。

| 場面 | `one_to_one` で宣言 | `many_to_one` で宣言 |
| --- | --- | --- |
| `attribute_subsegment` で `dim_profiles.REGION eq ...` | `LEFT JOIN` | `EXISTS`。結果は同じ |
| `attribute_subsegment` で `dim_profiles.REGION is_null` | M2, M3 を返す。行の無い M3 は `LEFT JOIN` で NULL になり、残る | M2 だけを返す。`EXISTS` は行の無い M3 を外す |
| `fact_orders` 起点の `where` で `dim_profiles.REGION` を使う | 注文 → 会員 → プロフィールと一側へ辿る | 注文 → 会員（一側へ）→ プロフィール（多側へ）。segment-spec の検査 15 で落ちる |
| メトリック式で `dim_profiles` の列を使う | 一側へのホップなので書ける | semantic-model の検査 12 で、**モデル全体が**落ちる。そのメトリックを使わないセグメントも compile できない |

最後の行で落ちるのは、マーケターのセグメントではなく、データチームのメトリック宣言である。

`one_to_one` を両方向とも一側へのホップとして扱う規則は、仕様に書かれていない。根拠は `src/pickset/semantic_model/reach_graph.py` の `_hops_of`（`forward_to_one` と `backward_to_one` の両方に `one_to_one` を含める）だけである。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| Hightouch では、受信者から関連テーブルへの関係を「多」で登録する使い方が多い。1 契約 1 行の顧客情報も「多」で登録できる | どの文書にも書かれていない | **未検査。** 一般的なユースケースについての仮説 |
| 経路は `(1:N)* → (N:1)*` の形でなければならない | `segment-spec.md` の検査 15 | 検査で保証される |
| メトリック式の経路は一側へのホップだけである | `semantic-model.md` の検査 12 | 検査で保証される |
| `one_to_one` は両方向とも一側へのホップである | `src/pickset/semantic_model/reach_graph.py` の `_hops_of` | **未検査。** 実装だけの規則で、仕様に無い |

### やること

1. マップの Notes に従い、共通の通販モデルは変えない。`dim_profiles` を足した抜粋を、`one_to_one` 版と `many_to_one` 版の 2 つ、節の中に載せる。
2. 上の表を `modeling.md` に書く。1 対 1 のデータは `one_to_one` で宣言する、を推奨として書く。`is_null` で結果が変わる行は、エラーにならずに結果だけが変わるので、目立たせる。
3. `one_to_one` を両方向とも一側へのホップとする規則を、仕様に書くべきかを Resolution に書く。書くべきなら、新しいチケットを足す。
4. compile と DuckDB で結果を確かめ直す。T31 が閉じていれば、テストに足す。

---
元ファイル: `docs/wayfinder/tickets/T38-guide-one-to-one-as-many.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 dim_profiles を足した抜粋を one_to_one 版と many_to_one 版の 2 つ modeling.md に載せる
- [ ] #2 影響の表を modeling.md に書き、1 対 1 のデータは one_to_one で宣言するよう勧める（is_null で結果が変わる行を目立たせる）
- [ ] #3 one_to_one を両方向とも一側へのホップとする規則を仕様に書くべきかを Resolution に書く
- [ ] #4 compile と DuckDB で結果を確かめ直す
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
