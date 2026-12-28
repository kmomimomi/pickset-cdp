---
id: TASK-10
title: T12 op から SQL への対応表と 3VL の扱いを決める
status: Done
assignee:
  - '@t.kodama@datumstudio.jp'
created_date: '2026-12-26T18:16:16Z'
updated_date: '2026-12-26T18:42:28Z'
field_updated_at:
  labels: '2026-12-26T18:38:54.051Z'
  content: '2026-12-26T18:42:04.504Z'
  assignee: '2026-12-26T18:42:28.071Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies:
  - TASK-61
references:
  - 仕様書
  - sql-builder
decisions:
  - decision-67
  - decision-68
  - decision-69
  - decision-70
  - decision-71
  - decision-72
  - decision-73
  - decision-74
  - decision-75
  - decision-76
ordinal: 10000
workflow_history:
  - at: '2026-12-26T18:16:17Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`segment-spec.md` の Predicate operators と Having operators の全 op について、生成 SQL を 1 対 1 で決める対応表を作る。

決めること:

- 等値 `eq` / `ne`。`ne` を `<>` と `!=` のどちらで描画するか。あわせて `NOT (x = v)` と `x <> v` の差をどう扱うか（3VL では `WHERE` 句の結果集合として等価になる）
- 集合 `in` / `not_in`。リストに NULL が混ざったときどうするか。`NOT IN` は右辺に NULL があると全体が unknown になり、結果として全行が落ちる。コンパイラが NULL を除去するか、そのまま描画するかを決める
- NULL `is_null` / `is_not_null`
- 空文字 `is_empty` / `is_not_empty`。`= ''` と `LENGTH(x) = 0` のどちらにするか。あわせて `is_empty` が NULL を含むかどうかを決める
- 順序 `lt` / `lte` / `gt` / `gte`。`String` に適用したときの照合順序（`test-cases.md` の G20）
- 部分一致 `like` / `ilike`。dialect に `ILIKE` が無い場合の描画と、ワイルドカードのエスケープ
- 述語式 `and` / `or` / `not` の描画と括弧。`not` を `NOT (...)` にするか、ド・モルガンの法則で展開するか
- `Opaque` 型に許される op（等値と集合のみ）の描画
- `relationships[].on` の非等値条件で `VALID_TO` が NULL のときどうするか

`VALID_TO` の NULL は R2 時点解決（as-of / SCD）の宣言方法の先行事例を調べる（TASK-4） で浮上した論点である。先行事例は 2 通りに分かれる。

| 先行事例 | 扱い |
| --- | --- |
| MetricFlow | `(... < valid_to OR valid_to IS NULL)` を生成する |
| dbt snapshot | 番兵値（`9999-12-31`）を選べる |

pickset の `on` は列対列の比較しか書けない。そのため、engine が `OR IS NULL` に展開するか、番兵値を宣言者に要求するかの二択になる。後者は `semantic-model.md` の既存の逃がし先（複合キーはサロゲートキー、計算列は view）と一貫する。

### 前提

- `segment-spec.md` は `between` を持たない。`and([gte, lte])` で書く。
- `population_key` は「不透明である。等値比較と `in` 以外の演算を受けない」（`semantic-model.md`）。

### T1（TASK-7） からの申し送り

- **NNF 後に原子へ付いた `NOT` の描画を決める。** `NOT (a = b)` と書くか `a <> b` と畳むか。`op` を反転させる案は採れない。`op` の一覧に `not_like` が無いためである。
- **`VALID_TO` が NULL のときの扱いは決着した。** ツール側では何もしない。`OR IS NULL` を engine が足すことはしない。`on` のどれが SCD の上限条件かを engine が判別できないためである。データモデル側の設計の問題として扱う。この項目をこのチケットで再検討する必要はない。

