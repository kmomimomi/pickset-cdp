---
id: TASK-44
title: T43 月単位の relative_date を足すか決める
status: To Do
assignee: []
created_date: '2026-12-26T18:16:40Z'
updated_date: '2026-12-28T07:13:26Z'
field_updated_at:
  status: '2026-12-28T07:13:12.472Z'
  labels: '2026-12-26T18:39:06.207Z'
  content: '2026-12-28T07:13:26.252Z'
labels:
  - wayfinder:grilling
milestone: m-1
dependencies:
  - TASK-42
references:
  - 仕様書
  - segment-spec-parser
ordinal: 44000
workflow_history:
  - at: '2026-12-26T18:16:40Z'
    status: To Do
  - at: '2026-12-28T06:22:24Z'
    from: To Do
    status: 対応待ち
  - at: '2026-12-28T06:46:02Z'
    checked: {ac: [2]}
  - at: '2026-12-28T06:46:02Z'
    unchecked: {ac: [2]}
  - at: '2026-12-28T07:13:12Z'
    from: 対応待ち
    status: To Do
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`relative_date` の `unit` に `month` を足すか。「当月」「直近 6 か月」「契約から 30 か月目」を、エスケープハッチなしで書けるようにするか。

### 背景

`segment-spec.md` の Units は `day` だけである。T13 は `unit` を `day` だけと前提にして、描画をハードコードした。

一般的なユースケースでは、月の条件が多い。

| 条件 | 例 |
| --- | --- |
| 当月 | 配信予定日が当月の配信履歴 |
| 直近 N か月 | 直近 6 か月にオンラインショップで注文した人 |
| N か月目 | 契約の起算から N か月目の人。何個もの窓を OR で並べる。基準は今日ではなく契約日なので、`relative_date` ではなく、日付の列同士の比較か月数の列で書く形かもしれない |
| 月の境界の補正 | 月次で更新されるテーブルが、月初はまだ前月分を持つ。配信日と実行日の月が違う日は、月数を 1 つずらす（30 か月を 29 か月として判定する） |

月の境界の補正は、Trait 2 つ（実行日と配信日の月が一致するか、テーブルの年月と配信月が一致するか）で行える。

T41 を待つのは、「当月」が基準日で変わるためである。月の数え方（決めること 2）は、基準日と独立に決められる。

### 決めること

1. `unit: month` を足すか。
2. 足すなら、月の数え方。「6 か月前の同じ日」か「6 か月前の月初」か。月末の扱い（3 月 31 日の 1 か月前）。
3. 「当月」を `offset: 0, unit: month` で表すか、別の書き方にするか。
4. 月の境界の補正を仕様で扱うか、データの鮮度の問題としてモデル側に任せるか。`modeling.md` の「値の鮮度」とつなぐ。
5. T13 の描画規則と型の扱いを、月にも広げられるか。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| `unit` は `day` だけである | `segment-spec.md` Units | 検査で保証される。`day` 以外は検査 2 で落ちる（`src/pickset/segment_spec_parser.py` の `SUPPORTED_UNITS`） |
| 月の条件と月の境界の補正がある | どの文書にも書かれていない | **未検査。** 一般的なユースケースについての仮説 |

### やること

1. T41 の決定を読み、上の 5 点を決める。
2. 入れると決めたら、`segment-spec.md` と `sql-generation.md` に書く。`test-cases.md` の行と golden ファイルを作り、`PENDING` に入れる。
3. 月末の扱い（3 月 31 日の 1 か月前）は dialect で結果が違う可能性がある。DuckDB で実測する。Snowflake などの差は、T26 の注記の方針で残す。
4. 「N か月目」をこのチケットの範囲に含めるかを決める。含めないなら、マップの Not yet specified に書く。

---
元ファイル: `docs/wayfinder/tickets/T43-relative-date-month.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 relative_date に unit: month を足すか決める
- [ ] #2 月の数え方を決める（6 か月前の同じ日 / 6 か月前の月初。月末の扱いを含む）
- [ ] #3 「当月」を offset: 0, unit: month で表すか、別の書き方にするか決める
- [ ] #4 月の境界の補正を仕様で扱うか、モデル側に任せるか決める
- [ ] #5 T13 の描画規則と型の扱いを月にも広げられるか決める
- [ ] #6 「N か月目」をこのチケットの範囲に含めるか決める
- [ ] #7 入れる場合は segment-spec.md と sql-generation.md に反映し、test-cases.md の行と golden ファイルを PENDING に入れる
- [ ] #8 入れる場合は月末の日付の計算結果を DuckDB で実測して記録する
- [ ] #9 「N か月目」を範囲に含めない場合は、マップの Not yet specified に書く
- [ ] #10 月の数え方を1つに絞るか、書き手が選べる仕様にするかを検討して決める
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
ネクストアクション: 依存するチケットの完了を待って班長が着手する。
<!-- SECTION:NOTES:END -->

## Comments

<!-- COMMENTS:BEGIN -->
created: 2026-12-28T06:47:22Z

---

> 月の数え方を決める（6 か月前の同じ日 / 6 か月前の月初。月末の扱いを含む）

これを一つに絞らねばならないでしょうか？これすらも選択可能とするような仕様とするべきか？も検討のテーマとして条件に入れてください。

---

author: @班長
created: 2026-12-28T07:13:02Z

---

発注者の指示を受けて、数え方を選択可能にするかの条件を追加し、下書きの印を外した。依存する TASK-42 の完了後に着手する。

---
<!-- COMMENTS:END -->
