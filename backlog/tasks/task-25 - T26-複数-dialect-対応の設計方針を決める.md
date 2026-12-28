---
id: TASK-25
title: T26 複数 dialect 対応の設計方針を決める
status: Done
assignee: []
created_date: '2026-12-26T18:16:27Z'
updated_date: '2026-12-26T18:42:09Z'
field_updated_at:
  labels: '2026-12-26T18:38:59.534Z'
  content: '2026-12-26T18:42:09.849Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies:
  - TASK-61
references:
  - 仕様書
documentation:
  - docs/wayfinder/research/R3-sqlglot.md
decisions:
  - decision-116
  - decision-117
  - decision-118
  - decision-119
  - decision-120
  - decision-121
ordinal: 25000
workflow_history:
  - at: '2026-12-26T18:16:27Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

0.0.1 は単一 dialect（ANSI）のみを対象にする（T6（TASK-61））。「複数 dialect 対応は扱わない」というこのマップの Out of scope 決定は、0.0.1 のスコープに関する判断であり、将来の拡張性を放棄する判断ではない。将来別の dialect に対応するときの設計を、0.0.1 の時点でどこまで織り込むかを決める。

決めること:

- T12 op から SQL への対応表と 3VL の扱いを決める（TASK-10）・T13 時点式・絶対日付の描画と型整合を決める（TASK-11）・T10 集合式の描画と CTE 化方針を決める（TASK-8） の対応表を、`op × dialect` の 2 次元で設計するか。0.0.1 では 1 列だけ埋める形にするか
- dialect を追加するとき、golden file をどう持つか。`test-cases.md` の期待 SQL を dialect ごとに分けて持つ形（例: `cases/<case>/expected.<dialect>.sql`）を想定しておくか
- エスケープハッチ（`{kind: sql}`）と semantic model の `fields[].expression` は物理名であり dialect 固有である（T6 の Resolution（TASK-61））。モデルを別 warehouse に移すとき、この 2 箇所の書き直しをどう運用するか
- **semantic model / segment spec での dialect 指定方法。** ファイル全体を 1 dialect として宣言し、別 dialect には別ファイルを作らせるか。それとも、dialect ごとに上書きが必要なノードだけを選んで書ける構文（ノード単位の override）を備えるか
- 上記の override 構文を 0.0.1 の時点で設計に入れておくか、将来拡張時に足す前提にするか

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 「複数 dialect 対応は扱わない」は 0.0.1 のスコープの判断であり、将来の拡張性を放棄する判断ではない | T6 の Resolution（TASK-61） | **未検査。** この解釈が今後の判断でも覆らないことを保証する仕組みは無い |
| 正規形から `ASOF JOIN` を排除済みのため、残る dialect 差（`INTERVAL` 表記・`INTERSECT DISTINCT`・`ILIKE` 展開・識別子の大小）は、いずれも同じ演算の描画の違いに留まる | R2（TASK-4）、R3（`docs/wayfinder/research/R3-sqlglot.md`） | **検査で保証される。** ただし CDP 自身の Validation 検査ではなく、R2 / R3 が sqlglot・DuckDB・Snowflake 公式ドキュメントを実際に動かして確認した結果である |
| エスケープハッチの中身と semantic model の `fields[].expression` は物理名であり dialect 固有である | `segment-spec.md` の Escape Hatches、`semantic-model.md` の Fields | **未検査。** dialect 固有であることを検査する仕組みは無く、記述に留まる |

