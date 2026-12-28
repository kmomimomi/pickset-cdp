---
id: TASK-20
title: T21 重複期間の fan-out の扱いを決める
status: Done
assignee:
  - '@t.kodama@datumstudio.jp'
created_date: '2026-12-26T18:16:23Z'
updated_date: '2026-12-26T18:42:31Z'
field_updated_at:
  labels: '2026-12-26T18:38:57.585Z'
  content: '2026-12-26T18:42:07.969Z'
  assignee: '2026-12-26T18:42:31.633Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies:
  - TASK-7
references:
  - 仕様書
  - テストケースと-golden
documentation:
  - docs/wayfinder/research/R2-as-of-resolution.md
decisions:
  - decision-99
  - decision-100
  - decision-101
  - decision-102
  - decision-103
  - decision-104
ordinal: 20000
workflow_history:
  - at: '2026-12-26T18:16:24Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

SCD の有効期間が重複していて到達先が 1 行に定まらないとき、何が起きるかを spec でどう約束するかを決める。`relationships[].on` に非等値を書けるため、宣言側のデータが重複していれば結合相手が複数行になる。

R2 時点解決（as-of / SCD）の宣言方法の先行事例を調べる（TASK-4） で分かったことは 3 つある。

第一に、重複期間を検知する先行事例が 1 つも無い。

| 先行事例 | 重複期間への対応 |
| --- | --- |
| MetricFlow | 「非重複であること」を利用者の責務として文書化するだけ |
| Malloy | 無警告で fan-out する（"explodes silently"） |
| Looker / Cube | 言及なし |
| `ASOF JOIN` | tie のとき非決定的に 1 行返す |

第二に、静的検査は原理的に不可能である。重複はデータに依存するため、semantic model の検査項目にはできない。

第三に、pickset では影響が場面によって違う。出力がセグメント（`population_key` の重複なし集合）なので、**属性到達では結果が壊れない**。「いずれかのバージョンが条件を満たす」という `EXISTS` の意味になるためである。壊れるのは**集約サブセグメント**で、メトリックが重複期間の分だけ二重計上される。

決めること:

- 既定を「検知しない」とするか。先行事例に従う形になる
- 「`on` が 1 行に定まらない場合の結果は宣言者の責任」を `sql-generation.md` に明文で書くか。Malloy の無警告 fan-out を仕様の穴として繰り返さないためである
- 属性到達と集約で意味論が違う点を、どの文書のどこに書くか
- 実行時の任意診断（重複を数える別クエリを吐く機能）を、将来の余地として書き残すか
- `test-cases.md` の「空けたままにするセル」に「重複期間の検知」を足すか

