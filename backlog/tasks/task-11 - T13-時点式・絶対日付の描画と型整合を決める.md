---
id: TASK-11
title: T13 時点式・絶対日付の描画と型整合を決める
status: Done
assignee: []
created_date: '2026-12-26T18:16:17Z'
updated_date: '2026-12-26T18:42:04Z'
field_updated_at:
  labels: '2026-12-26T18:38:54.436Z'
  content: '2026-12-26T18:42:04.908Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies:
  - TASK-61
references:
  - 仕様書
  - テストケースと-golden
documentation:
  - docs/wayfinder/research/R3-sqlglot.md
decisions:
  - decision-77
  - decision-78
  - decision-79
  - decision-80
  - decision-81
  - decision-82
ordinal: 11000
workflow_history:
  - at: '2026-12-26T18:16:17Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`{kind: relative_date}` と絶対日付の描画を確定する。

決めること:

- 時点式の描画を dialect に合わせて確定する。`segment-spec.md` は既に 3 パターンを書いている

  | 入力 | 現在の記述 |
  | --- | --- |
  | `offset: 0` | `CURRENT_DATE` |
  | `offset: -90` | `CURRENT_DATE - INTERVAL '90' DAY` |
  | `offset: 7` | `CURRENT_DATE + INTERVAL '7' DAY` |

- 型が食い違うときに `CAST` を入れるか、暗黙変換に任せるか。`segment-spec.md` の Point-in-time 表は `offset: 0` を `DATE`、オフセット付きを `TIMESTAMP` としている。`Date` 型の field と `TIMESTAMP` 値を比較する形になる
- 絶対日付を `CAST('2026-08-13' AS DATE)` と素の文字列リテラルのどちらで描画するか。`segment-spec.md` の Absolute dates は両方の SQL を並べているが、どちらを正規形にするかを決めていない
- YAML の date 型と ISO 8601 文字列が同じ SQL に落ちることを確認する（`test-cases.md` の G16 / G17）
- `DateTime` / `DateTimeTz` の列で境界が 0 時になる挙動を、spec 本文にどう残すか
- `unit` が `day` のみである制約をどう描画に反映するか

### 前提

- 基準時刻は `CURRENT_DATE` 一本である。`datatype` で切り替えない。将来は `relative_timestamp` などの `kind` を追加して対応する。
- タイムゾーンは warehouse のセッション設定に依存する。クエリ中で宣言する場所は作らない。