---
元ファイル: `docs/wayfinder/tickets/T12-op-mapping-and-3vl.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 eq / ne の描画と、NOT (x = v) と x <> v の扱いを決める
- [x] #2 in / not_in の描画と、リストに NULL が混ざる場合の扱いを決める
- [x] #3 is_null / is_not_null の描画を決める
- [x] #4 is_empty / is_not_empty の描画と、is_empty が NULL を含むかを決める
- [x] #5 lt / lte / gt / gte を String に使うときの照合順序を決める
- [x] #6 like / ilike の描画とワイルドカードのエスケープを決める
- [x] #7 and / or / not の描画と括弧を決める
- [x] #8 Opaque 型の値の描画を決める
- [x] #9 relationships[].on の非等値条件で VALID_TO が NULL のときの扱いを決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

全 op の対応表を確定した。

- not() で包まれた原子は NOT (...) で描く。op は反転しない。
- ne は <> にする。in / not_in のリストに NULL は入れられない（検査18を追加）。
- is_empty は x = '' で、NULL を含まない。LENGTH(x) = 0 は採らない。
- COLLATE、LIKE のエスケープ、ILIKE の書き換えは行わない。
- 括弧は意味上必要な最小限にする。
- VALID_TO の NULL はT1で決着済みで、engine は OR IS NULL を足さない。

### Resolution

対応表を先に示す。決定の理由は表の後に続く。

#### 対応表

| カテゴリ | op | 正の宣言時の描画 | `not()` で包まれたときの描画 |
| --- | --- | --- | --- |
| 等値 | `eq` | `x = v` | `NOT (x = v)` |
| 等値 | `ne` | `x <> v` | `NOT (x <> v)` |
| 集合 | `in` | `x IN (list)` | `NOT (x IN (list))` |
| 集合 | `not_in` | `NOT x IN (list)` | `NOT (NOT x IN (list))`※ |
| NULL | `is_null` | `x IS NULL` | `NOT (x IS NULL)` |
| NULL | `is_not_null` | `x IS NOT NULL` | `NOT (x IS NOT NULL)` |
| 空文字 | `is_empty` | `x = ''` | `NOT (x = '')` |
| 空文字 | `is_not_empty` | `x <> ''` | `NOT (x <> '')` |
| 順序 | `lt` / `lte` / `gt` / `gte` | `x < v` 等（`COLLATE` は付けない） | `NOT (x < v)` 等 |
| 部分一致 | `like` | `x LIKE p`（ワイルドカードのエスケープは提供しない） | `NOT (x LIKE p)` |
| 部分一致 | `ilike` | `x ILIKE p`（dialect による書き換えはしない） | `NOT (x ILIKE p)` |

※ `not(predicate(op: not_in))` は二重否定に見えるが、NNF の二重否定除去（`not(not(P))` → `P`）は `not` ノードが2つ連続するときにしか働かない。`not_in` はそれ自体が1つの正の atom であり、これを `not()` で包んでも `not` ノードは1つしか無いため、二重否定除去の対象にならない。ほとんど使われない想定だが、機械的な適用として排除しない。

`having` の `op`（`eq` / `ne` / `lt` / `lte` / `gt` / `gte`）は、この表の該当行をそのまま再利用する。`having` に `not` は無いため（`segment-spec.md` の Having Schema に `not` の記載が無い）、「包まれたとき」の列は使わない。

`Opaque` 型を含め、値の描画は field の宣言型ではなく、YAML 上の value 自身の型（`str` / `int` / `float` / `bool` / `date` / `datetime`）に従う。特別な `CAST` は付けない（決定9）。

#### 決定1: `not()` で包まれた原子は常に `NOT (...)` で統一する

`op` 自体は反転させない。T1（TASK-7） の既存決定「De Morgan で `not` を原子の位置まで押し下げる。`op` は反転させない。`op` の一覧に `not_like` が無いためである」を、SQL 生成の層でも一貫させた。

具体例（`test-cases.md` の G12）。

```yaml
kind: and
nodes:
  - {kind: predicate, field: RETURN_DATE, op: gt, value: {kind: field, name: DUE_DATE}}
  - {kind: not, node: {kind: predicate, field: TITLE, op: ilike, value: "%DVD%"}}
