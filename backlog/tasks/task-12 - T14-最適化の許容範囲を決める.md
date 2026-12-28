---
id: TASK-12
title: T14 最適化の許容範囲を決める
status: Done
assignee:
  - '@t.kodama@datumstudio.jp'
created_date: '2026-12-26T18:16:18Z'
updated_date: '2026-12-26T18:42:28Z'
field_updated_at:
  labels: '2026-12-26T18:38:54.832Z'
  content: '2026-12-26T18:42:05.274Z'
  assignee: '2026-12-26T18:42:28.875Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies:
  - TASK-8
references:
  - 仕様書
decisions:
  - decision-83
  - decision-84
  - decision-85
ordinal: 12000
workflow_history:
  - at: '2026-12-26T18:16:18Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

正規形と集合として等価な書き換えを、どこまで許すかを決める。正規形そのものは C1 生成 SQL 規則の規範レベルを決める（TASK-1） で固定すると決まっている。

候補:

- サブセグメントが 1 つだけのとき、CTE を作らず最終 `SELECT` に直接書く
- 同じ `dataset` と同じ `where` を持つサブセグメント群を、1 つの CTE に縮約する
- `population EXCEPT サブセグメント` を `NOT EXISTS` に書き換える
- 到達 JOIN の共通部分を別の CTE に切り出す
- `default_value` が未宣言のとき、population への `LEFT JOIN` を省いて `GROUP BY` / `HAVING` の形にする。0 行キーはどの op でも落ちるため、集合として等価になる
- `ASOF JOIN` が使える dialect では、SCD の期間結合を `ASOF JOIN` に置き換える（R2 時点解決（as-of / SCD）の宣言方法の先行事例を調べる（TASK-4） が「正規形にはしないが最適化として将来検討しうる」と位置づけた）

決めること:

- 上記の書き換えを許すか、許さないか
- 許す場合、期待 SQL をどちらの形で固定するか。正規形だけを固定して最適化は実装の裁量とするか、最適化後の形も期待 SQL に含めるか

