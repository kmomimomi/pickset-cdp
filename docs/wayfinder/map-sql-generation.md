# SQL 生成規則の確定と期待 SQL の反映

`wayfinder:map` / local-markdown tracker

**このマップは完了した。** 新しい作業は [マーケターの実務に合わせた仕様とガイドの見直し](./map-marketer-practice.md) で扱う。下の Not yet specified の 2 件は、このマップに残したままである。

チケットは [`tickets/`](./tickets/) 配下の 1 ファイル 1 件。ファイル名の先頭が id。

## tracker のルール

- 作業を始めるとき（**claim**）は `assignee:` 行を追加する。
- 着手できないチケット（**blocking**）には、`blocked-by` 行に先行チケットが書かれている。先行チケットが全て `closed` になるまで claim しないこと。
- **frontier** とは着手可能なチケットのこと。「`status: open` かつ `blocked-by` の全てが closed かつ未 claim」のものを指す。
  - 探し方: `bash docs/wayfinder/frontier.sh` を実行する。各チケットを `FRONTIER` / `blocked` / `claimed` に分類して出す。
- 作業完了時は次を行う。
  1. チケット末尾に `## Resolution` 節を足す。
  2. `status` を `closed` にする。
  3. このマップの Decisions so far に 1 行足す。
- **claim する前に、受信チェックを行う。** 全チケットの「他チケットへの申し送り」表を検索する。検索コマンドは `grep -rn "](\./<このチケットのファイル名>)" tickets/*.md`。自分宛の行があれば、前提として取り込む。取り込んだ内容は要約で終わらせず、自分の Resolution に反映する。送り元チケット名を書く必要は無い。
- **申し送り先が既に closed なら、そのチケットには送らない。** 送り元自身の Resolution に内容を書き切る。宛先チケットの規範文書（命名規則表やスキーマなど）に欠けがあり、直接補う必要があるときは、宛先チケットを一時的に reopen する。追記したら再度 closed に戻す。追記するときは `## Resolution` の末尾に `### Addendum` 節を足す。いつ、どのチケットの作業中に見つかった欠けかを書く。

## Destination

目標は次の 3 つである。

- [`docs/spec/sql-generation.md`](../spec/sql-generation.md) の確定
- [`docs/test-plan/test-cases.md`](../test-plan/test-cases.md) の Golden cases 全行に、期待 SQL を入れること
- `docs/guide/` の新設。セグメントを書く人向け（[T24](./tickets/T24-authoring-guide.md)）と semantic model を書く人向け（[T25](./tickets/T25-modeling-guide.md)）の 2 本

必要な範囲で `segment-spec.md` / `semantic-model.md` / `CONTEXT.md` も改修する。

## Notes

- ドメイン: CDP の Authoring サブドメイン。セマンティックレイヤーからのセグメント抽出 SQL 生成。 [`CONTEXT.md`](../../CONTEXT.md) を参照。
- 迷ったら `grilling` と `domain-modeling` を必ず呼ぶ。
- **ADR は作らない。**
- 用語が固まったら `CONTEXT.md` に追記する。`CONTEXT.md` は用語集のみで、仕様は書かない。
- 仕様は **`docs/spec/` ** へ書く。
- 版は `0.0.1` で固定。
- 実装コード（Python / sqlglot のコンパイラ）はスコープに含まない。

## Decisions so far

- [C1 生成 SQL 規則の規範レベルを決める](./tickets/C1-normative-level.md)
  - SQL テキストの**正規形まで**を規範として固定する。
  - 対象は 3 層構造・サブセグメントのテンプレート・識別子命名・`op` から SQL への対応表。
  - 実装の仕様は「正規形を出すこと」。
- [C2 集約サブセグメントの正規形と 0 行キーの既定値規則を決める](./tickets/C2-aggregate-normal-form.md)
  - 正規形は**常に population `LEFT JOIN` 事前集約**。
  - `COALESCE` は `default_value` の**宣言駆動**で付与する。
  - 未宣言の場合は NULL のまま比較し、0 行キーは unknown として除外する。