---
元ファイル: `docs/wayfinder/tickets/T13-temporal-rendering.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 relative_date の時点式の描画を dialect に合わせて確定する
- [x] #2 型が食い違うときに CAST を入れるか暗黙変換に任せるかを決める
- [x] #3 絶対日付を CAST と素の文字列リテラルのどちらで描画するかを決める
- [x] #4 YAMLの date 型と ISO 8601 文字列が同じSQLになるようにする（G16 / G17）
- [x] #5 DateTime / DateTimeTz 列の境界が0時になる挙動を spec にどう残すかを決める
- [x] #6 unit が day のみである制約を描画にどう反映するかを決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

時点式は既存の3パターンを使い、絶対日付は常に CAST('<値>' AS DATE) にする。

- Date 型の field と時点式の型が違っても CAST を付けない。DuckDB と Snowflake で結果が同じためである。
- 素の文字列リテラルは採らない。golden比較が CAST の有無を吸収しないためである。
- unit は DAY を固定で出力する。変換テーブルは作らない。
- DateTime / DateTimeTz の境界を確認する G21〜G24 を追加した。

### Resolution

**時点式・絶対日付は次の規則で描画する。型が食い違う場合も明示的な `CAST` は挿入せず、warehouse の暗黙変換に任せる。**

#### 決定1: `relative_date` の描画は `segment-spec.md` の既存 3 パターンをそのまま採用する

T6（TASK-61） が正規形を ANSI（`dialect=""`）と決定済みであり、`segment-spec.md` の Point-in-time 表（`CURRENT_DATE` / `CURRENT_DATE - INTERVAL '90' DAY` / `CURRENT_DATE + INTERVAL '7' DAY`）は元々 ANSI 相当のため、書き換えは発生しない（T6 Resolution）。

#### 決定2: `Date` 型 field と `relative_date`（`offset≠0`）の型不一致は、暗黙変換に任せる

`offset≠0` の `relative_date` は `CURRENT_DATE ± INTERVAL 'N' DAY` の形で描画され、この式の結果型は `TIMESTAMP` 系になる（DuckDB: `TIMESTAMP`、Snowflake: `TIMESTAMP_NTZ(9)`）。`Date` 型の field と比較すると型が食い違うが、`CAST` は挿入しない。

理由:

- `DATE` 列と `TIMESTAMP` 系の値を演算子（`>` / `>=` / `<` / `<=`）で直接比較しても、DuckDB・Snowflake のいずれもエラーにならない。`DATE` 側が `TIMESTAMP` へ暗黙に拡大変換される
- `Date` 型の field は時刻を持たないため、暗黙変換で `TIMESTAMP` に格上げしても常に 0 時になる。境界値側（`CURRENT_DATE ± INTERVAL`）も常に 0 時になるため、`gt` / `gte` / `lt` / `lte` の判定結果は、値側を明示的に `CAST(... AS DATE)` で `DATE` に正規化した場合と完全に一致する（本チケットの検討中に両エンジンで実測、全 4 演算子で一致を確認）
- したがって `CAST` を挿入する選択肢と挿入しない選択肢は、動作として等価である。`CAST` を増やす理由が無い

#### 決定3: `DateTime` / `DateTimeTz` 型 field の境界 0 時挙動は、既存の記述を維持し、`Date` 型が対象外であることを明記する

`segment-spec.md` の Important Notes が既に「`DateTime` / `DateTimeTz` の列では境界が 0 時になる」と明記している。決定2の実測により、この挙動は `Date` 型 field には及ばない（`Date` 型は時刻を持たず常に 0 時同士の比較になる）ことを確認した。この区別を明確にする一文を追記する（文書の改修を参照）。

#### 決定4: 絶対日付は常に `CAST('<値>' AS DATE)` で描画する

`segment-spec.md` の Absolute dates は、`CAST('...' AS DATE)` と素の文字列リテラルの両方を例示していたが、正規形を `CAST` に固定する。

理由:

- 実行結果は DuckDB・Snowflake のいずれでも両者で一致する（実測済み）が、golden 比較のパイプライン（R3（`docs/wayfinder/research/R3-sqlglot.md`） が確立した `qualify` のみの正規化）は `CAST` の有無を吸収しない。どちらかに固定しないと、YAML の date 型と ISO 8601 文字列（`test-cases.md` の G16 / G17）が異なる SQL 文字列に落ちてしまう
- 値の型を `CAST` で明示するほうが、warehouse の暗黙変換ルールに依存しない

YAML の date 型と ISO 8601 文字列は、コンパイラが両方とも同じ内部表現（ISO 8601 形式の日付）に正規化してから `CAST('<ISO8601>' AS DATE)` として描画する。この正規化はコンパイラの責務であり、golden 比較の `qualify` 側には委ねない。

#### 決定5: `unit` は `day` のみを前提にハードコードする

`unit` の列挙値は現在 `day` のみ（`segment-spec.md` Units 節）。描画時は SQL の単位語 `DAY` を固定で出力し、汎用的な単位変換テーブルは用意しない。将来 `unit` に別の値が加わる、または `relative_timestamp` 等の別 `kind` が追加される時点で、その時の設計として汎用化を検討する。

#### 決定6: `DateTime` / `DateTimeTz` 型 field の境界確認用 golden case を追加する

`test-cases.md` の golden case（G1〜G20）は、時点式・絶対日付の確認に `Date` 型の `RENTAL_DATE` しか使っておらず、`DateTime` / `DateTimeTz` 型 field の境界挙動（決定3）を確認する golden case が無かった。次を追加する。

- テスト用 semantic model の `dim_members` に `ACCOUNT_CREATED_AT`（`DateTimeTz`）を追加する。本来は T17（TASK-15） のスコープだが、このチケットで前倒しして追加した
- 観点表に軸 J「対象 field の日付型」（`Date` / `DateTime` / `DateTimeTz`）を追加する
- golden case に G21〜G24 を追加する（`LAST_LOGIN_AT` の `gt`/`gte` ペア、`ACCOUNT_CREATED_AT` の `gt`/`gte` ペア）

詳細は `test-cases.md` 本体を参照。

#### このResolutionの前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| T6 の正規形（ANSI, `dialect=""`）は `segment-spec.md` の既存記法と一致し、書き換えを要しない | `T6-dialect.md` Resolution | 検査で保証される（R3 の実測に基づく） |
| `CURRENT_DATE - INTERVAL '90' DAY`（ANSI 構文）は DuckDB で `TIMESTAMP`、Snowflake で `TIMESTAMP_NTZ(9)` になる | 本チケットの検討中に DuckDB 1.5.5 の `typeof()` と Snowflake サンドボックス接続の `DESCRIBE RESULT` で実測 | 検査で保証される（DuckDB・Snowflake の 2 エンジンで確認。他エンジンは未検査） |
| `DATE` 列と `TIMESTAMP` 系の値を直接比較しても、エラーにならず暗黙変換される | 同上。`DATE` 列を持つテーブルを作り `WHERE d {op} CURRENT_DATE - INTERVAL '90' DAY` を全 4 演算子で実行して確認 | 検査で保証される（同上） |
| `Date` 型 field に対しては、暗黙変換と値側を `CAST(... AS DATE)` で正規化する方法とで、`gt`/`gte`/`lt`/`lte` の結果が完全に一致する | 同上。両方の書き方で該当行数を比較して確認 | 検査で保証される（同上） |
| `DateTime` 型 field（時刻を持つ）では、`gt`/`gte` の差が境界日 0 時ちょうどの行だけになる | 同上。`TIMESTAMP` 列に 0 時と正午の 2 行を入れて実測 | 検査で保証される（同上） |
| 絶対日付は `CAST` ありと素のリテラルで実行結果が一致するが、golden 比較の `qualify` はこの差を吸収しない | 実行結果の一致は DuckDB・Snowflake で確認。`qualify` の非吸収は sqlglot 30.18.0 で実測 | 検査で保証される |
| 実在する投入先 warehouse は 0.0.1 では決まっていない | `T6-dialect.md` 前提 | **検証しないと明記されている** |

#### 文書の改修

| 文書 | 改修内容 | 担当 |
| --- | --- | --- |
| `segment-spec.md` | Absolute dates を `CAST` 正規形に統一。Important Notes に「`offset≠0` の時点式は `CAST` を付けない」「`Date` 型 field は境界0時挙動の対象外」の一文を追加 | 本チケットで実施済み |
| `test-cases.md` | `ACCOUNT_CREATED_AT`（`DateTimeTz`）追加、観点軸 J 追加、golden case G21〜G24 追加 | 本チケットで実施済み |
| `sql-generation.md` | 決定2・決定4・決定5 の描画規則（型不一致時は`CAST`を付けない、絶対日付は常に`CAST`、`unit`は`DAY`固定でハードコード）を反映する | T16（TASK-14） |

#### 他チケットへの申し送り

| チケット | 送る内容 |
| --- | --- |
| T17（TASK-15） | `dim_members.ACCOUNT_CREATED_AT`（`DateTimeTz`）は本チケットで追加済み。モデルを拡張する際はこの field をそのまま前提にし、重複して定義し直さないこと |
| T16（TASK-14） | 決定2（型不一致時は `CAST` を付けない）・決定4（絶対日付は常に `CAST`）・決定5（`unit` は `DAY` 固定でハードコード）を `sql-generation.md` に反映すること |
<!-- SECTION:FINAL_SUMMARY:END -->
