---
id: TASK-4
title: R2 時点解決（as-of / SCD）の宣言方法の先行事例を調べる
status: Done
assignee: []
created_date: '2026-12-26T18:16:12Z'
updated_date: '2026-12-26T18:41:59Z'
field_updated_at:
  labels: '2026-12-26T18:38:48.969Z'
  content: '2026-12-26T18:41:59.518Z'
labels:
  - wayfinder:research`（AFK）
milestone: m-3
dependencies: []
references:
  - 仕様書
documentation:
  - docs/wayfinder/research/R2-as-of-resolution.md
decisions:
  - decision-4
ordinal: 4000
workflow_history:
  - at: '2026-12-26T18:16:13Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
- 成果物: `docs/wayfinder/research/R2-as-of-resolution.md`

### Question

`semantic-model.md` は `relationships[].on` に非等値（`gte` / `lt`）を書けるようにしている。これにより SCD Type 2 の期間結合を関係の宣言に埋め込める。この「時点解決を関係の宣言に埋める」やり方は先行事例と比べて妥当か。

調べる対象:

- Apache Ossie の時間次元 / SCD の扱い
- dbt の snapshot（SCD2）と MetricSlow / MetricFlow の join-to-time-spine
- Cube の time dimension と rollup
- Malloy の時間結合
- 各 warehouse の `ASOF JOIN` 構文（Snowflake / DuckDB / BigQuery / Databricks）の可用性

知りたいこと:

1. 時点解決を**関係の宣言側**に埋めるのか、**問い側**で「どの時点で解決するか」を指定するのか
2. 有効期間が重複していて 1 行に定まらないときの扱い（先行事例は検知するのか）
3. `ASOF JOIN` が使える dialect の範囲 ── 正規形をどう描画するかに影響する

**注**: この環境に `research` スキルは存在しない。`ToolSearch` で `WebSearch` / `WebFetch` を取得して調べる。`git` は触らない。

---
元ファイル: `docs/wayfinder/tickets/R2-prior-art-as-of.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 時点解決を関係の宣言側に埋めるか、問い側で指定するかを調べる
- [x] #2 有効期間が重複するときの扱いと、先行事例が検知するかを調べる
- [x] #3 ASOF JOIN が使える dialect の範囲を調べる
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

時点解決を `relationships[].on` の非等値条件で宣言する方式は、主流から外れていない。

- 時点の選択は関係の宣言が固定する。spec に 1 行で書くべきである。
- 有効期間の重複を検知する先行事例は無い。重複は集約サブセグメントで二重計上になる。扱いは T21 で決める。
- 正規形に `ASOF JOIN` は採れない。無い dialect があり、不等号を 1 本しか受けず、結果の意味も変わる。
- `VALID_TO` の NULL の扱いは T12 の論点に追加した。

### Resolution

成果物: `docs/wayfinder/research/R2-as-of-resolution.md`。Ossie / dbt snapshot + MetricFlow / Cube / Looker / Malloy と、7 つの warehouse の `ASOF JOIN` を調査。

分かったことの要点:

1. **先行事例は 2 系統に分かれる。** (A) は ON 句に任意条件を書かせる型で、Looker `sql_on` / Cube `joins[].sql` / Malloy `on <boolean expression>` が該当する。(B) は有効期間列を役割マーカーとして宣言する型で、結合条件は engine が生成する。MetricFlow の `validity_params` が該当する。時点を問い側から取れるのは **(B) だけ**である。(A) は宣言側に固定される。`on` に非等値を並べる pickset の方式は **(A) を構造化した中間形**であり、主流から外れていない。
2. **(A) を選んだ帰結を spec に明示する必要がある。** 「同じ履歴表を別の時点で見たい」という要望に対する答えが「データセットをもう 1 つ宣言する」になる。この帰結として、**時点の選択は関係の宣言が固定する**ことを spec に 1 行で書くべきである。既存の不変条件（関わり方の数だけデータセットを宣言する）と整合するため、破綻ではない。
3. **有効期間の重複を検知する先行事例は 1 つも無い。** 各事例の挙動は次のとおり。

   | 先行事例 | 重複時の挙動 |
   | --- | --- |
   | MetricFlow | 要件として文書化するだけ |
   | Malloy | "explodes silently" |
   | `ASOF JOIN` | tie のとき非決定的に 1 行返す（Snowflake は明文、DuckDB は再現報告あり） |

   pickset の出力はセグメント（重複なし集合）である。そのため属性到達では、重複期間があっても結果を壊さない（`EXISTS` 意味論になる）。壊れるのは**集約サブセグメント**である。メトリックが重複分だけ二重計上される。この非対称の明文化が必要。静的検査は原理的に不可能（データ依存）。
4. **正規形に `ASOF JOIN` は採れない。** 理由は次の 4 つ。

   1. BigQuery / PostgreSQL / Trino に無い
   2. 「等値 n 個＋不等号ちょうど 1 個」しか受けないため、`gte VALID_FROM` + `lt VALID_TO` の 2 本を表現できない
   3. 意味が変わる。範囲条件は区間内の全バージョンを返すが、`ASOF` は直前の 1 行だけを返す。有効期間に穴があるデータでは結果が異なり、宣言した `lt VALID_TO` が無視される
   4. tie が非決定的で、golden 比較と相性が悪い

   正規形は `on` をそのまま AND で並べた範囲条件 JOIN である（MetricFlow の生成 SQL と同型）。`ASOF JOIN` は T14 最適化の許容範囲を決める（TASK-12） で「特定 dialect の最適化として将来検討しうるが正規形ではない」と位置づける。
5. **`VALID_TO` の `NULL` 扱いを決める必要がある。** MetricFlow は `(... < valid_to OR valid_to IS NULL)` を生成する。dbt snapshot は番兵値（`9999-12-31`）を選べる。pickset の `on` は列対列の比較しか書けない。そのため engine が `OR IS NULL` に展開するか、番兵値を宣言者に要求するかの二択になる。後者が `semantic-model.md` の既存の逃がし方（複合キーはサロゲートキー、計算列は view）と一貫する。→ T12 op から SQL への対応表と 3VL の扱いを決める（TASK-10） に論点として追記した。

重複期間の fan-out の扱いは、マップの Not yet specified から T21 重複期間の fan-out の扱いを決める（TASK-20） に昇格させた。
<!-- SECTION:FINAL_SUMMARY:END -->