---
元ファイル: `docs/wayfinder/tickets/T21-overlapping-validity-fanout.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 重複期間の既定を「検知しない」にするか決める
- [x] #2 `on` が 1 行に定まらない場合の結果は宣言者の責任、と `sql-generation.md` に書くか決める
- [x] #3 属性到達と集約の意味論の違いを、どの文書のどこに書くか決める
- [x] #4 重複を数える実行時の任意診断を、将来の余地として書き残すか決める
- [x] #5 `test-cases.md` の「空けたままにするセル」に重複期間の検知を足すか決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

- 重複期間は検知しない。検知する先行事例が無く、静的検査はデータに依存するので不可能である。
- 壊れないのは多側への到達（`EXISTS`）だけである。
- 属性の一側への到達（`LEFT JOIN`）は `population_key` が重複する。
- 集約内の一側への JOIN は集約関数が二重計上する。
- この 3 場面の文言を `sql-generation.md` に書き、責任は宣言側にあるとする（反映は T16）。
- 実行時診断は 0.0.1 の対象外にし、`map-sql-generation.md` の Out of scope に残した。

### Resolution

#### 1. 前提を修正する。「属性到達では壊れない」は多側への到達に限る

チケット本文の前提は、T11 属性サブセグメントの正規形を決める（TASK-9） の指摘を受けて修正する。

壊れないのは属性到達の**多側への到達**（`EXISTS`）だけである。`EXISTS` は真偽値しか返さず、`on` の一致が何行あっても寄与は 0 か 1 のどちらかにしかならない。

属性到達の**一側への到達**（population 起点の `LEFT JOIN`）は違う。T11 決定4が示した通り、`on` が結合相手を1行に定めなければ、同じ `population_key` の行が複数出る。population 自身は `population_key` に対して一意だが、`LEFT JOIN` で複数マッチすれば、その分だけ行が増える。これは属性サブセグメントの出力（`population_key` の重複なし集合であるべき出力）が直接崩れることを意味する。

#### 2. 場面を3つに整理する。「集約なら壊れる」で束ねる

T1 の場面表は「キー解決」「属性到達」「メトリック式の列供給」の3つに分けていたが、重複期間の文脈ではこの分け方が実情に合わない。キー解決は `aggregate_subsegment` の内側でしか発生せず（C2（TASK-2）・T3（TASK-29） の正規形は常に集約を伴う）、「集約しないなら壊れない」という条件は現実には成立しない。キー解決の一側への JOIN（中間ホップ・最終ホップいずれも）がSCD管理データセットへの時点解決で、有効期間が重複していれば、JOIN段階で行が増え、集約関数はメトリック式の列供給と同じように二重計上する。

重複期間が結果に与える影響は、次の3場面に整理するのが正確である。

| 場面 | `on` が結合相手を1行に定めないと | 結果 |
| --- | --- | --- |
| 属性サブセグメントの多側への到達（`EXISTS`） | 影響なし | 壊れない |
| 属性サブセグメントの一側への到達（`LEFT JOIN`、population 起点） | `population_key` の行が増える | 壊れる。出力の一意性が崩れる |
| 集約サブセグメント内の一側への JOIN（キー解決・メトリック式の列供給。どちらも同じ壊れ方） | 集約関数の入力行が増える | 壊れる。メトリックが二重計上される |

#### 3. 既定は「検知しない」に確定する

先行事例（MetricFlow・Malloy・Looker・Cube・`ASOF JOIN`）に検知する例は1つも無く、静的検査はデータに依存するため原理的に不可能である（R2（`docs/wayfinder/research/R2-as-of-resolution.md`））。

Hightouch が2026年6月に追加した機能（schema 設定時に `cardinality` 宣言と実データの不整合を検知する。T11 の前提表（TASK-9）参照）は、この結論への反証にはならない。宣言時にデータをスキャンして行う検証であり、SQL 生成時の静的検査ではないためである。この機能は、決定5で将来の余地として書き残す任意診断の先行事例として位置づける。

#### 4. `sql-generation.md` への申し送り文言

T1 決定8・T11 決定4がそれぞれ個別に用意した文言を、決定2の3場面に統合する。T16（TASK-14） 執筆時にそのまま使ってよい。

> `relationships[].on` が結合相手を1行に定めることを前提にする。この前提が破れる場合（有効期間が重複したSCD管理データセットなど）、結果は場面によって異なる。責任は宣言側にある。
>
> - 属性サブセグメントの多側への到達（`EXISTS`）: 行を増やさない。壊れない
> - 属性サブセグメントの一側への到達（`LEFT JOIN`、population 起点）: `population_key` が重複した行を返しうる
> - 集約サブセグメント内の一側への JOIN（キー解決・メトリック式の列供給）: 集約関数（`SUM`/`COUNT`/`AVG` 等）が該当行の分だけ二重計上する

#### 5. 将来の余地は `map-sql-generation.md` の Out of scope に書く

実行時の任意診断（重複を数える別クエリを吐く機能）は 0.0.1 の対象外とし、将来の拡張点として `map-sql-generation.md` の Out of scope に書き残す。

#### 6. `test-cases.md` に新規行を追加する

既存の「空けたままにするセル」の行（`relationships[].on` の結合で行が増えないこと全般）はそのまま残し、重複期間というデータ側の要因に特化した新規行を追加する。出典が異なるため（既存行は `semantic-model.md` の Important Notes、新規行は `sql-generation.md` の本チケットの申し送り）、書き分ける。

#### 文書の改修

| 文書 | 改修内容 | 担当 |
| --- | --- | --- |
| `sql-generation.md` | 決定4の文言を反映する | T16（TASK-14） |
| `map-sql-generation.md` | Out of scope に決定5の内容を追加する | **本チケットで完了** |
| `test-cases.md` | 「空けたままにするセル」に決定6の新規行を追加する | **本チケットで完了** |

#### 他チケットへの申し送り

| チケット | 送る内容 |
| --- | --- |
| T16（TASK-14） | 決定4の文言をそのまま `sql-generation.md` に反映してよい |

#### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 属性到達の多側への到達（`EXISTS`）は行を増やさない | `EXISTS` の意味論。構文上 `JOIN` を使わない | **未検査**だが、構造的に成り立つ性質（データに依存しない） |
| 属性到達の一側への到達で `on` が結合相手を1行に定めないと `population_key` が重複する | T11 Resolution 決定4の具体例 | **静的検査は不可能。** データに依存する |
| キー解決は `aggregate_subsegment` の内側でしか発生しない | C2・T3 の正規形（常に population `LEFT JOIN` 事前集約） | **未検査。** 構造上の帰結であり、本チケットでの解釈 |
| 集約サブセグメント内の一側への JOINで重複期間があると集約関数が二重計上する | 本セッションでの導出。C2・T3 の正規形からの演繹 | **未検査。** 実DBでもsqlglotでも実行していない |
| 重複期間を検知する先行事例が1つも無い | `research/R2-as-of-resolution.md` | **未検査。** 外部仕様であり本ツールは追随を保証しない |
| Hightouch が2026年6月、schemaページに関係設定時のcardinality不一致検知機能を追加した | T11 Resolution 前提表（ユーザー提供のスクリーンショット経由、changelogページ直接取得は未確認） | **未検査。** 同上 |
<!-- SECTION:FINAL_SUMMARY:END -->
