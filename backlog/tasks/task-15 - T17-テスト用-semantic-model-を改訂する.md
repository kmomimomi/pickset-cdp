---
id: TASK-15
title: T17 テスト用 semantic model を改訂する
status: Done
assignee: []
created_date: '2026-12-26T18:16:20Z'
updated_date: '2026-12-26T18:42:06Z'
field_updated_at:
  labels: '2026-12-26T18:38:56.031Z'
  content: '2026-12-26T18:42:06.409Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies:
  - TASK-7
  - TASK-18
  - TASK-29
  - TASK-40
references:
  - テストケースと-golden
decisions:
  - decision-92
ordinal: 15000
workflow_history:
  - at: '2026-12-26T18:16:20Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`test-cases.md` の「1. テスト用 semantic model」を、新しく通る形を書けるように改訂する。題材はレンタルビデオ業のまま維持する。

やること:

- `rental_count` に `default_value: 0` を足す。C2 集約サブセグメントの正規形と 0 行キーの既定値規則を決める（TASK-2） の帰結である。現状のままでは G7「過去 30 日のレンタルが 0 回」が空集合になる
- 既定値を宣言しないメトリックも 1 本残す。0 行キーが落ちる側を期待 SQL で固定するためである
- 到達先になるデータセットを足す（`dim_titles` など N:1 で到達できるもの）
- SCD 時点解決を書けるデータセットを足す（`dim_titles_history` に `VALID_FROM` / `VALID_TO` を持たせる）
- 多段キー解決を書けるデータセットを足す（`fact_rental_lines` → `fact_rental_progress` → `dim_members`）
- 経路の形 5 パターンを書けるデータセットを足す。T22 経路の形 5 パターンをテストケースに追加する（TASK-21） が使う。1:N で 2 回多側へ辿った先（`fact_rental_lines` の子）と、population 経由で兄弟に届く先（`fact_payment` など `dim_members` にもう 1 本ぶら下がるデータセット）が要る
- `id` と `name` が異なるデータセットを 1 つ入れる。T4 メトリック式の名前空間と JOIN 導出を決める（TASK-40） の結論を期待 SQL で固定するためである

決めること:

- モデルをどこまで膨らませるか。1 つのモデルで全ケースを覆う現行の方針を維持するか、ケース群ごとにモデルを分けるか

### 前提

- `dim_members.ACCOUNT_CREATED_AT`（`DateTimeTz`）は T13 時点式・絶対日付の描画と型整合を決める（TASK-11） が既に追加済みである。境界0時挙動の golden case（G23 / G24）が参照している。モデルを拡張する際はこの field をそのまま前提にし、重複して定義し直さないこと。