- [R1 到達列の参照構文の先行事例を調べる](./tickets/R1-prior-art-reached-field-syntax.md)
  - Ossie に述語からの到達列参照は**存在しない**（filter / segment の概念自体が無い）。
  - ただし式言語は識別子を `dataset.field` の 2 部に限るため、2 部ドット記法を選べば同形と言える。
  - 記法には平坦 2 部参照（Looker）と経路明示 path（Cube / Malloy / MetricFlow）の 2 系統がある。
  - 曖昧性解決は「事前固定」か「検証時エラー」が主流で、黙って最短経路を選ぶのは Cube だけ。
  - **追加の指定なしに 1:N 到達を許す製品は無い**。現行の pickset 構造は先行事例に支持される。
- [R2 時点解決（as-of / SCD）の宣言方法の先行事例を調べる](./tickets/R2-prior-art-as-of.md)
  - `on` に非等値を書く方式が主流（Looker / Cube / Malloy と同型）。
  - 時点を問い側から取れるのは MetricFlow の `validity_params` 型だけ。
  - pickset は「時点の選択は関係の宣言が固定する」側を選んだことになる。
  - **重複期間を検知する先行事例は 1 つも無く、静的検査は原理的に不可能**。
  - 正規形に `ASOF JOIN` は採れない。BigQuery / PostgreSQL / Trino に無く、不等号を 1 本しか受けず、範囲条件とは意味が変わり、tie が非決定的になる。
- [R3 sqlglot による正規化と golden 比較の実際を調べる](./tickets/R3-sqlglot-normalization.md)
  - sqlglot 30.18.0 で検証した。
  - golden 比較には `parse_one` → `qualify(quote_identifiers=False)` → `.sql(pretty=True, normalize_functions="upper")` の文字列一致を推奨する（冪等）。
  - `optimizer.simplify` は使えない。`a OR TRUE` のときに `WHERE` 節をまるごと削除してしまう。
  - 正規化 dialect が golden の見た目を決める。物理名が大文字なので `snowflake` だと semantic model と揃う。
  - 断片は `into=exp.Condition` でパースできるが、真偽値もサブクエリも検査しない。

- [T1 到達グラフと JOIN 導出規則を決める](./tickets/T1-reachability-graph.md)
  - **1:N 到達を許す。ただし `JOIN` ではなく `EXISTS` の相関サブクエリで描く。**
  - 経路の形は `(1:N を 0 回以上) → (N:1 を 0 回以上)`。一度一側へ辿ったら、多側へは辿れない。
  - `EXISTS` の境界は「到達先だけを参照する最大の部分木」。置く前に述語木を NNF に正規化する。
  - 一側へのホップは `LEFT JOIN`。起点は集約対象と population の両方。
  - **`relationships[]` に `cardinality` を必須で足す**（`many_to_one` / `one_to_many` / `one_to_one`）。`from` が多側という規約はどこにも書かれておらず、順序では 1:1 と N:N を表せない。
  - 時点解決は `on` をそのまま AND で並べる。`VALID_TO` の NULL はツール側で扱わない。
  - 経路は自動導出。一意性は既存の不変条件（population への経路が 1 本）が保証する。検査に昇格させる。

- [T2 述語から到達列を参照する構文を決める](./tickets/T2-reached-field-syntax.md)
  - **記法は 2 部ドット `<データセット id>.<field 名>`**（R1 の案 1）。3 部以上は書けない。左側は `id` であり `name` ではない。
  - 修飾の省略は起点のデータセットの列に限る。起点は `attribute_subsegment` では `population`、`aggregate_subsegment` では `dataset`。
  - 右辺 `{kind: field}` でも到達を許す。多側への到達先も書ける。「値を取り出せない」制約はメトリック式だけにかかる。
  - **述語 1 個が名指しする 2 つのデータセットは、起点からの多側へのホップの並びが入れ子でなければならない。** 経路が分かれた先にある 2 つの多側への到達先は落とす。直積になるためである。
  - 集約サブセグメントの述語から population への一側への到達も許す。起点でも到達先でも規則を分けない。
  - **`via`（経路明示）は予約しない。** 複数経路のモデルは検査で落とし、是正はデータチームの責務とする。
  - `id` と field の `name` にドットを禁じる。参照トークンのドットは 0 個か 1 個に定まる。
  - 検査を 4 本足した（segment-spec 13 / 14、semantic-model 8 / 9）。N20〜N23 も足した。番号の再編は T5。

