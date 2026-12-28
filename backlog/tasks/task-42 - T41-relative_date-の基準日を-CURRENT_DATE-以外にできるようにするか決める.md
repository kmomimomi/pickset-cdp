---
id: TASK-42
title: T41 relative_date の基準日を CURRENT_DATE 以外にできるようにするか決める
status: 対応待ち
assignee:
  - '@職人-42'
created_date: '2026-12-26T18:16:38Z'
updated_date: '2026-12-28T07:22:18Z'
field_updated_at:
  status: '2026-12-28T07:22:18.834Z'
  assignee: '2026-12-28T07:13:11.250Z'
  labels: '2026-12-26T18:39:05.418Z'
  content: '2026-12-28T07:22:18.272Z'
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
  - at: '2026-12-28T07:16:33Z'
    checked: {ac: [10]}
  - at: '2026-12-28T07:22:18Z'
    from: In Progress
    status: 対応待ち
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
- [x] #10 基準日を CURRENT_DATE 以外にする仕様が必要だと考えられる理由を整理し、発注者に報告する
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

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
今回の作業は受け入れ条件 #10 だけ。設計の決定と実装はしない。docs/spec/ と src/ は変えない。
1. 仕様、コード、関連チケット (TASK-34, 35, 41, 43, 44) で事実を確かめる
2. 理由ごとに、今の仕様で代わりにできる書き方を compile し、日付を固定した DuckDB で確かめる
3. 理由と代わりの書き方を Final Summary に書き、#10 をチェックする
4. 発注者に判断を質問する
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
ネクストアクション: 発注者が Final Summary の報告を読み、Qネクストアクション: 班長が割り当てた職人が作業する。A の Q1 に回答する。

受入試験ケース
1. 報告を読む。期待: 基準日を変える必要があると考えられる理由が、具体例と一緒に書かれている。
2. 理由ごとに、今の仕様で代わりにできる書き方を確かめる。期待: 書かれている。
3. git diff main を見る。期待: docs/spec/ と src/ が変わっていない。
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

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
基準日を変える仕様が必要だと考えられる理由は 6 つあります。どれも今の仕様で代わりの書き方があります。ただし、人が日数を換算する、SQL を直接書く、日付を書き換える、のいずれかの手間が残ります。

■ 前提
- セグメントの条件では、日付を「実行日から何日前か」で書けます。書き方は `{kind: relative_date, offset: -30, unit: day}` です。以下では `offset -30` と略します。
- 実行日は SQL を実行した日 (`CURRENT_DATE`) です。これ以外を基準にする指定は、仕様にも compile コマンドの引数にもありません (segment-spec.md の Values、src/pickset/cli.py)。
- 例では、配信日を 10/25、実行日を前日の 10/24 とします。
- 「SQL の直接記述」は、条件に SQL の式を書ける今の機能 `{kind: sql, expression: "..."}` です。

■ 理由 1: マーケターが数える日数と、書く値が 1 日ずれる
例: 「配信日の 30 日前以降に借りた人」を `gte -30` と書くと、31 日前の 9/24 の人も入ります。

代わりの書き方は、1 日ずらして書くことです (gte は以上、lte は以下、lt は未満)。

| 配信日から数えた条件 | 日付の列 | 日時の列 |
| --- | --- | --- |
| 30 日前以降 | `gte -29` | `gte -29` |
| ちょうど 20 日前 | `gte -19` かつ `lte -19` | `gte -19` かつ `lt -18` |
| 14〜28 日前 | `gte -27` かつ `lte -13` | `gte -27` かつ `lt -12` |
| 配信日から 7 日後までに期限が来る | `gte 1` かつ `lte 8` | `gte 1` かつ `lt 9` |

日付の列の「30 日前以降」は `gt -30` でも同じ結果です。日時の列で `gt -30` と書くと、31 日前の行も入ります。