---
元ファイル: `docs/wayfinder/tickets/T17-revise-test-model.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 rental_count に default_value: 0 を足し、既定値を宣言しないメトリックも1本残す
- [x] #2 N:1で到達できるデータセットと、VALID_FROM / VALID_TO を持つSCDのデータセットを足す
- [x] #3 多段キー解決と経路の形5パターンを書けるデータセットを足す
- [x] #4 id と name が異なるデータセットを1つ入れる
- [x] #5 単一モデルを維持するか、ケース群ごとに分けるかを決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

テスト用 semantic model は単一のまま拡張する。

- fact_rental_lines、dim_titles、dim_titles_history、fact_rental_line_events、fact_payments を追加した。
- rental_count に default_value: 0 を足した。last_rental_date は未宣言のままにした。
- Addendumで dim_prefecture と fact_rental_shipments を追加した。
- モデルの分割は採らない。T18とT22が同じモデルを前提にしている。

### Resolution

**モデル分割方針は現行の「単一モデル」を維持する。** `test-cases.md` の「以降のケースは全てこのモデル1つを参照する」宣言は書き換えない。T18・T22も同じモデルを拡張する前提で書かれているため。

**多段キー解決・到達先・SCD時点解決・経路の形・`id`/`name`分離を、次の5データセット追加で満たす。**

- `fact_rental_lines`（新設）: 1タイトルのレンタルに含まれる物理メディア1枚が1行。`fact_rental_progress`の子（`many_to_one`）。既存の`TITLE`は`fact_rental_progress`に残したまま変更しない。Golden case G12はこの`TITLE`を自身のfieldとして参照しているため
- `dim_titles`（新設、到達先）: `fact_rental_lines`からN:1で到達する作品マスタ。`TITLE_ID`, `NAME`, `CATEGORY`
- `dim_titles_history`（新設、SCD時点解決）: `dim_titles`とは別に、レンタル料金の履歴を`VALID_FROM`/`VALID_TO`で持つ。`fact_rental_lines.RENTAL_DATE`を基準に、`TITLE_ID`の等値と期間の非等値をANDで並べて期間結合する
- `fact_rental_line_events`（新設、経路の形パターン3用）: `fact_rental_lines`の子。メディア単位の返却・破損等のイベント（`EVENT_TYPE`, `EVENT_AT`）
- `fact_payments`（新設、population経由の兄弟。`id`/`name`分離も兼ねる）: `dim_members`に直結する決済履歴。`id: fact_payments`, `name: 決済`

新設データセットの経路は次のとおり。

- 多段キー解決: `fact_rental_lines → fact_rental_progress → dim_members`
- 到達先（N:1）: `fact_rental_lines → dim_titles`
- SCD時点解決: `fact_rental_lines → dim_titles_history`
- 経路の形パターン3（多側へ2回）: `fact_rental_line_events → fact_rental_lines → fact_rental_progress → dim_members`
- population経由の兄弟: `fact_payments → dim_members`

**既存メトリックの改修**: `rental_count`に`default_value: 0`を追加した（C2（TASK-2）の帰結。無いとG7が空集合になる）。`last_rental_date`は既定値を宣言しないまま残す。

**新設データセット向けの新規メトリックは追加しない。** それらを使うGolden caseを書く T18（TASK-16）・T22（TASK-21） の責務とする。

**`id`/`name`の分離の動機**: 「結合ルートが異なる場合に同じ物理テーブルを2つのデータセットとして宣言する」パターン（`semantic-model.md` Relationships Examples）とは別の話である。`id`は技術的な識別子、`name`は業務側の呼び名という分離（T4（TASK-40）の決定例`id: dim_members`, `name: 顧客`と同じ動機）を`fact_payments`に適用した。

#### 前提（Resolution）

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| Golden case G12は`fact_rental_progress.TITLE`を自身のfieldとして参照している | `test-cases.md` Golden cases G12行 | 検査で保証される（本文を直接確認した） |
| `id`と`name`が独立している理由は「同一物理テーブルを複数のデータセットとして宣言できる」ことである | `semantic-model.md` Datasets Important Notes | 検査で保証される（本文を直接確認した） |
| 検査2は`id`・`name`ともに重複禁止 | `semantic-model.md` Validation 検査2 | 検査で保証される（本文を直接確認した） |
| 期間結合（SCD）の`on`は非等値をANDで並べる形で書ける | `semantic-model.md` Relationships Examples（期間結合の例） | 検査で保証される（本文を直接確認した） |

#### Addendum（T18作業時に追記）

T18 観点軸とGolden/Negativeケースを追加する（TASK-16）の作業中に欠けが見つかった。T11 属性サブセグメントの正規形を決める（TASK-9）がT18に申し送った「population起点の一側への到達のみ」のGoldenケースを書くには、`dim_members`から一側へ辿って到達できるデータセット（アウトリガー）が要る。T17が追加した5データセットは全て`fact_rental_progress`または`dim_members`の「下」か「横」で、`dim_members`から一側へ辿った先を持っていなかった。

**`dim_members`に`PREFECTURE_ID`(String)を足し、`dim_prefecture`を新設して`many_to_one`で繋ぐ。**

```yaml
- id: dim_prefecture
  name: dim_prefecture
  source: warehouse.dim_prefecture
  fields:
    - name: PREFECTURE_ID
      expression: PREFECTURE_ID
      datatype: String
    - name: PREFECTURE_NAME
      expression: PREFECTURE_NAME
      datatype: String
    - name: REGION
      expression: REGION
      datatype: String

- name: members_to_prefecture
  from: dim_members
  to: dim_prefecture
  cardinality: many_to_one
  on: [{from: PREFECTURE_ID, op: eq, to: PREFECTURE_ID}]
```

`dim_prefecture`から`dim_members`への経路は直接1本（検査8を満たす）。`dim_members`側は`population_key`を持つデータセットなので、検査9（`cardinality`は`many_to_one`か`one_to_one`）も満たす。

#### Addendum（T22作業時に追記）

T22 経路の形5パターンをテストケースに追加する（TASK-21）の作業中にもう1つ欠けが見つかった。T22パターン5「一側へ辿ってから多側へ辿る（population以外）」（`fact_order_lines → fact_orders → fact_shipments`）を書くには、`fact_rental_progress`の子で`dim_members`を経由しない兄弟データセットが要る。T17が追加した`fact_rental_lines`・`dim_titles`・`dim_titles_history`・`fact_rental_line_events`は全て`fact_rental_lines`の下にぶら下がり、`fact_payments`は`dim_members`の子である。`fact_rental_progress`の直接の子で他に何も無い先が無かった。

**`fact_rental_shipments`（レンタル品の発送状況）を新設し、`fact_rental_progress`に`many_to_one`で繋ぐ。**

```yaml
- id: fact_rental_shipments
  name: fact_rental_shipments
  source: warehouse.fact_rental_shipments
  fields:
    - name: SHIPMENT_ID
      expression: SHIPMENT_ID
      datatype: String
    - name: RENTAL_ID
      expression: RENTAL_ID
      datatype: String
    - name: STATUS
      expression: STATUS
      datatype: String
    - name: SHIPPED_AT
      expression: SHIPPED_AT
      datatype: DateTime

- name: shipments_to_progress
  from: fact_rental_shipments
  to: fact_rental_progress
  cardinality: many_to_one
  on: [{from: RENTAL_ID, op: eq, to: RENTAL_ID}]
```

`fact_rental_shipments`から`dim_members`への経路は`fact_rental_progress`経由の1本のみ（検査8を満たす）。`fact_rental_progress`は`population_key`を持たないので検査9は対象外。
<!-- SECTION:FINAL_SUMMARY:END -->