- [T3 多段キー解決の正規形を決める](./tickets/T3-multi-hop-key-resolution.md)
  - `GROUP BY` は最終ホップの to 側データセットの列に置く。population は内側で参照しない。
  - 中間ホップは **`LEFT JOIN`**（T1 決定6の演繹）。
  - 1 ホップと多段ホップは形を分けない。1 ホップは「中間ホップが 0 回」の特殊形。
  - 中間ホップの別名は本チケットでは決めない。T7 に申し送る。
  - `CONTEXT.md` の集約サブセグメントの記述を、多段ホップを許容する形に書き換えた。

- [T4 メトリック式の名前空間と JOIN 導出を決める](./tickets/T4-metric-namespace-and-join.md)
  - メトリック式の参照は `<データセット id>.<field 名>`。左側は `id`、右側は field の `name`（物理列名は露出させない）。
  - JOIN は `relationships` から自動導出。到達先データセット1つにつき1本、キー解決・属性到達・メトリック列供給の間で共有する。
  - `COUNT(*)` はデータセット参照を持たないため namespace 解決の対象外。
  - **メトリック式が参照できる経路は、一側へのホップ（N:1）だけの経路に限る**（T1決定7の検査への昇格）。多側へのホップを含む経路は semantic model の検査で落とす。重複期間起因のfan-outはT21の担当のまま。
  - `default_value` の型は `string` 固定をやめ、メトリックの `datatype` に従わせる。型互換の検査を新設。
  - 検査番号の割当はT5、SQL生成規則の文書化はT16に申し送り。

- [T5 到達に伴う検査の追加と番号体系を決める](./tickets/T5-validation-additions.md)
  - T1〜T4 の Resolution 本文の決定番号引用に誤りがあり、まず修正した。
  - 新設した検査（経路の一意性・到達不能、`cardinality` と `population_key` の整合）は semantic model 単体で見る。経路の形の存在は Stage 2。
  - `cardinality` が enum 3値であることは既存の検査（field/metricの`datatype`検査）を拡張するだけで足り、専用の検査は追加しない。
  - `segment-spec.md` / `semantic-model.md` の検査番号を全面的に振り直した。`test-cases.md` の N ケースも検査番号と 1:1 になるよう更新した。
  - [T23](./tickets/T23-add-cardinality.md) の「やること」も本チケットで完了させ、closed にした。
- [T23 semantic-model.md に cardinality を足す](./tickets/T23-add-cardinality.md)
  - [T5](./tickets/T5-validation-additions.md) が本チケットの文書改修を代わりに行い、closed にした。
- [T6 正規形の dialect を決める](./tickets/T6-dialect.md)
  - **0.0.1 の正規形は ANSI（sqlglot の中立 dialect `''`）で書く。** 実在する投入先 warehouse が未定であり、ANSI・DuckDB・Snowflake は今回必要な構文で実質差が無いため。
  - `segment-spec.md` の既存の記法は書き換え不要。
  - sqlglot に `"ansi"` という名前の dialect は無い。実装では `dialect=""` を使う。
  - 複数 dialect 対応の設計は [T26 複数 dialect 対応の設計方針を決める](./tickets/T26-multi-dialect-strategy.md) に切り出した。

- [T7 識別子の命名規則を決める](./tickets/T7-identifier-naming.md)
  - **全ての識別子を、ノードの内容から決定的に導く（Merkle 方式）。連番は使わない。**
  - 事前集約サブクエリ `a_<hash8>`、サブセグメントの CTE `s_<attr|agg>_<hash8>`、集合式の内部ノード `n_<演算子>_<hash8>`、寄せたキーの列 `"key_<物理列名>_<hash6>"`、メトリックの列 `"<集約関数>_<物理列名>_<hash6>"`、population は `p` 固定。
  - 到達で JOIN したテーブル（中間ホップ含む）は `<物理テーブル名>_<hash8>`。ハッシュは連鎖方式（前のホップの別名＋`on`条件＋到達先の物理テーブル名）。自己参照の階層でも別名が必ず分かれる。
  - 識別子は常に二重引用符で引用する。ハッシュ衝突ガードは作らない。
  - **Addendum（T8 作業時に追記）**: `aggregate_subsegment` の起点テーブルの別名（`<サブセグメントの CTE 名>_main`）を命名規則表に追加した。
