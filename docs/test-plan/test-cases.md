# セグメント仕様のテスト計画

対象: [`docs/spec/segment-spec.md`](../spec/segment-spec.md) と [`docs/spec/semantic-model.md`](../spec/semantic-model.md)（version `0.0.1`、現行版）。

**この文書が固定するのは「入力 → 検証結果（合格 / どの検査で落ちるか）」と、Golden cases の期待 SQL である。** [Golden cases](#3-golden-cases検証を通る入力) の各行は、完全な入力 YAML（`tests/golden/<ID>.yaml`）と期待 SQL（`tests/golden/<ID>.sql`）を持つ。出力列の最終形（`delivery_key` への対応付け・一意性の保証・プレビューの `LIMIT`）は [`output-contract.md`](../spec/output-contract.md) の責務で、まだ未確定である（Out of scope。[T19](../wayfinder/tickets/T19-fill-expected-sql.md)）。

golden file の比較は sqlglot で正規化してから行う（[T15](../wayfinder/tickets/T15-golden-comparison.md)）。手順は `parse_one` → `qualify(dialect="", validate_qualify_columns=False, quote_identifiers=True)` → `.sql(dialect="", pretty=True, comments=False, normalize_functions="upper")` による文字列一致。sqlglot 30.18.0 で検証済み（30.19.0でも出力に差は無いことを確認済み）。マイナーバージョンが変わったら `qualify` の出力形を再確認すること。

## Table of Contents

- [セグメント仕様のテスト計画](#セグメント仕様のテスト計画)
  - [Table of Contents](#table-of-contents)
  - [1. テスト用 semantic model](#1-テスト用-semantic-model)
  - [2. 観点（テスト軸）](#2-観点テスト軸)
  - [3. Golden cases（検証を通る入力）](#3-golden-cases検証を通る入力)
  - [4. Negative cases（検証で落ちる入力）](#4-negative-cases検証で落ちる入力)
    - [Stage 1（`セグメント仕様` 単体）](#stage-1セグメント仕様-単体)
    - [Stage 2（semantic model との突き合わせ）](#stage-2semantic-model-との突き合わせ)
    - [semantic model 単体](#semantic-model-単体)
  - [5. 空けたままにするセル](#5-空けたままにするセル)

---

## 1. テスト用 semantic model

以降のケースは全てこのモデル 1 つを参照する（レンタルビデオ業の題材スキーマ）。

テスト用 semantic model は [`tests/fixtures/semantic_model.yaml`](../../tests/fixtures/semantic_model.yaml) にある。

---

## 2. 観点（テスト軸）

| 軸 | 観点 | 値域 |
|---|---|---|
| A | Set Expression の種類 | `intersect` / `union` / `except` / `attribute_subsegment` / `aggregate_subsegment` |
| B | 集合式のネスト | 2 項 / 3 項以上 / 入れ子（内側が別の集合式） |
| C | 述語式の構造 | `predicate`（単項） / `and` / `or` / `not` / `sql`（エスケープハッチ） |
| D | 述語 op のカテゴリ | 等値(`eq`/`ne`) / 集合(`in`/`not_in`) / NULL(`is_null`/`is_not_null`) / 空文字(`is_empty`/`is_not_empty`) / 順序(`lt`/`lte`/`gt`/`gte`) / 部分一致(`like`/`ilike`) |
| E | `value` の種類 | スカラー / リスト / `{kind: field}` / `{kind: relative_date}`（時点式） / 絶対日付（YAML date型 / ISO 8601 文字列） / 省略（`is_null` 系） |
| F | Having の構造 | `metric` / `sql`（エスケープハッチ） |
| G | Having op | `eq` / `ne` / `lt` / `lte` / `gt` / `gte` |
| H | 集約結果が 0 行のキーを含むか | `having` の判定が `count = 0` 等で 0 行の population キーを候補に残すか |
| I | Validation の失敗点 | Stage 1（1〜4） / Stage 2（5〜15） / semantic model（1〜13） |
| J | 対象 field の日付型 | `Date` / `DateTime` / `DateTimeTz` |
| K | 到達の段数 | なし / 1 ホップ / 多段 |
| L | 時点解決（SCD） | あり / なし |
| M | 到達列の参照位置 | 述語の左辺 / 述語の右辺 / メトリック式 |
| N | 経路の形 | `(N:1)*` / `(1:N)(N:1)` / `(1:N)(1:N)` / `(N:1)(1:N)` |
| O | `and` の兄弟が名指す展開先の関係（EXISTS 境界を置く処理の判断点） | 同じ展開先だけ / 同じ展開先と別の展開先 / 同じ展開先と基底側の列（`or` の中） / EXISTS が2段の中で同じ展開先 |

軸 J のうち `Date` は G14〜G17（`RENTAL_DATE`）で既にカバーしている。`DateTime` / `DateTimeTz` は G21〜G24 で追加する（[T13](../wayfinder/tickets/T13-temporal-rendering.md)）。

軸 K の「多段」は、キー解決自体が多段になる場合（`fact_rental_lines → fact_rental_progress → dim_members`）と、参照する到達列が多段先にある場合（`fact_rental_lines → dim_titles_history`）の両方を含む。軸 N（経路の形）は軸 K の「多段」を向き・形でさらに細分する（[T22](../wayfinder/tickets/T22-path-shape-cases.md)）。`(N:1)(1:N)` は形の規則 `(1:N)*→(N:1)*` を満たさず、常に Negative になる。

**軸 H が最重要。** 0 行キー（population には存在するが `dataset` 側に対応行が1つも無いキー）が `having` の判定に候補として残るかどうかは、メトリックの `default_value` 宣言の有無だけで決まる（[C2](../wayfinder/tickets/C2-aggregate-normal-form.md)）。宣言があれば `COALESCE` で既定値が当たり候補に残る。宣言が無ければ `NULL` のままとなり、SQL の三値論理で除外される。

例：会員ごとの決済の回数を集計する `aggregate_subsegment` を考える。`default_value` の宣言がなければ、決済の記録がまったくない会員は、population への `LEFT JOIN` で 0 ではなく `NULL` になる。

G6（除外側）/ G7（含む側）で両方を確認する。

---

## 3. Golden cases（検証を通る入力）

`population: dim_members`。各行の入力 YAML と期待 SQL は `tests/golden/` 配下のファイルを参照する（[T15](../wayfinder/tickets/T15-golden-comparison.md)決定3）。sqlglot 30.19.0 でパースと`qualify`正規化を検算済み、DuckDB（[fixtures](../../tests/fixtures/duckdb/)）で`EXPLAIN`と実データ実行を検算済み（[T19](../wayfinder/tickets/T19-fill-expected-sql.md)）。

| ID | 観点（軸） | 概要 | 入力 / 期待SQL |
|---|---|---|---|
| G1 | A: `attribute_subsegment`, D: `eq` | 40 代の会員 | [YAML](../../tests/golden/G1.yaml) / [SQL](../../tests/golden/G1.sql) |
| G2 | A: `attribute_subsegment`, D: `in` | 40 代または 50 代の会員 | [YAML](../../tests/golden/G2.yaml) / [SQL](../../tests/golden/G2.sql) |
| G3 | A: `attribute_subsegment`, D: `is_null` | 未ログインの会員 | [YAML](../../tests/golden/G3.yaml) / [SQL](../../tests/golden/G3.sql) |
| G4 | A: `attribute_subsegment`, D: `is_empty` | 会員ティア未設定 | [YAML](../../tests/golden/G4.yaml) / [SQL](../../tests/golden/G4.sql) |
| G5 | A: `attribute_subsegment`, D: `ilike` | タイトルに DVD を含む作品を借りた会員（`aggregate_subsegment` 併用) | G11 に内包（単独ファイルは持たない。[T15](../wayfinder/tickets/T15-golden-comparison.md)決定3） |
| G6 | A: `aggregate_subsegment`, G: `gte`, H: 除外側 | 過去 90 日で DVD/Blu-ray を 10 点以上レンタル | [YAML](../../tests/golden/G6.yaml) / [SQL](../../tests/golden/G6.sql) |
| G7 | A: `aggregate_subsegment`, G: `eq`, H: 含む側 | 過去 30 日のレンタルが 0 回（休眠側） | [YAML](../../tests/golden/G7.yaml) / [SQL](../../tests/golden/G7.sql) |
| G8 | A: `intersect`, B: 2 項 | 休眠リスク（過去 365 日 20 回以上 ∩ 直近 30 日 0 回） | [YAML](../../tests/golden/G8.yaml) / [SQL](../../tests/golden/G8.sql)（[`segment-spec.md` Complete Example](../spec/segment-spec.md#complete-example)と同一の入力） |
| G9 | A: `union`, B: 2 項 | ゴールド会員 ∪ DVD 大量レンタル会員（全期間） | [YAML](../../tests/golden/G9.yaml) / [SQL](../../tests/golden/G9.sql) |
| G10 | A: `except`, B: 3 項・左結合 | 全会員からゴールド会員・休眠会員(30日0回)を除く | [YAML](../../tests/golden/G10.yaml) / [SQL](../../tests/golden/G10.sql) |
| G11 | B: 入れ子 | 全会員から (40代 ∪ タイトルにDVDを含む作品を借りた会員=G5) を除く | [YAML](../../tests/golden/G11.yaml) / [SQL](../../tests/golden/G11.sql) |
| G12 | C: `and` / `or` / `not` | 延滞かつタイトルに DVD を含まない | [YAML](../../tests/golden/G12.yaml) / [SQL](../../tests/golden/G12.sql) |
| G13 | E: `{kind: field}` | 延滞（返却日 > 期限日、同一データセットの別 field 参照） | [YAML](../../tests/golden/G13.yaml) / [SQL](../../tests/golden/G13.sql) |
| G14 | E: 時点式・過去 | 過去 90 日以内にレンタル | [YAML](../../tests/golden/G14.yaml) / [SQL](../../tests/golden/G14.sql) |
| G15 | E: 時点式・未来（offset 0） | 本日以降にレンタル（境界確認） | [YAML](../../tests/golden/G15.yaml) / [SQL](../../tests/golden/G15.sql) |
| G15b | E: 時点式・未来（正のoffset） | 7日後以降にレンタル（境界確認） | [YAML](../../tests/golden/G15b.yaml) / [SQL](../../tests/golden/G15b.sql) |
| G16 | E: 絶対日付・YAML date 型 | 2026-08-13 以降にレンタル | [YAML](../../tests/golden/G16.yaml) / [SQL](../../tests/golden/G16.sql) |
| G17 | E: 絶対日付・ISO 8601 文字列 | 同上を文字列表記で（G16と同じ結果） | [YAML](../../tests/golden/G17.yaml) / [SQL](../../tests/golden/G17.sql) |
| G18 | C: `sql`（Predicate Expression のエスケープハッチ） | `{{ }}`タグで到達列を参照する真偽値式（過去90日以内にレンタル） | [YAML](../../tests/golden/G18.yaml) / [SQL](../../tests/golden/G18.sql) |
| G18b | C: `sql`（Predicate Expression のエスケープハッチ・自前の`FROM`を持つサブクエリ） | 明細が 3 件以上のレンタルを 2 回以上した会員。タグだけが展開され、サブクエリの中の物理名は書き換わらない | [YAML](../../tests/golden/G18b.yaml) / [SQL](../../tests/golden/G18b.sql) |
| G19 | F: `sql`（Having のエスケープハッチ） | 5作品以上の異なるタイトルをレンタルした会員 | [YAML](../../tests/golden/G19.yaml) / [SQL](../../tests/golden/G19.sql) |
| G19b | F: `sql`（Having のエスケープハッチ・`default_value`） | 同上。0行キーを`default_value: false`で残す | [YAML](../../tests/golden/G19b.yaml) / [SQL](../../tests/golden/G19b.sql) |
| G19c | F: `sql`（Having のエスケープハッチ・自前の`FROM`を持つサブクエリ） | DVD カテゴリの作品数以上の異なるタイトルをレンタルした会員。タグだけが展開され、サブクエリの中の物理名は書き換わらない | [YAML](../../tests/golden/G19c.yaml) / [SQL](../../tests/golden/G19c.sql) |
| G20 | D: 順序 op が `String` に適用 | 会員 ID の辞書順比較（`String` に `lt`/`gt` 等が許されることの確認） | [YAML](../../tests/golden/G20.yaml) / [SQL](../../tests/golden/G20.sql) |
| G21 | E: 時点式, J: `DateTime` | 直近 90 日以内にログインした会員（下限を含まない） | [YAML](../../tests/golden/G21.yaml) / [SQL](../../tests/golden/G21.sql) |
| G22 | E: 時点式, J: `DateTime` | 直近 90 日以内にログインした会員（下限を含む。90 日前ちょうどの会員が G21 と異なる） | [YAML](../../tests/golden/G22.yaml) / [SQL](../../tests/golden/G22.sql) |
| G23 | E: 時点式, J: `DateTimeTz` | 過去 90 日以内に登録した会員（下限を含まない） | [YAML](../../tests/golden/G23.yaml) / [SQL](../../tests/golden/G23.sql) |
| G24 | E: 時点式, J: `DateTimeTz` | 過去 90 日以内に登録した会員（下限を含む） | [YAML](../../tests/golden/G24.yaml) / [SQL](../../tests/golden/G24.sql) |
| G25 | M: 述語の左辺（起点自身を明示修飾） | 40 代の会員（`dim_members.AGE_GROUP` で明示修飾。G1 と同じ結果・同じSQL） | [YAML](../../tests/golden/G25.yaml) / [SQL](../../tests/golden/G25.sql) |
| G26 | K: 1 ホップ, M: 述語の左辺（population 起点の一側への到達のみ） | 関東地方在住の会員 | [YAML](../../tests/golden/G26.yaml) / [SQL](../../tests/golden/G26.sql) |
| G27 | K: 1 ホップ, M: 述語の左辺（population 起点の多側への到達のみ） | 返却期限を過ぎたレンタルがある会員 | [YAML](../../tests/golden/G27.yaml) / [SQL](../../tests/golden/G27.sql) |
| G28 | K: 1 ホップ（一側への到達と多側への到達の混在） | 関東地方在住かつ、返却期限を過ぎたレンタルがある会員（G26 ∧ G27） | [YAML](../../tests/golden/G28.yaml) / [SQL](../../tests/golden/G28.sql) |
| G29 | A: `aggregate_subsegment`, K: 多段（キー解決のみ） | レンタル明細を 3 件以上持つ会員 | [YAML](../../tests/golden/G29.yaml) / [SQL](../../tests/golden/G29.sql) |
| G30 | K: 多段, L: あり, M: 述語の右辺 | 価格改定期間が終わる前にレンタルした明細を持つ会員 | [YAML](../../tests/golden/G30.yaml) / [SQL](../../tests/golden/G30.sql) |
| G31 | A: `aggregate_subsegment`, M: 述語の左辺（集約サブセグメントから一側へ辿って population に届く到達） | ゴールド会員で、レンタル明細を 3 件以上持つ会員 | [YAML](../../tests/golden/G31.yaml) / [SQL](../../tests/golden/G31.sql) |
| G32 | K: 1 ホップ, `id`≠`name`（`fact_payments`） | 決済履歴が 2 件以上ある会員 | [YAML](../../tests/golden/G32.yaml) / [SQL](../../tests/golden/G32.sql) |
| G33 | K: 多段, L: あり, M: メトリック式 | レンタル時点の価格の合計が 3000 円以上の会員 | [YAML](../../tests/golden/G33.yaml) / [SQL](../../tests/golden/G33.sql) |
| G34 | N: `(N:1)*`（パターン1: 一側へのホップだけ） | 過去 90 日に DVD カテゴリの作品を 3 点以上レンタルした会員（集約対象は明細） | [YAML](../../tests/golden/G34.yaml) / [SQL](../../tests/golden/G34.sql) |
| G35 | N: `(1:N)(N:1)`（パターン2: 多側へ辿ってから一側へ辿る） | 明細に DVD カテゴリの作品を含むレンタルを 3 件以上した会員（集約対象はレンタル） | [YAML](../../tests/golden/G35.yaml) / [SQL](../../tests/golden/G35.sql) |
| G36 | N: `(1:N)(1:N)`（パターン3: 多側へ2回辿る） | メディアに破損イベントがあるレンタルを 3 件以上した会員 | [YAML](../../tests/golden/G36.yaml) / [SQL](../../tests/golden/G36.sql) |
| G38 | O: 同じ展開先と別の展開先 | 返却済みで DVD が 3 点以上のレンタルがあり、決済履歴もある会員（同じレンタルで 2 条件を満たす） | [YAML](../../tests/golden/G38.yaml) / [SQL](../../tests/golden/G38.sql) |
| G39 | O: 同じ展開先と基底側の列（`or` の中） | 返却済みのレンタルがあり、そのレンタルが DVD 3 点以上または会員が 40 代 | [YAML](../../tests/golden/G39.yaml) / [SQL](../../tests/golden/G39.sql) |
| G40 | O: EXISTS が2段の中で同じ展開先 | 返却済みのレンタルに、タイトル T1 かつレンタル日ありの明細がある会員（同じ明細で 2 条件を満たす） | [YAML](../../tests/golden/G40.yaml) / [SQL](../../tests/golden/G40.sql) |


G38〜G40 の期待 SQL は、多側への到達を `LEFT JOIN` で描いた基準の SQL と同じ会員を返すことを、DuckDB で確かめた（会員 7,564 人。選ばれた会員は G38 が 1,620 人、G39 が 4,410 人、G40 が 2,260 人）。確かめた会員のデータは、検証用に作ったもので、`tests/fixtures/duckdb/` には入っていない。

---

## 4. Negative cases（検証で落ちる入力）

semantic modelとsegment specは、それぞれ入力されたymlの正しさを確かめる検証項目が設定されている。

検査番号と N ケースの番号は [T5 到達に伴う検査の追加と番号体系を決める](../wayfinder/tickets/T5-validation-additions.md) が振り直した。N15・N24・N25・N26・N33 は、[T18 観点軸と Golden / Negative ケースを追加する](../wayfinder/tickets/T18-add-axes-and-cases.md) と [T22 経路の形 5 パターンをテストケースに追加する](../wayfinder/tickets/T22-path-shape-cases.md) が本セクションのテスト用 semantic model の実際のデータセット名で具体化した。

### Stage 1（`セグメント仕様` 単体）

| ID | 検査 | 概要 |
|---|---|---|
| N1 | segment-spec 1 | `version` が `"0.0.1"` 以外（例: `"0.0.2"`、省略） |
| N2 | segment-spec 2 | `set_expression.kind` が未知の値、または `kind` に対応する必須フィールドが欠落（例: `intersect` に `nodes` が無い）。サブセグメントの宣言を JSON にできない場合も含む（例: `value: !!binary aGVsbG8=`、`where` に文字列でないキー `1: x`） |
| N3 | segment-spec 3 | `op: in` に対して `value` がスカラー（リストでない）／`op: is_null` に `value` を書いてしまう |
| N4 | segment-spec 4 | 参照トークンにドットが 2 個以上（例: `field: "this.is.id.column"`） |

### Stage 2（semantic model との突き合わせ）

| ID | 検査 | 概要 |
|---|---|---|
| N5 | segment-spec 5 | `population` が semantic model に存在しないデータセット名、または `population_key` を持たないデータセットを指す |
| N6 | segment-spec 6 | `attribute_subsegment` の述語 `field` が `population`（`dim_members`）に存在しない field 名 |
| N7 | segment-spec 7 | `aggregate_subsegment.dataset` が宣言されていないデータセット名 |
| N8 | segment-spec 8 | `aggregate_subsegment` の述語 `field` が、その `dataset` に存在しない field 名 |
| N9 | segment-spec 9 | `{kind: field, name: X}` の `X` が、その述語と同じ `dataset` に存在しない field 名 |
| N10 | segment-spec 10 | `having.kind: metric` の `name` が宣言されていないメトリック名 |
| N10ds | segment-spec 10 | `having.kind: metric` のメトリックの `dataset` が、`aggregate_subsegment` の `dataset` と違う。起点 `fact_rental_lines` に `fact_rental_progress` のメトリック `rental_count` を当てる |
| N11 | segment-spec 11 | `op` と field の `datatype` が不整合（例: `String` の field に `gte` は許すが、`Boolean` の field に `like` を使う） |
| N12 | segment-spec 12 | `value` のスカラー型が field の `datatype` と不整合（例: `Integer` の field に文字列 `value` を渡す） |
| N13 | segment-spec 13 | `{kind: field, name: X}` の `X` の `datatype` が左辺の field と不整合（例: `RETURN_DATE`（Date）と `MEMBER_ID`（String）を比較） |
| N14 | segment-spec 14 | 述語が、経路が分かれた先の 2 つの多側への到達先を名指しする。起点 `fact_orders` で `{field: "fact_order_lines.QTY", op: gt, value: {kind: field, name: "fact_shipments.WEIGHT"}}` |
| N15 | segment-spec 15 | 起点から到達先への経路が形の規則 `(1:N)* → (N:1)*` を満たさない（経路の形パターン4「一側へ辿ってから多側へ辿る」）。起点 `fact_rental_progress` で `{field: "fact_payments.AMOUNT", op: gt, value: 50000}`。`fact_rental_progress → dim_members → fact_payments` は一側へ辿ってから多側へ辿る経路（`(N:1)(1:N)`）しか無く、`dim_members`（population）を経由するため `intersect` に書き直せる |
| N33 | segment-spec 15 | 経路の形パターン5「一側へ辿ってから多側へ辿る（population 以外）」。起点 `fact_rental_lines` で `{field: "fact_rental_shipments.STATUS", op: eq, value: delivered}`。`fact_rental_lines → fact_rental_progress → fact_rental_shipments` は一側へ辿ってから多側へ辿る経路（`(N:1)(1:N)`）しか無く、一側へ辿った先が `fact_rental_progress`（population 以外）のため書き直せない。逃がし先はエスケープハッチ |

### semantic model 単体

| ID | 検査 | 概要 |
|---|---|---|
| N16 | semantic-model 1 | `semantic_model` が 0 件、または 2 件以上 |
| N17 | semantic-model 2 | 同名のデータセット、または同一データセット内に同名 field が 2 つ |
| N18 | semantic-model 3 | field または metric の `datatype` が enum に無い値（例: `datatype: Str`） |
| N19 | semantic-model 3 | `relationships[].cardinality` が enum に無い値（例: `cardinality: one_to_thousand`） |
| N20 | semantic-model 4 | `population_key` が同一データセットに存在しない field 名を指す |
| N21 | semantic-model 5 | `population_key` を持つデータセットが 1 つも無い |
| N22 | semantic-model 6 | `relationships[].from` / `to` が未宣言のデータセット名、または `on[].from` / `to` がそのデータセットに存在しない field 名 |
| N23 | semantic-model 7 | 関係の有向グラフに閉路がある（`A → B → A`） |
| N24 | semantic-model 8 | `fact_rental_line_events` を宣言しつつ `fact_rental_lines` への `relationships` を書き忘れた場合。`fact_rental_line_events` から `dim_members` への経路が 0 本（到達不能）になる |
| N25 | semantic-model 8 | `fact_rental_line_events` が `fact_rental_lines` 経由に加えて `fact_rental_progress` へも直接 `relationships` を持つ場合。`fact_rental_line_events` から `dim_members` への単純路が 2 本（`fact_rental_lines` 経由・直接経由）になる |
| N26 | semantic-model 9 | `fact_payments → dim_members` の `on` が `population_key`（`MEMBER_ID`）を指すのに、`cardinality: one_to_many` と宣言されている |
| N27 | semantic-model 10 | データセットの `id` にドットが含まれる（例: `id: dim.products`） |
| N28 | semantic-model 11 | field の `name` にドットが含まれる（例: `name: a.b`） |
| N29 | semantic-model 12 | メトリック式が、`dataset` から多側へのホップ（1:N）を含む経路でしか到達できないデータセットの列を参照する |
| N30 | semantic-model 13 | `default_value` のスカラー型が、同じメトリックの `datatype` と不整合（例: `datatype: Date` に `default_value: abc`） |
| N31 | segment-spec 16 | `having: {kind: sql, ..., default_value: "abc"}` のように非 boolean の `default_value` を書く |
| N32 | segment-spec 17 | `having: {kind: sql, expression: "... {{ dim_products.CATEGORY }} ..."}` のように、having のタグに修飾あり（到達列）を書く |

---

## 5. 空けたままにするセル

**何を意図的にテストしないかの記録。** 埋めていないことが後から見えなくなるのを防ぐため、埋める理由の有無に関わらずここに残す。

| 項目 | テストしない理由 |
|---|---|
| Escape Hatch（`{kind: sql}`）内の式の意味・型・名前解決 | `segment-spec.md` の Escape Hatches が明記: 構文エラーはコンパイル時に出るが、意味・型・名前解決は検査しない |
| `relationships[].on` の結合で行が増えないこと（fan-out） | `semantic-model.md` の Relationships Important Notes が明記: 「結合して行が増えないことはこのツール内では検証しない」 |
| `relationships[].on` が結合相手を1行に定めること（有効期間の重複などデータ依存の要因） | `sql-generation.md` が明記: 「`on` が結合相手を1行に定めない場合の結果は宣言者の責任」（[T21](../wayfinder/tickets/T21-overlapping-validity-fanout.md)）。静的検査は原理的に不可能（データに依存する）。先行事例（MetricFlow / Malloy / Looker / Cube / `ASOF JOIN`）にも検知する例が無い |
| `having` の `value` の型と、参照するメトリックの `datatype` の整合性 | Stage 2 の検査 10〜12 は述語（`predicate`）側の field 型検査のみで、`having` 側の型検査は現行の検査項目に含まれない |
| 集約が業務的に意味を持つか | 宣言したこと自体が意味の表明であり、宣言の外側から意味を判定する手段を仕様が持たない |
| セグメントの実行結果が空集合になるか | 件数は実行して数えるものであり、コンパイル前に静的に判定できない |
| 生成 SQL の具体的な文字列 | [`sql-generation.md`](../spec/sql-generation.md) が未執筆のため。確定後に [Golden cases](#3-golden-cases-検証を通る入力) の各行へ追記する |
| 複数 dialect での実行可否 | `semantic_model` / `セグメント仕様` は現行で単一 dialect の物理名を前提にしている。dialect を跨ぐ判定は行わない |
| N33（経路の形パターン5）の逃がし先エスケープハッチの中身 | Escape Hatch内の式の意味・型・名前解決は検査しないという既存の記述（本表1行目）に紐づく。逃がした後の`{kind: sql}`式が正しいかは検査しない |
| `relationships[].on`の有効期間の終わりが`NULL`のとき、最新バージョンが結合から外れること | [T1](../wayfinder/tickets/T1-reachability-graph.md)の決定8で、`VALID_TO`が`NULL`の行の扱いはツール側では何もしないと決めた。データモデル側（`VALID_TO`に将来日付やセンチネル値を入れる等）の設計の問題として記録する |