```

```sql
RETURN_DATE > DUE_DATE AND NOT (TITLE ILIKE '%DVD%')
```

代替案として、sqlglot がネイティブに否定形を持つ op（`is_null` → `IS NOT NULL`、`like` / `ilike` → `NOT LIKE` / `NOT ILIKE`）だけイディオム化し、残りは汎用ラップのままにする案も検討したが、採らなかった。op ごとに描画規則が分岐し、対応表が複雑になるためである。

#### 決定2: `ne` は `<>` で描画する

`!=` は採らない。sqlglot の中立 dialect（`dialect=""`）は `!=` を入力しても `<>` に正規化して出力することを実測した（実測コード、sqlglot 30.19.0）。golden 比較のパイプライン（`parse_one` → `qualify` → `.sql(pretty=True)` による正規化。出典: `R3-sqlglot-normalization.md`）と揃えるほうが摩擦がない。

#### 決定3: `in` / `not_in` の value リストに NULL を含めない

`segment-spec.md` の Values Schema は scalar の値域を `str` / `int` / `float` / `bool` / `date` / `datetime` に限っており、NULL を含まない。「リストに NULL が混ざったときどうするか」という問題は、スキーマの制約によって最初から起こらないようにする。

「値が X、または未設定」を表したい場合は `or([predicate(op: in, ...), predicate(op: is_null, ...)])` と書く。

検査を1つ追加する。**Stage 1 検査18として、`in` / `not_in` の value リストの要素が scalar の値域外（NULL を含む）でないことを検出する。** 既存の検査12（`value` のスカラー型が field の `datatype` と互換である）は、リストの要素ひとつひとつまで見るかが明記されていないため、これとは別に置く。`segment-spec.md` に反映した。

#### 決定4: 直接宣言された `not_in` は `NOT x IN (list)` と描画する

sqlglot に `NOT IN` 専用の AST ノードは無い。`Not(In(...))` を組んでも、`x NOT IN (list)` ではなく `NOT x IN (list)` という語順でしか出力できないことを実測した。`x NOT IN (list)` という語順で SQL をパースしても同じ AST（`Not(In(...))`）に丸められ、語順の情報は保持されない（実測コード）。

`x NOT IN (list)` という語順を正規形にする案もあったが、採らなかった。golden 比較は sqlglot で正規化してから文字列一致を取るため（出典: `R3-sqlglot-normalization.md`）、どちらの語順で実装しても比較時には同じ形に揃う。専用の文字列テンプレートを別途実装するコストに見合わない。

#### 決定5: `is_empty` は `x = ''`、NULL は含まない

`LENGTH(x) = 0` は採らない。`x = ''` と外延が一致する上、より直接的である。`LENGTH(NULL)` 自体が NULL になるため、`LENGTH(x) = 0` にしても NULL 行を誤って含めることはない。

`is_empty` に NULL を含めない。含めると `is_not_empty` の描画が `x <> '' AND x IS NOT NULL` という複合式になり、単一の比較式では済まなくなる。「未設定」も含めたい場合は呼び出し側が `or([is_empty, is_null])` と書く。

`test-cases.md` の G4「会員ティア未設定」は `is_empty` で表現されているが、これはテスト計画上の例であり、空文字と NULL を区別しないという意味論を規定するものではない。

#### 決定6: String の順序比較に `COLLATE` は付けない

`lt` / `lte` / `gt` / `gte` を `String` に適用したときの照合順序は、対象列の DB 上の既定に委ねる。実在する投入先 warehouse が未定であるため（出典: `T6-dialect.md` Resolution）、狙う照合順序を今決め打ちできない。

`test-cases.md` の G20（`MEMBER_ID >= 'M0001000'`）は ASCII の英数字 ID のみを使っており、この観点では照合順序の違いは表面化しない。`sql-generation.md` には「非 ASCII 文字列の順序比較は DB の既定照合順序に依存する」という注記だけ残す。

#### 決定7: `like` / `ilike` のワイルドカードエスケープは提供しない

`value` は LIKE パターンそのものとして直接書く。`segment-spec.md` の Examples（`value: "%DVD%"`）は、ワイルドカードを含めて利用者が書く前提になっている。リテラルな `%` や `_` を扱いたい場合は Escape Hatches（`{kind: sql}`）を使う。

#### 決定8: `ilike` は書き換えずに `ILIKE` のまま描画する

T6（TASK-61） の判断根拠に「ANSI・DuckDB・Snowflake は今回必要な構文（`INTERVAL`、`INTERSECT`、`ILIKE`）で実質的な描画差が無い。差が出るのは BigQuery だけ」という記述がある（出典: `T6-dialect.md` Resolution。`R3-sqlglot-normalization.md` の実測に基づく記述）。これをそのまま踏襲する。

`dialect=""`（中立）で `ILIKE` を含む SQL をパース・再生成しても、書き換えられずそのまま出力されることを実測で確認した（実測コード）。複数 dialect 対応時に必要になりうる `LOWER(x) LIKE LOWER(y)` への書き換えは T26（TASK-25） の範囲とする。

#### 決定9: `Opaque` 型の値は他の型と同じ規則で描画する

field の宣言型に関わらず、YAML 上の value 自身の型に従って描画する。Opaque は「型が不明」という宣言であり、コンパイラ側にキャスト先の情報が無いため、これ以外の選択肢が無い。

#### 決定10: `and` / `or` / `not` の括弧は意味的に必要な最小限にする

可読性のための defensive な括弧は付けない。sqlglot の AST（`exp.And` / `exp.Or` / `exp.Not`）で組み立てれば、演算子優先順位に基づく必要最小限の括弧が生成器によって自動的に決まる。実測では `NOT (a = 1 AND b = 2)` は括弧が必要なので付き、`NOT x = 1` は不要なので付かない（実測コード）。

C1（TASK-1） が正規形の規範を「出力テキストまで」とし、実装方法（AST 合成か文字列結合か）を問わないと決めているため、sqlglot の生成器の既定挙動をそのまま正規形として採用する。

#### `VALID_TO` の NULL について

この論点は R2（TASK-4） から本チケットに申し送られていたが、T1（TASK-7） の申し送りで既に決着している。「ツール側では何もしない。`OR IS NULL` を engine が足すことはしない」。本チケットで再検討しない。

---

#### 文書の改修

| 文書 | 改修内容 | 担当 |
| --- | --- | --- |
| `docs/spec/segment-spec.md` | Validation Stage 1 に検査18を追加した | 本チケットで実施済み |
| `docs/spec/sql-generation.md` | 決定1〜10の対応表と理由を「述語と op の対応表」節に反映する | T16（TASK-14） |

`sql-generation.md` に渡す内容は、上記の「対応表」節と「`VALID_TO` の NULL について」節をそのまま使ってよい。

#### 他チケットへの申し送り

| チケット | 送る内容 |
| --- | --- |
| T16（TASK-14） | 決定1〜10と対応表をそのまま `sql-generation.md` に反映する |
| T26（TASK-25） | 決定8（`ilike` は書き換えない）と決定4（`not_in` は `NOT x IN (...)` の語順）は 0.0.1・単一 dialect 前提の決定である。複数 dialect 対応では、`ILIKE` 非対応 dialect への `LOWER(x) LIKE LOWER(y)` 書き換えや、`NOT IN` の語順の扱いが変わりうる |

#### 実測コード

前提の表が引く実測は、次のコードで再現できる。`sqlglot==30.19.0` で実行した。

```python
import sqlglot
from sqlglot import exp

