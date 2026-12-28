---
id: TASK-42
title: T41 relative_date の基準日を CURRENT_DATE 以外にできるようにするか決める
status: In Progress
assignee:
  - '@職人-42'
created_date: '2026-12-26T18:16:38Z'
updated_date: '2026-12-28T07:13:29Z'
field_updated_at:
  status: '2026-12-28T07:13:11.250Z'
  assignee: '2026-12-28T07:13:11.250Z'
  labels: '2026-12-26T18:39:05.418Z'
  content: '2026-12-28T07:13:29.110Z'
labels:
  - wayfinder:grilling
milestone: m-1
dependencies: []
references:
  - 仕様書
  - アーキテクチャ文書と用語集
ordinal: 42000
workflow_history:
  - at: '2026-12-26T18:16:39Z'
    status: To Do
  - at: '2026-12-28T06:22:23Z'
    from: To Do
    status: 対応待ち
  - at: '2026-12-28T07:13:11Z'
    from: 対応待ち
    status: In Progress
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`relative_date` の基準を、実行日（`CURRENT_DATE`）から配信日などに変えられるようにするか。

### 背景

`segment-spec.md` の Values の Important Notes は「基準時刻は `CURRENT_DATE` 一本」と書いている。同じ行の後半「将来的な拡張時には `relative_timestamp` 等の kind を追加することで対応する」は、field の `datatype`（`Date` / `DateTime` / `DateTimeTz`）で基準を切り替えない、という話である。基準日を配信日にずらす話ではない。

一般的なユースケースでは、抽出は配信日の前日に実行される。マーケターは配信日から数えた日数で考える。その結果、セグメントの名前と条件の値が 1 日ずれやすい。

| 名前 | 条件の値（実行日から数える） |
| --- | --- |
| `N-30日以内` | 29 日前〜0 日前 |
| `N-14～N-28日` | 13〜27 日前 |
| `N-20日` | 19 日前 |

配信日の「日」や「月」を返す Trait を作ることもある。式は `EXTRACT(DAY FROM CURRENT_DATE() + interval '1 day')` である。

`CONTEXT.md` は「いつ」を Orchestration の責務とし、このリポジトリのスコープ外にしている。配信日を Authoring の仕様に持ち込むかは、それ自体が判断である。

### 決めること

1. 「配信日」を Authoring の仕様の用語にするか。Orchestration の用語のままにするなら、基準日は実行日のまま変えず、ガイドで「`offset` は実行日から数える」と書いて終える（T34）。
2. 実行日と配信日の差は、常に 1 日か。キャンペーンごとに違うか。
3. 基準日を変えるなら、どこで宣言するか。セグメント仕様のトップレベル、`relative_date` ごと、compile の引数のどれか。
4. 生成 SQL の形。
   - `CURRENT_DATE + INTERVAL '1' DAY` を基準にする。golden の SQL 文字列は日付に依存しない。
   - 基準日を値で渡す（`CAST('2026-10-25' AS DATE)`）。golden の SQL 文字列が日付ごとに変わる。DuckDB での実行結果は日付を固定できる。
5. 型の扱い。DuckDB で `typeof(CURRENT_DATE + INTERVAL '1' DAY)` は `TIMESTAMP` を返す。今の描画規則では `offset: 0` は `CURRENT_DATE`（`DATE`）だが、基準日をずらすと `offset: 0` も `TIMESTAMP` になる。T13 時点式・絶対日付の描画と型整合を決める（TASK-11） の前提が崩れないかを確かめる。
6. エスケープハッチの中の `CURRENT_DATE` も基準日に追従させるか。追従させるなら、基準日を表すタグが要る。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 基準時刻は `CURRENT_DATE` だけである | `segment-spec.md` Values の Important Notes | **未検査。** 仕様の定義。専用の検査は無い |
| 「いつ」は Orchestration の責務で、スコープ外である | `CONTEXT.md` のサブドメインの定義と用語「Orchestration」 | **未検査。** 用語集の定義 |
| 名前の `N-k日` は値の「k−1 日前」である | どの文書にも書かれていない | **未検査。** 一般的なユースケースについての仮説 |

### やること

1. 上の 6 点を決める。最初に 1 を聞く。1 で変えないと決まれば、2〜6 は不要になる。
2. 変えると決めたら、`segment-spec.md` と `sql-generation.md` に書く。`CONTEXT.md` に用語を足す。golden ファイルを作り、`tests/test_golden.py` の `PENDING` に入れる。
3. T34、T42、T43 に、決めた基準日を申し送る。

---
元ファイル: `docs/wayfinder/tickets/T41-relative-date-base.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 「配信日」を Authoring の仕様の用語にするか決める（しないなら基準日は実行日のままにする）
- [ ] #2 実行日と配信日の差は常に 1 日か、キャンペーンごとに違うか決める
- [ ] #3 基準日を宣言する場所を決める（セグメント仕様のトップレベル / relative_date ごと / compile の引数）
- [ ] #4 生成 SQL の形を決める（CURRENT_DATE + INTERVAL '1' DAY / 基準日を値で渡す）
- [ ] #5 基準日をずらすと TIMESTAMP になる型の扱いを決め、T13 の前提が崩れないか確かめる
- [ ] #6 エスケープハッチ内の CURRENT_DATE も基準日に追従させるか決める
- [ ] #7 決めた基準日を T34、T42、T43 に申し送る
- [ ] #8 【下書き・発注者チェック待ち】基準日を変える場合は segment-spec.md、sql-generation.md、CONTEXT.md に反映し、golden ファイルを PENDING に入れる
- [ ] #9 【下書き・発注者チェック待ち】基準日を変えない場合は、offset を実行日から数えると決めたことを TASK-34 に申し送る
- [ ] #10 基準日を CURRENT_DATE 以外にする仕様が必要だと考えられる理由を整理し、発注者に報告する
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
ネクストアクション: 班長が割り当てた職人が作業する。
<!-- SECTION:NOTES:END -->

## Comments

<!-- COMMENTS:BEGIN -->
created: 2026-12-28T06:43:06Z

---

この仕様は要らないと思いました。
いると考えられる理由を提示するところまでで、いったん発注者に報告をしてください。

---

author: @班長
created: 2026-12-28T07:12:59Z

---

発注者の指示（この仕様は要らないと思う。必要と考えられる理由の提示まででいったん報告）を受け、条件を追加した。今回の作業は追加した条件だけ。他の条件は報告後の発注者の判断まで保留する。

---
<!-- COMMENTS:END -->
