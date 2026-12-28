---
id: TASK-61
title: T6 正規形の dialect を決める
status: Done
assignee: []
created_date: '2026-12-26T18:16:51Z'
updated_date: '2026-12-26T18:42:02Z'
field_updated_at:
  labels: '2026-12-26T18:38:51.714Z'
  content: '2026-12-26T18:42:02.199Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies:
  - TASK-5
references:
  - 仕様書
  - dialect
decisions:
  - decision-40
ordinal: 61000
workflow_history:
  - at: '2026-12-26T18:16:52Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`sql-generation.md` が示す正規形を、どの dialect で書くかを決める。

候補:

| 候補 | 理由 |
| --- | --- |
| ANSI（sqlglot 既定） | `segment-spec.md` の既存の記述に近い |
| DuckDB | ローカルで実際に実行して検算できる |
| 特定の warehouse（BigQuery / Snowflake など）を 1 つ | 実際に投げる先に合わせられる |

dialect を変えると描画が変わる箇所は次のとおり。R3 sqlglot による正規化と golden 比較の実際を調べる（TASK-5） で実測済みである。

| 構文 | 差 |
| --- | --- |
| `INTERVAL` | `INTERVAL '30' DAY`（duckdb / bigquery / trino）対 `INTERVAL '30 DAY'`（postgres / snowflake） |
| `INTERSECT` | `INTERSECT` 対 `INTERSECT DISTINCT`（bigquery） |
| `ILIKE` | そのまま出るか、`LOWER(x) LIKE LOWER(y)` に展開されるか（bigquery / trino / mysql / oracle） |
| 識別子 | `snowflake` は大文字に寄せ、`duckdb` / `postgres` / `trino` は小文字に寄せる |

このほか `EXCEPT` / `MINUS`、`FILTER (WHERE ...)`、`ASOF JOIN` の可用性も分かれる。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 既存の spec は ANSI 寄りの記法で書かれている | `segment-spec.md` の Point-in-time 表（`CURRENT_DATE - INTERVAL '90' DAY`） | **未検査。** この記法が ANSI に一致することを確かめる検査は無い。これに合わせるか `segment-spec.md` 側を書き換えるかを決める必要がある |
| エスケープハッチの中身は dialect 固有である | `segment-spec.md` の Escape Hatches の Important Notes | **未検査。** dialect 固有であることを検査する仕組みは無く、Important Notes の記述に留まる |
| 物理名は `MEMBER_ID` のように大文字である | `test-cases.md` のテスト用 semantic model と `semantic-model.md` の Examples | **未検査。** 大文字であることを要求する検査は無い。`semantic-model.md` の Fields は「Case sensitive/他バイト文字を含む物理名が使えるDB・WHでは、二重引用符で囲むなど、その製品でサポートされる方法で記述する」としか書いていない |
| 複数 dialect 対応は扱わない | `test-cases.md` の空けたままにするセル（「dialect を跨ぐ判定は行わない」） | **検証しないと明記されている** |

物理名の大文字は「観察」なので、`snowflake` で正規化すると見た目が揃うという利点は**このリポジトリのサンプルに限った話**である。利用者のモデルが小文字なら逆になる。この利点を dialect 選択の根拠に使うかどうかは、判断の中で明示する必要がある。

---
元ファイル: `docs/wayfinder/tickets/T6-dialect.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 sql-generation.md の正規形を書く dialect を、ANSI、DuckDB、特定の warehouse から決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

0.0.1 の正規形は ANSI で書く。コードでは sqlglot の `dialect=""` を使う。

- 特定の warehouse は不採用。投入先が決まっていない。
- ANSI・DuckDB・Snowflake は、`INTERVAL`、`INTERSECT`、`ILIKE` の描画に実質的な差が無い。
- segment-spec の既存の記法を書き換えずに済む。

複数 dialect 対応の設計は T26 に切り出した。識別子の大小規則は T7 で決める。

### Resolution

**0.0.1 の正規形は ANSI（sqlglot の中立 dialect `''`）で書く。**

判断の要点は次のとおりである。

- 実在する投入先 warehouse は決まっていない。特定 warehouse を選ぶ根拠になる事実が無い
- ANSI・DuckDB・Snowflake は、今回必要な構文（`INTERVAL`、`INTERSECT`、`ILIKE`）で実質的な描画差が無い（`R3-sqlglot.md` の実測、および Snowflake 公式ドキュメントで `INTERVAL '30' DAY` / `INTERVAL '30 DAY'` の両方が正式構文であることを確認済み）。差が出るのは BigQuery だけで、`INTERSECT DISTINCT` の明記と `ILIKE` 非対応（`LOWER(x) LIKE LOWER(y)` への書き換え）が要る
- `segment-spec.md` の既存の記法（`CURRENT_DATE - INTERVAL '90' DAY`）が元々 ANSI 相当のため、書き換えが発生しない
- **実装上の注意:** sqlglot に `"ansi"` という名前の dialect は無い。コードでは `dialect=""`（空文字）を使う。`sql-generation.md`（T16）で「ANSI」と表記する箇所には、この対応を注記すること
- 識別子の大小規則は本チケットでは決めない。T7 識別子の命名規則を決める（TASK-62） に委ねる

**複数 dialect 対応の設計（将来の拡張方法）は本チケットの範囲外とし、T26 複数 dialect 対応の設計方針を決める（TASK-25） に切り出した。** 「複数 dialect 対応は扱わない」というこのマップの Out of scope 決定は、0.0.1 で 1 dialect のみを対象にするという意味であり、将来の拡張性を放棄する判断ではない。
<!-- SECTION:FINAL_SUMMARY:END -->