def roundtrip(sql):
    return sqlglot.parse_one(sql, read="").sql(dialect="")

col = exp.column("x")
one = exp.Literal.number(1)
print(roundtrip("SELECT 1 FROM t WHERE x != 1"))
print(exp.Not(this=exp.In(this=col, expressions=[one])).sql(dialect=""))
print(repr(sqlglot.parse_one("x NOT IN (1)", into=exp.Condition, read="")))
print(roundtrip("SELECT 1 FROM t WHERE x ILIKE '%a%'"))
print(roundtrip("SELECT 1 FROM t WHERE NOT (a = 1 AND b = 2)"))
print(roundtrip("SELECT 1 FROM t WHERE NOT x = 1"))
for n in (exp.Is, exp.Like, exp.ILike, exp.Not, exp.In, exp.EQ, exp.LT):
    print(n.__name__, "negate" in n.arg_types)
```

出力は次のとおり。`repr` の出力は `Not(In(...))` の入れ子で、`NOT IN` 専用のノードが無いことを示す。

| 入力 | 出力 |
| --- | --- |
| `x != 1` | `x <> 1` |
| `Not(In(x, [1]))` を組み立てる | `NOT x IN (1)` |
| `x NOT IN (1)` をパースする | `Not(In(...))` |
| `x ILIKE '%a%'` | 変わらない |
| `NOT (a = 1 AND b = 2)` | 括弧が付く |
| `NOT x = 1` | 括弧は付かない |
| `negate` を持つノード | `Is`、`Like`、`ILike`。`Not`、`In`、`EQ`、`LT` は持たない |

#### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| `value` の scalar の値域に NULL が無い | `segment-spec.md` Values 章 Schema 節 | **未検査。** リスト要素ひとつひとつまで検査12が見るかは明記が無い。本チケットで検査18を新設した |
| sqlglot（30.19.0、中立 dialect）は `!=` を `<>` に正規化する | 下の実測コードを、本チケットで一度実行して観察した | **未検査。** リポジトリの検査には組み込まれていない。sqlglot のバージョンが変わった場合の再現も確認していない |
| sqlglot は `NOT IN` 専用の AST ノードを持たず、`Not(In(...))` は常に `NOT x IN (...)` の語順で出力する | 下の実測コードを、本チケットで一度実行して観察した | **未検査。** 同上 |
| `Is` / `Like` / `ILike` ノードは `negate` kwarg を持ち、`Not` / `In` / `EQ` / `LT` 等の比較ノードは持たない | 下の実測コードで sqlglot の `arg_types` を確認した | **未検査。** 同上 |
| ANSI・DuckDB・Snowflake は `ILIKE` の描画に実質差が無い | `T6-dialect.md` Resolution（`R3-sqlglot-normalization.md` の実測に基づく記述） | **未検査。** 本チケットでも中立 dialect での素通りを 下の実測コードで一度確認したのみで、リポジトリの検査には組み込まれていない |
| golden 比較は `parse_one` → `qualify` → `.sql(pretty=True)` の正規化後に文字列一致を取る | `R3-sqlglot-normalization.md` | **未検査。** 提案の段階であり、実装も検査も存在しない。採用するかどうかは T16 以降で確定する |
<!-- SECTION:FINAL_SUMMARY:END -->