■ 理由 2: 実行日と配信日の差が 1 日とは限らない
例: 金曜に抽出して月曜に配信すると、差は 3 日です。「30 日前以降」は `gte -27` になります。
代わりの書き方: 差に合わせて offset を書き換えます。または `value: "2026-09-25"` のように日付を直接書きます。どちらも配信のたびに直す必要があります。

■ 理由 3: 配信日の「日」や「曜日」で対象を切り替える
例: 配信日が 25 日のときだけ対象を出す。
代わりの書き方: SQL の直接記述で `EXTRACT(DAY FROM CURRENT_DATE + INTERVAL '1' DAY) = 25` と書きます。曜日も同じ形で書ける見込みです (曜日は未確認)。差の 1 日が式に固定されます。この条件を仕様で支えるかは TASK-43 で扱います。

■ 理由 4: 月末に抽出すると「当月」が前の月になる
例: 9/30 に抽出して 10/1 に配信すると、実行日から見た当月は 9 月です。欲しいのは 10 月です。
代わりの書き方: SQL の直接記述で `DATE_TRUNC('month', {{ fact_rental_progress.RENTAL_DATE }}) = DATE_TRUNC('month', CURRENT_DATE + INTERVAL '1' DAY)` と書きます。`relative_date` の単位は日だけです。そのため、基準日を変える仕様だけでは「当月」は書けません。月の単位は TASK-44 で扱います。

■ 理由 5: 実行する日がずれると、結果が変わる
例: 10/24 の抽出が失敗して 10/25 にやり直すと、`gte -29` の範囲が 1 日後ろにずれます。10/24 の条件を後日もう一度確かめる場合も同じです。
代わりの書き方: `value: "2026-09-25"` のように日付を直接書けば、実行日が変わっても同じ条件になります。compile した SQL の `CURRENT_DATE` を `DATE '2026-10-24'` に置き換える方法もあります。これは仕様の外の手作業です。どちらでも、テーブルの中身が更新されていれば結果は変わります。

■ 理由 6: 実行日がデータベースのタイムゾーン設定に左右される
例: 設定が UTC なら、日本時間の午前 9 時より前に実行すると `CURRENT_DATE` は前日になるはずです (実機では未確認)。
代わりの書き方: データベース側のタイムゾーン設定を日本時間にします。または SQL の直接記述で、タイムゾーンを指定した日付の式を書きます (式は接続先によって異なり、未確認)。これは配信日とは別の問題です。

■ 確認した方法
理由 1〜5 の書き方は、テスト用のモデルで compile しました。SQL の `CURRENT_DATE` を固定の日付に置き換え、手元の DuckDB で小さなデータに実行して、返る行を確かめました。理由 1 の日時の列の「配信日から 7 日後まで」と、理由 3 の曜日は実行していません。Snowflake などほかのデータベースでは確かめていません。

■ 未確認のこと
- 理由 1〜4 の運用が実際にあるかは未確認です。「抽出は配信日の前日」「名前は配信日から数える」は、チケット本文でも仮説です。
- 理由 5 と 6 が実際に困りごとになっているかも未確認です。

■ 今回していないこと
設計の決定と実装はしていません。docs/spec/ と src/ は変えていません。受け入れ条件 #10 以外は、判断を待っています。
<!-- SECTION:FINAL_SUMMARY:END -->

## Questions & answers

<!-- SECTION:QUESTIONS:BEGIN -->
### Q1

Asked 2026-12-28T07:16:34Z by @職人-42

> 報告 (Final Summary) の理由 6 つを読んだうえで、基準日は実行日のままにして、この仕様は入れない、と決めてよいですか。選択肢は A「入れない。ガイドに、offset は実行日から数えることと換算の例を書く (TASK-34)」、B「入れる方向で検討を続ける」です。推奨は A です。どの理由も今の仕様で代わりの書き方があるためです。ただし、配信日と実行日の差が日によって違う運用が多いなら、B を検討する価値があります。
<!-- SECTION:QUESTIONS:END -->