- [T8 述語エスケープハッチの名前解決を決める](./tickets/T8-escape-hatch-predicate.md)
  - **列参照は物理名の直書きではなく `{{ field }}` / `{{ id.field }}` タグで書く。** Hightouch の Traits を参考にした。
  - タグの中身だけを semantic model で検査する（既存検査 4/6/8/9/14 を再利用、新規番号なし）。地の文の直書きは想定外で、実行時エラーに委ねる。
  - `aggregate_subsegment` の起点テーブルの別名は `<サブセグメントの CTE 名>_main`。T7 の連鎖ハッシュの種として使う。
  - 複数タグが複数データセットを名指ししたときは、T2 決定4の入れ子判定をデータセット数に関わらず一般化して適用する。
  - 式の挿入は sqlglot の AST 合成（`exp.and_` 等）で行い、括弧管理は sqlglot に委ねる。

- [T9 Having エスケープハッチの評価位置を決める](./tickets/T9-escape-hatch-having.md)
  - **`having: {kind: sql}` は事前集約サブクエリの内側で式全体を真偽値の1列として `SELECT` し、外側 `WHERE` で判定する。** `default_value` 未宣言時は「内側の HAVING に置く」場合と結果が同じになる。
  - **`default_value`（boolean）を追加し、`kind: metric` と対称にした。** 式の意味は検査せず、式全体を1つの値として外側から `COALESCE` する。
  - Having のタグは起点の列（`{{ field }}`）に限る。到達列（`{{ id.field }}`）は `where` の責務として having では禁止。
  - 真偽値の列の別名は `flag_<hash6>`。T7 の命名規則表に無かった列種別を補った。

- [T10 集合式の描画と CTE 化方針を決める](./tickets/T10-set-expression-rendering.md)
  - **内部ノード（`intersect`/`union`/`except`）は項数によらず常に CTE 化する。1 つの YAML 集合式ノードが常に 1 つの CTE になる。** 演算子が異なるノードが混在しても、それぞれ独立した CTE になるため、優先順位の誤解釈は構造的に発生しない。
  - 内部ノード CTE のハッシュ入力は「演算子＋子の CTE 名を書かれた順のまま連結」。可換な演算子でも正規化（ソート等）はしない。
  - 各 `SELECT` 側に防御的な `DISTINCT` は付けない。非 `ALL` の集合演算子がオペランド内部の重複も含めて除去することを DuckDB で実測して確認した。
  - population は直書きのまま（`WITH population AS (...)` による抽象化はしない）。SCD 管理は Analytics サブドメインの話で 0.0.1 の対象外。
  - T11 の `DISTINCT` 対応・T14 の最適化範囲・T19 の期待 SQL（G8〜G11）に申し送り。

- [T11 属性サブセグメントの正規形を決める](./tickets/T11-attribute-subsegment-normal-form.md)
  - population 起点の一側への到達（`LEFT JOIN`）は、辿られたスコープの外側 `FROM` にそのまま置く。多側への到達は常に独立した `EXISTS` になる。起点が population でも規則は変わらない。
  - **`DISTINCT` は付けない。宣言違反として放置する。** 一側への到達の `on` が結合相手を1行に定めない場合（有効期間が重複したSCDなど）、`population_key` の一意性が崩れうる。`DISTINCT` を後から足す方が、後から外すより挙動を壊さないという非対称性を理由に、まず「付けない」を採った。
  - T21 の前提（属性到達は壊れない／重複期間の検知に先行事例が無い）の見直しを T21 に申し送った。Hightouch が2026年6月、schema 設定時のcardinality不一致検知機能を追加している。

- [T12 op から SQL への対応表と 3VL の扱いを決める](./tickets/T12-op-mapping-and-3vl.md)
  - **`not()` で包まれた原子は常に `NOT (...)` で汎用ラップする。** `op` 自体は反転させない（T1 決定の延長）。opごとのイディオム化（`IS NOT NULL` 等）は対応表を複雑にするため採らない。
  - `ne` は `<>` で描画する（sqlglot の中立 dialect が `!=` を `<>` に正規化する挙動と揃える）。
  - **`in` / `not_in` の value リストに NULL を許さない。** Values Schema の scalar 値域に NULL が無いことを利用する。検査18を新設した。「X または未設定」は `or([in, is_null])` で書く。
  - 直接宣言された `not_in` は `NOT x IN (list)` と描画する。sqlglot に `NOT IN` 専用ノードが無く、`x NOT IN (list)` という語順は作れないため。
  - `is_empty` は `x = ''`、NULL は含まない。`is_not_empty` は `x <> ''`。
  - String の順序比較（`lt`/`lte`/`gt`/`gte`）に `COLLATE` は付けない。DB の既定に委ねる。
  - `like`/`ilike` にワイルドカードエスケープは提供しない。`ilike` は書き換えずに `ILIKE` のまま描画する（T6 の判断を踏襲。複数 dialect 対応は T26）。
  - `Opaque` 型の値は他の型と同じ規則（YAML 上の value 自身の型）で描画する。
  - `and`/`or`/`not` の括弧は意味的に必要な最小限にする（sqlglot の生成器の既定挙動を正規形として採用）。
  - `relationships[].on` の `VALID_TO` の NULL 扱いは T1 で決着済みであり、再検討しなかった。