---
元ファイル: `docs/wayfinder/tickets/T26-multi-dialect-strategy.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 op の対応表を `op × dialect` の 2 次元で設計するか決める
- [x] #2 dialect を追加するときの golden file の持ち方を決める
- [x] #3 エスケープハッチと `fields[].expression` の書き直し運用を決める
- [x] #4 dialect の指定をファイル単位にするか、ノード単位の override にするか決める
- [x] #5 override 構文を 0.0.1 の設計に入れるか決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

- dialect はファイル単位で宣言し、別 dialect は別ファイルにする。ノード単位の override は、分岐が 2 箇所だけなので採らない。
- `dialect` フィールドをトップレベルに予約した。値は 0.0.1 では定めない。
- 対応表は ANSI の 1 列のままにする。空列は埋まる保証が無いので作らない。
- golden の dialect 分割は、想定を 1 行残すだけにする。
- 移行時の書き直し手順は 2 つのガイドに書く。自動変換は無い。

### Resolution

**将来複数 dialect に対応するとき、宣言の粒度をファイル単位にする。0.0.1 では、この方針に沿った拡張ポイント（`dialect` フィールドの位置）だけを spec に予約し、対応表の2次元化・ノード単位の override 構文は採らない。**

判断の要点は次のとおりである。

#### 決定1: dialect 宣言はファイル単位。ノード単位の override 構文は採らない

`semantic model` / `セグメント仕様` のファイル全体を1つの dialect として宣言し、別 dialect には別ファイルを作らせる。`fields[].expression` やエスケープハッチの `expression` を dialect ごとに書き分けられる override 構文は備えない。

dialect 固有になり得る箇所は `fields[].expression` とエスケープハッチの2箇所だけである（前提表）。この分岐の少なさに対して、ノード単位の override 構文を持ち込むほどの複雑さは要らない。また T10（TASK-8） が population の抽象化を避けた判断（今から抽象化せず、必要になったら機械的に置き換える）と同じ方向である。別 dialect に対応するときは、ファイルを複製してから `fields[].expression` とエスケープハッチを書き直す、という機械的な移行になる。

#### 決定2: `dialect` フィールドはファイルのトップレベルに置く。値は 0.0.1 では定めない

`segment-spec.md` の `Segment` と `semantic-model.md` の `Semantic Model` に、`version` と同階層で `dialect` フィールドを追加した（本チケットで実施済み）。

トップレベルに置く理由は2つある。

1. `dialect` は `version` と同種の情報である。「ファイル全体をどう解釈するか」を決めるメタ情報であり、モデルやセグメントの中身（`name` / `datasets` / `population` 等）とは性質が違う
2. `semantic_model[]` は「1件のみ」という制約がある（`semantic-model.md` の Schema）。モデル単位で `dialect` を分ける拡張性を持たせても、この制約下では意味を持たない。決定1で「複数 dialect 対応は別ファイルを作る」と決めた以上、モデル単位で dialect を分ける発想とは方向が逆になる

`dialect` の型・許容値（enum の値）・必須かどうか・省略時の既定値は決めていない。実在する投入先 warehouse が未定な現状（T6（TASK-61） 前提）では、値まで決めても検証できない。両文書の Enumerations 節に「0.0.1 は値を定めない」小節を追加し、フィールドの位置だけを予約した。値は将来の dialect 対応チケットが、対象 dialect を見ながら決める。

#### 決定3: `op × dialect` 対応表は1列のまま。dialect 依存の論点だけ注記として残す

T12（TASK-10）・T13（TASK-11）・T10（TASK-8） が確定した対応表を、`sql-generation.md` で `op × dialect` の2次元に広げることはしない。0.0.1 は ANSI 1列のみを埋め、残りの列を空けて表の骨格だけ先に作ることもしない。

空列を今から表に持たせても、実際に埋まる保証が無い。将来 dialect を追加するチケットで、対象 dialect が決まった時点で表の骨格ごと作れば十分である。今は「どの構文が dialect 依存か」という論点だけを文章で残す。対象は次のとおりである（T6（TASK-61）・R3（`docs/wayfinder/research/R3-sqlglot.md`） が実測済み）。

| 構文 | 差 |
| --- | --- |
| `INTERVAL` | `INTERVAL '30' DAY` 対 `INTERVAL '30 DAY'` |
| `INTERSECT` | `INTERSECT` 対 `INTERSECT DISTINCT`（bigquery） |
| `ILIKE` | そのまま出るか `LOWER(x) LIKE LOWER(y)` に展開されるか |
| 識別子 | dialect ごとに大文字化・小文字化の既定が異なる |
| `NOT IN` | 語順（`NOT x IN (...)` 対 `x NOT IN (...)`）が dialect / 実装依存になりうる（T12（TASK-10） 決定4） |
| `EXCEPT` / `MINUS` | 構文自体の可用性が dialect で分かれる |
| `FILTER (WHERE ...)` | 構文自体の可用性、意味的な書き換えの有無が dialect で分かれる |
| `ASOF JOIN` | 構文自体の可用性が dialect で分かれる（R2（TASK-4）） |

#### 決定4: golden file の dialect 分割は、想定として `sql-generation.md` に書き残す

T15（TASK-13） が単一 dialect 前提で決めた golden file の配置（`docs/test-plan/golden/G*.sql`、1ファイル1ケース）は変更しない。将来 dialect を追加したとき、`cases/<case>/expected.<dialect>.sql` のように分ける想定があることだけを、`sql-generation.md` に1行残す。

書き残すコストは低く、R3（`docs/wayfinder/research/R3-sqlglot.md`） の「分からなかったこと」に既に挙がっている論点（本数が許容できるかは未判断）を、将来の担当者が再発見する手間を省ける。

#### 決定5: エスケープハッチ・`fields[].expression` の書き直し運用は、ガイドに手順を明記する

モデルを別 warehouse に移すときの運用手順を、T24（TASK-23）（セグメント作成者向け）と T25（TASK-24）（モデリング向け）の両ガイドに明記する。

手順の要点: dialect を移行するときは、新しい dialect 用にファイルを複製し、`fields[].expression` とエスケープハッチの `{kind: sql}` を書き直す。ツールによる自動変換は無い。

「利用者は生成 SQL 側の別名を知る必要はない」（`segment-spec.md` の Escape Hatches Important Notes）という既存の利用者への配慮と同じ方向である。手順を明記しないと、実際に移行が起きたときに書き直し漏れのコピーが量産されるリスクがある。

#### 決定6: T12・T14 からの申し送りは、対象 dialect が決まるまで持ち越す

T12（TASK-10）（`ilike` の書き換え・`not_in` の語順）と T14（TASK-12）（`EXCEPT` → `NOT EXISTS`・`ASOF JOIN`）から、本チケットに「対象 dialect が決まった時点で再検討する」という申し送りが来ていた。

実在する投入先 warehouse が未定という前提（T6（TASK-61））は本チケットの時点でも変わっていない。新しい判断を下す材料が無いため、将来の dialect 対応チケットにそのまま持ち越す。

#### 文書の改修

| 文書 | 改修内容 | 担当 |
| --- | --- | --- |
| `docs/spec/semantic-model.md` | `Semantic Model` の Schema に `dialect` フィールドを追加。Enumerations 節に `Dialect` 小節を追加 | 本チケットで実施済み |
| `docs/spec/segment-spec.md` | `Segment` の Schema に `dialect` フィールドを追加。Enumerations 節に `Dialect` 小節を追加 | 本チケットで実施済み |
| `docs/spec/sql-generation.md` | 決定3の dialect 依存の論点表と、決定4の golden file 分割の想定を反映する | T16（TASK-14） |
| `docs/guide/`（セグメント作成者向け） | 決定5の運用手順を反映する | T24（TASK-23） |
| `docs/guide/`（モデリング向け） | 決定5の運用手順を反映する | T25（TASK-24） |

#### 他チケットへの申し送り

| チケット | 送る内容 |
| --- | --- |
| T16（TASK-14） | 決定2（`dialect` フィールドは spec に追加済み。`sql-generation.md` 側の追記は不要）、決定3（対応表は1列のまま、dialect 依存の論点表を注記として反映）、決定4（golden file の dialect 分割の想定を1行残す） |
| T19（TASK-17） | 決定4（golden file は現行どおり単一ファイルで埋めてよい。将来の dialect 分割はこのチケットの対象外） |
| T24（TASK-23） | 決定5（dialect 移行時の書き直し手順をガイドに明記する） |
| T25（TASK-24） | 決定5（dialect 移行時の書き直し手順をガイドに明記する） |

#### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| `semantic_model[]` は1件のみという制約がある | `semantic-model.md` の Semantic Model Schema | **未検査。** Schema の記述に留まり、これを強制する検査の有無は本チケットで確認していない |
| 実在する投入先 warehouse は0.0.1では決まっていない | `T6-dialect.md` 前提 | **検証しないと明記されている** |
<!-- SECTION:FINAL_SUMMARY:END -->