---
元ファイル: `docs/wayfinder/tickets/T14-optimization-scope.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 単一サブセグメントのインライン化、同一サブセグメントの縮約、EXCEPTの書き換え、到達JOINの切り出し、GROUP BY / HAVING 化、ASOF JOIN を許すかを決める
- [x] #2 許す場合に期待SQLを正規形と最適化後のどちらで固定するかを決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

許可する最適化は2件である。

- 「1件でもあれば真」の having を持つ集約サブセグメントを EXISTS にする。
- キー解決で生じる NULL グループを除く。期待SQLは除かない形で固定する。
- CTEのインライン化と GROUP BY / HAVING 化は却下した。実行計画が変わらないためである。
- NOT EXISTS 化は効果がエンジン依存のため却下した。JOINの切り出しは実装コストが高く、効果の裏付けがない。
- ASOF JOIN は保留し、T26で再検討する。
- 同じ内容のCTEを1つにする処理は、最適化ではなくT7の正規形に含める。

### Resolution

**許容する最適化は 1 件だけ（下記候補7）。他は却下、または最適化ではなく正規形側の必須処理として扱う。**

判断の軸は「効果があるかどうか」に絞った。DuckDB 1.4.1 と Snowflake（サンドボックス環境、バージョン 10.34.101）で `EXPLAIN` を実測し、書き換え後の物理プランが元の正規形と実際に変わるかを確かめた。テーブル定義・実測クエリは本チケットの grilling セッションのログに残る。

#### 決定1: 候補ごとの判断

| 候補 | 内容 | 決定 | 根拠 |
| --- | --- | --- | --- |
| 1 | サブセグメントが 1 つだけのとき、CTE を作らず最終 `SELECT` に直接書く | **却下** | 実測（DuckDB・Snowflake）で、CTE 版とインライン版の物理プランが完全に同一。単一参照の非再帰 CTE は両エンジンが自動でインライン化する。書き換える効果が無い |
| 2 | 同じ `dataset` と同じ `where` を持つサブセグメント群を、1 つの CTE に縮約する | **最適化ではない。決定2で正規形側（T7）に移す** | 実測で、別名の2つのCTE（本文完全一致）は独立に2回スキャンされ、1つのCTEを2回参照する場合は1回のスキャンで済む（Snowflakeで827,392 byte対413,696 byte、ちょうど2倍を確認）。効果はあるが、T7-identifier-naming.md（TASK-62） の内容決定的な命名により、同一内容のサブセグメントは同一の CTE 名を持つ。別々に書けば同名 CTE が1つの `WITH` 節に重複し、不正な SQL になる。「選べる最適化」ではなく、正しい SQL を出すために避けられない処理である |
| 3 | `population EXCEPT サブセグメント` を `NOT EXISTS` に書き換える | **却下** | 対象を「`except` の一般形（他方の CTE に対する半結合）」と広く解釈した上で実測。DuckDB では `EXCEPT` が直接 `ANTI` 結合1本にコンパイルされ最も単純、`NOT EXISTS` は脱相関処理（`DELIM_JOIN`）を経由してプランが複雑化する。Snowflake では逆に、`EXCEPT` の方が両側と最終結果に重複排除の `Aggregate` が余分に乗り、`NOT EXISTS` の方が単純になる。**効果の有無自体がエンジンに依存する。** 単一 dialect（ANSI 中立、実 warehouse 未定、T6-dialect.md（TASK-61））を前提にする0.0.1では、どちらが有利かを決める材料が無い |
| 4 | 到達 JOIN の共通部分を別の CTE に切り出す | **却下** | 複数のサブセグメントに跨る部分的な JOIN 断片を検出・切り出す実装コストが、候補1・2より一段高い。効果の裏付け（実際にどれだけ重複 JOIN が起きるか）も無い |
| 5 | `default_value` が未宣言のとき、population への `LEFT JOIN` を省いて `GROUP BY` / `HAVING` の形にする | **却下** | 実測（DuckDB・Snowflake）で、正規形（`LEFT JOIN` + `WHERE`、`COALESCE` なし）は、SQL 文に `LEFT JOIN` と書いても、両エンジンの最適化器が NULL を弾く `WHERE` を検知して自動的に `INNER JOIN` 相当に変換済みだった。手動で書き換えた形との差は結合方式のラベルのみで、集約・スキャンの回数は変わらない。書き換える効果が無い |
| 6 | `ASOF JOIN` が使える dialect では、SCD の期間結合を `ASOF JOIN` に置き換える | **対象外（保留）** | R2-prior-art-as-of.md（TASK-4） の指摘どおり、集合として厳密には同値ではない（有効期間に穴があるデータで結果が変わる）。加えて 0.0.1 の正規形は ANSI 中立で実 warehouse 未定のため、`ASOF JOIN` の適用先自体が存在しない。T26-multi-dialect-strategy.md（TASK-25） で対象 dialect が決まった時点で再検討する |
| 7 | （T1・T2 からの申し送りを受けて追加）`having` が「1件でも存在すれば真」の条件（`count` 系メトリックに `op: gte, value: 1` など）のとき、集約サブセグメントを `EXISTS` の半結合に置換する | **許可** | 実測（DuckDB・Snowflake）で、正規形は対象データセット全体を `COUNT` で事前集約してから絞り込むのに対し、`EXISTS` 半結合はその集約自体が不要になる（Snowflakeでも `COUNT(RENTAL_ID)` という集約式が、グルーピングキーだけの軽い `Aggregate` に替わる）。両エンジンともこの変換を自動では行わない。書き換える効果がある |
| 8 | （本チケットの grilling 中に発見）集合式ノードの子に構文的に完全一致する重複があるとき、集合の等式（`X∩X=X` 等）で畳む | **最適化ではない。候補2と同じ理由で正規形側（T7）に移す** | 内部ノード CTE 名 `n_<演算子>_<hash8>` も内容決定的なため、候補2と同じ理屈が成り立つ |

候補6は他候補と性質が違うため、`sql-generation.md` の許容範囲の表には並べない。正規形にしない理由を1行残すだけにする。

#### 決定2: 候補2・8は T7 の正規形の欠けとして扱う

T7-identifier-naming.md（TASK-62） は「全ての識別子をノードの内容から決定的に導く」と決めたが、同一の `WITH` 節の中で、異なる箇所に現れる2つのノードが同じ内容から同じ名前を得た場合にどうするかを明示していなかった。この欠けを、T7 に Addendum を足して補う（本チケットで実施）。候補2・8は、この Addendum が定める正規形の一部となり、T14 の「最適化として許すか」という枠からは外れる。

#### 決定3: 他チケットからの申し送り3件

チケット本文には無いが、`grep -rn "T14-optimization-scope" tickets/*.md` で見つかった申し送りへの回答。

| 項目 | 内容 | 決定 | 根拠 |
| --- | --- | --- | --- |
| T1-reachability-graph.md（TASK-7） 決定2 / T2-reached-field-syntax.md（TASK-18） 決定5 | 同じ集合を返す2通りの入力 YAML（例: 属性サブセグメントの多側への到達 vs 集約サブセグメント、一側への到達を集約述語に含める vs `intersect` で分ける）を、どちらかに正規化するか | **T14 の範疇外** | この2通りは、それぞれ既に自分自身の正規形へ独立にコンパイルされる（属性サブセグメントは `EXISTS`、集約サブセグメントは `LEFT JOIN` 事前集約。T11・C2 で確定済み）。同じ入力に対する出力 SQL の書き換えは発生しない。これは「入力の書き方を1つに制限するか」という segment-spec の受理範囲の話であり、「1つの入力に対する SQL 書き換えをどこまで許すか」という本チケットの問いとは別の論点である。T1・T2 の「規則を分けないほうが仕様が短い」という判断のまま、両方の入力を許容し、正規化（どちらかを禁止する）は行わない |
| T1-reachability-graph.md（TASK-7） 決定6 | キー解決の一側へのホップが外れたとき（`LEFT JOIN` 不一致）、`GROUP BY` に生じる `NULL` グループを消すか | **許可** | この `NULL` グループは populationと結合しないため最終結果に影響しない、無駄な計算である。事前集約サブクエリに `WHERE <キー> IS NOT NULL` を足しても集合として同値。期待 SQL は正規形（`NULL` グループを含む形）のみ固定し、除去は実装の裁量とする |
| T11-attribute-subsegment-normal-form.md（TASK-9） 決定4 | `DISTINCT` を付けない（B）から付ける（A）への切替を、最適化候補として扱ってよいか | **却下** | `population_key` の値の集合としては常に同値だが、T11 決定4が「付けない」を選んだ理由は「一側への到達の `on` が結合相手を1行に定めない場合の宣言違反を、後から検知しやすくするため」である。これを「最適化」として許容範囲に含めると、T11 が意図的に避けた「宣言違反を黙って隠す」変更を、最適化の名の下に許すことになり、T11 の決定根拠と矛盾する。明示的に却下する |

キー解決の一側へのホップの `NULL` グループ除去（決定6前段）と、population から多側へ辿る到達と `COUNT(*) >= 1` の正規化（決定6後段）は、当初1行の申し送りにまとまっていたが、性質が異なるため分けて判断した。後段は候補7（許可）として扱った。

#### 文書の改修

| 文書 | 改修内容 | 担当 |
| --- | --- | --- |
| `sql-generation.md` 節11「最適化の許容範囲」 | 許可する2件（候補7・決定3のNULLグループ除去）と、却下する4件（候補1・3・4・5）の却下理由（実測結果を含む）を反映する。候補6は「0.0.1では対象外、T26で再検討」の1行のみ残す | T16（TASK-14） |
| `T7-identifier-naming.md` | 候補2・8を正規形の一部として Addendum に反映（本チケットで実施済み） | 本チケットで実施済み |

#### 他チケットへの申し送り

| チケット | 送る内容 |
| --- | --- |
| T16（TASK-14） | 決定1〜3をそのまま `sql-generation.md` 節11に反映する。却下理由に使った実測結果（DuckDB・Snowflakeの`EXPLAIN`比較）は前提表を参照 |
| T26（TASK-25） | 候補3（`EXCEPT`→`NOT EXISTS`）と候補6（`ASOF JOIN`）は、対象 dialect が決まった時点で実測に基づき再検討する候補として申し送る。両候補とも「効果や適用可能性が dialect に依存する」ことが今回の実測で分かっている |

#### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| DuckDB 1.4.1 で、単一参照の非再帰CTEはインライン化され、`LEFT JOIN`+NULLを弾く`WHERE`は`INNER JOIN`に変換され、`EXCEPT`は`ANTI`結合1本にコンパイルされ、`count>=1`は自動では半結合に変換されない | 本チケットの grilling セッションで実測（`EXPLAIN`） | 検査で保証される（DuckDB 1.4.1のみ。他バージョン・他エンジンは別途確認が要る） |
| Snowflake（サンドボックス環境、バージョン 10.34.101）で、単一参照CTEのインライン化と`LEFT JOIN`→`INNER JOIN`変換はDuckDBと同じ結論だが、`EXCEPT`と`NOT EXISTS`の有利不利はDuckDBと逆になる | 本チケットの grilling セッションで実測（`EXPLAIN USING TEXT`、`T_KODAMA_DB.PUBLIC` に作成した一時テーブル） | 検査で保証される（このSnowflakeアカウント・バージョンのみ。テスト用の一時テーブルは検証後に `DROP` 済み） |
| 別名の2つのCTE（本文完全一致）は独立に2回スキャンされ、1つのCTEを2回参照する場合は1回のスキャンで済む | 本チケットの grilling セッションで実測（DuckDB・Snowflake両方） | 検査で保証される |
| サブセグメントのCTE名・集合式内部ノードのCTE名は、ノードの内容から決定的に導かれる（連番を使わない） | T7-identifier-naming.md（TASK-62） Resolution | 検査で保証される（T7自身が3プロセス間のバイト一致を実測済みと記述） |
| 1つの `WITH` 節に同名のCTEを2つ定義できない | SQL標準・DuckDB/Snowflakeの一般的な仕様 | 未検査。本セッションでは実行して確認していないが、広く知られたSQLの制約 |

#### Addendum（新map「処理パイプラインのイベントモデルと集約の区切りを決める」のP1作業中に発見、2026-09-26追記）

Resolution冒頭の「**許容する最適化は 1 件だけ（下記候補7）。**」は不正確。決定3の後段（キー解決の一側へのホップが外れたときの`NULL`グループ除去）も許可としたため、正しくは**2件**（候補7・決定3後段）である。`sql-generation.md`「11. 最適化の許容範囲」の許可表と、`map-sql-generation.md`のDecisions so farのT14要約も、同じ理由で「1件」のままになっていたため、あわせて修正した。

#### Addendum（T29 「同じ集合を返す」に条件を足す（TASK-28） の作業中に発見、2026-11-14 追記）

決定 3 の表の T1 決定 2 / T2 決定 5 の行は、2 通りの入力を「同じ集合を返す」としている。T2 決定 5 の組（集約の `where` から population へ一側に辿る形と、`intersect` で分ける形）は、`having` が 0 行キーで真にならないときだけ同じ集合を返す。条件の全文は T2（TASK-18） の Addendum と `segment-spec.md` の Reachable Fields の Important Notes にある。

正規化しないという判断は変わらない。`having` が `eq 0` のように 0 行キーを通すとき、2 通りの入力は別の集合を返すので、どちらかに書き換えると結果が変わる。
<!-- SECTION:FINAL_SUMMARY:END -->