- [T13 時点式・絶対日付の描画と型整合を決める](./tickets/T13-temporal-rendering.md)
  - **時点式・絶対日付は型が食い違っても明示的な `CAST` を挿入せず、warehouse の暗黙変換に任せる。** `relative_date` の描画は `segment-spec.md` の既存3パターン（`CURRENT_DATE` / `± INTERVAL 'N' DAY`）をそのまま採用する。
  - `Date` 型 field と `offset≠0` の `relative_date` の型不一致（`DATE` vs `TIMESTAMP` 系）は、DuckDB・Snowflakeで実測した結果、暗黙変換と明示`CAST`のどちらでも判定結果が完全に一致するため、`CAST`を挿入しない。
  - **絶対日付は常に `CAST('<値>' AS DATE)` で描画する。** golden比較の正規化処理は`CAST`の有無を区別する。そのため形を1つに固定しないと、YAMLのdate型とISO 8601文字列が別々のSQL文字列になってしまう。
  - `unit` は `day` のみを前提にハードコードする。`DateTime`/`DateTimeTz`型fieldの境界0時挙動を確認するgolden case（G21〜G24）と軸Jを追加した。

- [T14 最適化の許容範囲を決める](./tickets/T14-optimization-scope.md)
  - **許容する最適化は2件。** `having` が「1件でも存在すれば真」の条件のとき集約サブセグメントを `EXISTS` 半結合に置換してよいこと、キー解決の一側への JOIN が外れたときの `GROUP BY` の `NULL` グループを除いてよいことの2件（正規形は固定、置換は実装の裁量）。
  - 他5候補は却下、または最適化ではなく正規形側の必須処理として扱う。判断は DuckDB・Snowflake での実測（`EXPLAIN`比較）に基づく。「同じ内容のサブセグメント・集合式ノードを1つのCTEに縮約する」処理は、[T7](./tickets/T7-identifier-naming.md) の内容決定的な命名の必然的な帰結として、T7 の正規形側にAddendumで移した。
  - `ASOF JOIN`・`EXCEPT`→`NOT EXISTS`書き換えは、効果や適用可能性がdialectに依存するため0.0.1では決められず、[T26](./tickets/T26-multi-dialect-strategy.md) に申し送った。

- [T15 golden 比較の手順を決める](./tickets/T15-golden-comparison.md)
  - **golden 比較は `qualify(dialect="", quote_identifiers=True)` による文字列一致とする。** `simplify` や AST 比較は採らない。正規化 dialect は T6 の正規形と同じ ANSI に揃える。
  - `AND` / `OR` 項の順序は YAML の宣言順のまま描画する（T10 の原則の適用）。T16 に申し送った。
  - 期待 SQL は表セルではなく `docs/test-plan/golden/G*.sql` に置く。
  - sqlglot のバージョン固定は実装ファイルを作らず、`test-cases.md` への注記に留める。`work/.venv` で既に 30.18.0 → 30.19.0 の版ズレを確認した。
  - 実装が無い状態の検算は、sqlglot パース・DuckDB `EXPLAIN`・実データでの実行結果確認の3段階を全 Golden case に必須とする。実行環境は DuckDB のみ（`docs/test-plan/fixtures/`）。
- [T21 重複期間の fan-out の扱いを決める](./tickets/T21-overlapping-validity-fanout.md)
  - **既定は「検知しない」。** 先行事例（MetricFlow / Malloy / Looker / Cube / `ASOF JOIN`）に検知する例は無く、静的検査はデータ依存のため原理的に不可能。
  - 重複期間の影響は3場面に整理される。属性到達のうち、多側への到達（`EXISTS`）は壊れない。属性到達のうち、一側への到達（`LEFT JOIN`）は `population_key` が重複する（T11の指摘）。集約サブセグメント内の一側への JOIN（キー解決・メトリック式の列供給、どちらも同じ壊れ方）はメトリックが二重計上される。
  - T1の前提「属性到達では結果が壊れない」を、多側への到達に限る形へ修正した。

- [T26 複数 dialect 対応の設計方針を決める](./tickets/T26-multi-dialect-strategy.md)
  - **将来複数 dialect に対応するとき、宣言の粒度をファイル単位にする。** 0.0.1 ではこの方針に沿った拡張ポイント（`dialect` フィールドの位置）だけを spec に予約し、対応表の2次元化・ノード単位の override 構文は採らない。
  - `segment-spec.md` / `semantic-model.md` のトップレベルに `dialect` フィールドを追加した。値は未定（実在する投入先 warehouse が未定なため）。
  - `op × dialect` 対応表は1列のまま。dialect 依存の論点（`INTERVAL`・`INTERSECT`・`ILIKE`・識別子・`NOT IN`・`EXCEPT`/`MINUS`・`FILTER`・`ASOF JOIN`）を注記として残す方針を T16 に申し送った。
  - golden file の dialect 分割（`expected.<dialect>.sql` 想定）を `sql-generation.md` に1行残す方針を T16 に申し送った。
  - エスケープハッチ・`fields[].expression` の dialect 移行時の書き直し手順を、T24・T25 のガイドに明記する方針にした。
  - T12・T14 からの申し送り（`ilike` 書き換え・`not_in` 語順・`EXCEPT`→`NOT EXISTS`・`ASOF JOIN`）は、対象 dialect が決まるまで持ち越す。

- [T16 sql-generation.md を執筆する](./tickets/T16-write-sql-generation.md)
  - **`docs/spec/sql-generation.md` を全12節で執筆し、未執筆スタブを解消した。** タイトルは範囲の広さに合わせて「SQL生成の正規形」に変更した。
  - 仕様書はDiátaxisのReferenceに徹する方針にした。決定の背景・理由・決定チケット番号・用語集への論拠引用・前提の保証強度は書かず、確定した仕様だけを断定的に書く。
  - 執筆中に `segment-spec.md` のComplete Exampleの反映漏れ（`relationships` の `cardinality` 欠落、`rental_count` の `default_value` 欠落）を見つけて修正した。後者は未修正だと2つ目のサブセグメントが構造的に空集合になる不具合だった。

- [T17 テスト用 semantic model を改訂する](./tickets/T17-revise-test-model.md)
  - **単一モデル方針を維持し、5データセットを追加した**（`fact_rental_lines`, `dim_titles`, `dim_titles_history`, `fact_rental_line_events`, `fact_payments`）。
  - 既存の`TITLE`は`fact_rental_progress`に残し、Golden case G12を変更しない。多段キー解決の経路は`fact_rental_lines → fact_rental_progress → dim_members`。
  - `rental_count`に`default_value: 0`を追加した（C2の帰結）。
  - `id`と`name`の分離は`fact_payments`（`id: fact_payments`, `name: 決済`）に適用した。技術的識別子と業務側の呼び名の分離であり、同一物理テーブルの複数宣言（別の話）とは無関係。

- [T18 観点軸とGolden/Negativeケースを追加する](./tickets/T18-add-axes-and-cases.md)
  - T17に穴（`dim_members`から一側へ辿った先が無い）を見つけ、`dim_prefecture`をAddendumで追加した。
  - 軸「到達の段数」と「経路の形」は2本のまま分けることに決め、T22に書き戻した。
  - 軸K（到達の段数）・L（時点解決）・M（到達列の参照位置）を追加し、軸Hの説明文を確定済みのC2の規則に書き直した。
  - Goldenケースを9行（G25〜G33）、新規メトリック3本（`rental_line_count`, `rental_line_price_total`, `payment_count`）を追加した。N24〜N26の概要を本モデルの実データセット名で具体化した。

- [T22 経路の形5パターンをテストケースに追加する](./tickets/T22-path-shape-cases.md)
  - T17にもう1つ穴（`fact_rental_progress`の子で`dim_members`を経由しない兄弟が無い）を見つけ、`fact_rental_shipments`をAddendumで追加した。
  - 軸N（経路の形、`(N:1)*`等の4値）を追加した。新規メトリックは不要（T18が追加したものを再利用）。
  - Goldenケースを3行（G34〜G36、パターン1〜3）追加した。既存N15をパターン4の具体例に書き換え、パターン5用にN33を新規追加した。
  - 期待SQLはT19に送った。「5. 空けたままにするセル」に2行追加した。

- [T19 Golden cases全行に期待SQLを入れる](./tickets/T19-fill-expected-sql.md)
  - Golden case 36行（実ファイル37件）全てに完全な入力YAML（`golden/*.yaml`）と期待SQL（`golden/*.sql`）を入れた。識別子ハッシュは使い捨てスクリプトで計算した。
  - `sql-generation.md`の識別子節にハッシュ入力の正規化を2件（`key_`/メトリック列）追記した。`a_`/`s_`のハッシュ入力は規範化できず、欠けとして残る。
  - T17にもう1つ穴（G18が存在しないfieldを参照）を見つけて修正した。DuckDB 1.5.5を導入し、37件全てが構文・名前解決エラーなく実行できることを確認した。

- [T24 セグメントを書く人向けの利用ガイドを執筆する](./tickets/T24-authoring-guide.md)
  - **`docs/guide/authoring.md` を新設した。** 起点の選び方は「`dataset` には `having` で使うメトリックの `dataset` を書く」と言い換えた。
  - ガイドの YAML 19 個を compile し、生成 SQL を DuckDB で実行した。T1 決定 7 のエスケープハッチの例は `{{ }}` タグの形に直した。
  - T2 決定 5 の「同じ集合を返す」は、`having` が 0 行キーを通すと成り立たないことを DuckDB で確かめた。`segment-spec.md` は直していない。
  - 検査 10 がメトリックの `dataset` の一致を見ていることは、実装にだけあり仕様に無い。
  - tutorial 版 `docs/guide/authoring-tutorial.md` も書いた。

- [T25 semantic model を書く人向けのモデリング指針を決めて執筆する](./tickets/T25-modeling-guide.md)
  - **`docs/guide/modeling.md`（how-to）と `docs/guide/modeling-tutorial.md`（tutorial）を新設した。** T24 と同じ通販モデルを使い、4 本を相互にリンクした。
  - **population に列を寄せるかはガイドで決めない。** 組織ごとに決めることとし、列の種類 5 つについて寄せる前と後の YAML を並べ、判断の材料を示した。指針は推奨として書く。
  - 寄せた列と元の関係を両方宣言しても、検査 8 には当たらない。
  - チケットに無かった項目として、検査 9、メトリックの `dataset` が起点を決めること、`default_value` が無いと 0 件の会員を選べないこと、を足した。

## Not yet specified

- 生成 SQL の可読性を規範に含めるかどうか。`pretty` 出力とコメント注入が対象になる。golden 比較の方法が決まってから判断する。
- `a_<hash8>`（事前集約サブクエリ）・`s_<attr|agg>_<hash8>`（サブセグメントのCTE）のハッシュ入力の正規化。T19がgolden fileを作るために独自に定義したが、`sql-generation.md`には規範化していない。実装時にgolden fileとbyte一致させるには、この正規化を実装が採用する必要がある。

## Out of scope

- [`output-contract.md`](../spec/output-contract.md) の執筆。出力列の最終形・`delivery_key` への対応付け・一意性の保証・プレビューの `LIMIT` はそちらの責務。`sql-generation.md` は「`population_key` の値の重複なし集合を返す `SELECT` まで」。
- population 自身の SCD 管理。Analytics サブドメインの「配信当時の母集団」を as-of で解決する話である。ただし、正規形で population を 1 つの関係として抽象化しておけば将来の差し替え点が 1 箇所に閉じる。この配慮を入れるかどうかは [T10 集合式の描画と CTE 化方針を決める](./tickets/T10-set-expression-rendering.md) で判断する。
- コンパイラの実装。
- 複数 dialect 対応（`test-cases.md` の「空けたままにするセル」に既に記載済み）。
- フロー型オーサリング。
- 重複期間の実行時診断（`relationships[].on` が結合相手を1行に定めているかをデータに対して確認する機能）。静的検査は原理的に不可能（データに依存する）。将来、宣言時にデータをスキャンして `cardinality` 宣言との不整合を検知する機能を追加する余地は残す（Hightouch の schema 設定時 cardinality 不一致検知が先行事例）。
