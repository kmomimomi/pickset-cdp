# R3 sqlglot による正規化と golden 比較の実際

- 対応チケット: [R3](../tickets/R3-sqlglot-normalization.md)
- 調査日: 2026-09-22

## 要約（3〜5 行）

- golden 比較には、次の手順による文字列一致を推奨する。`parse_one(read=D)` → `qualify(validate_qualify_columns=False)` → `.sql(dialect=D, pretty=True, comments=False, normalize_functions="upper")`。`qualify` だけで、識別子の大小・引用・`AS` 省略・`GROUP BY` 序数・`INTERVAL` の書き方の揺れが吸収される。この変換は冪等であり、2 回掛けても結果は変わらない。AST の `==` でも同じ判定になるが、文字列比較のほうが運用に向く。失敗時に `difflib.unified_diff` で読める差分を出せるためだ。
- `sqlglot.optimizer.simplify` は述語の左右入れ替え・`AND`/`OR` 項の順序・余分な括弧まで正規化する。ただし `a OR TRUE` の `WHERE` 節ごと削除や、`a OR FALSE` → `a AND TRUE` のような攻撃的な書き換えも行う。golden 比較の既定パイプラインには入れない。
- 正規形の dialect は、生成 SQL の描画そのものを変える。`INTERVAL` の表記は `INTERVAL '30' DAY`（duckdb / bigquery / trino / mysql）と `INTERVAL '30 DAY'`（postgres / snowflake / redshift）に分かれる。集合演算も `INTERSECT`（大半）と `INTERSECT DISTINCT`（bigquery）に分かれる。`ILIKE` は `LOWER(x) LIKE LOWER(y)` に展開される dialect（bigquery / trino / mysql / oracle）がある。識別子の正規化も dialect 次第で、lower（duckdb/postgres/trino）か UPPER（snowflake/oracle/exasol）になる。
- エスケープハッチの断片は `sqlglot.parse_one(expr, into=exp.Condition, read=D)` でパースできる（`sqlglot.condition()` も同一実装）。`SELECT 1` / `DROP TABLE t` / `AGE_GROUP = '40代'; DROP TABLE t` は `ParseError` で落ちる。一方、真偽値でない `AGE_GROUP` や `1`、サブクエリを含む `IN (SELECT ...)` は通る。「真偽値であること」「サブクエリ禁止」は、仕様側で別途 AST を歩いて検査する必要がある。
- DuckDB は検算に使える。`EXPLAIN <生成SQL>` で構文と名前解決を確認でき、`INTERVAL '30' DAY` と `INTERVAL '30 DAY'` の両方を受ける。ただし `write="tsql"` の出力のように、sqlglot が無警告で壊れた SQL を吐くケースがある（後述）。そのため DuckDB での通過は、「その dialect で妥当」の証明にはならない。

## 検証環境

| | バージョン |
|---|---|
| Python | 3.14.4 (Clang 17.0.0) |
| sqlglot | **30.18.0** |
| duckdb | 1.5.5 |

- venv: `<scratchpad>/venv`（`python3 -m venv` → `pip install sqlglot duckdb`）
- 検証スクリプト: `<scratchpad>/s1_dialects.py` 〜 `s16_qualify_opts.py`、題材 SQL は `<scratchpad>/target.py`
- `<scratchpad>` = `/private/tmp/claude-501/-Users-t-kodama-Documents-workspaces-pickset-cdp/f43c4a06-3ea5-44e5-9793-3a47febf0995/scratchpad`

## API の整理

### パースと生成

| 用途 | API |
|---|---|
| 1 文をパース | `sqlglot.parse_one(sql, read="duckdb")` → `exp.Expression` |
| 複数文をパース | `sqlglot.parse(sql, read=...)` → `list[Expression]` |
| 断片（真偽値式）をパース | `sqlglot.parse_one(s, into=exp.Condition, read=...)` / `sqlglot.condition(s, dialect=...)` |
| 生成 | `expression.sql(dialect="snowflake", ...)` |
| パース＋生成を一度に | `sqlglot.transpile(sql, read="duckdb", write="snowflake")` → `list[str]` |

`read` は入力を解釈する方言、`write`（`.sql(dialect=...)`）は出力を描画する方言である。`dialect=` を単独で渡すと、read と write の両方に効く。`read` と `write` は独立している。そのため `read="duckdb", write="snowflake"` のような非対称な組み合わせも正規の使い方となる。

### 対応 dialect（`sqlglot.dialects.dialect.Dialects`、33 個）

```
'' (デフォルト), athena, bigquery, clickhouse, databricks, dax, doris, dremio,
drill, druid, duckdb, dune, exasol, fabric, hive, materialize, mysql, oracle,
postgres, presto, prql, redshift, risingwave, snowflake, solr, spark, spark2,
sqlite, starrocks, tableau, teradata, trino, tsql
```

`""`（空文字）はどの実 DB でもない sqlglot の中立方言。題材 SQL では `write=""` と `write="duckdb"` の出力は一致した。

### 正規化に使える機能

| 機能 | 何を正規化するか | 何を正規化しないか |
|---|---|---|
| `.sql(pretty=True)` | 改行・インデント・キーワードの大文字化 | 識別子の大小、引用、構造 |
| `.sql(identify=True)` | 全識別子を引用符付きにする | **大小文字は変えない**（`Member_Id` はそのまま） |
| `.sql(normalize=True)` | 識別子を**常に小文字化**（dialect の strategy を無視する。生成器オプション） | 引用済み識別子は保つ |
| `.sql(normalize_functions="upper"/"lower")` | 関数名の大小（既定は `upper` 相当の挙動） | — |
| `.sql(comments=False)` | コメントを落とす | — |
| `optimizer.normalize_identifiers` | **dialect の strategy に従って**識別子を lower / UPPER 化（引用済みも case-insensitive dialect では対象） | 引用の有無、構造 |
| `optimizer.qualify` | 上記＋テーブル修飾・テーブルエイリアス補完・出力列エイリアス補完・`GROUP BY` 序数の展開・`SELECT *` の展開（schema 必須）・全識別子の引用 | 述語の左右、`AND` 項の順序、余分な括弧、コメント |
| `optimizer.normalize` | 真偽値式を CNF（`dnf=True` で DNF）へ | `NOT (a AND b)` は展開されない（`normalize` は de Morgan を掛けない）、項の順序 |
| `optimizer.canonicalize` | 型に基づく暗黙キャストの明示化（`d > '2024-01-01'` → `d > CAST('2024-01-01' AS DATE)`）。**`annotate_types` を先に掛けないと何もしない** | 型が分からない式 |
| `optimizer.simplify` | 定数畳み込み、`BETWEEN` の展開、余分な括弧の除去、比較の左右と `AND`/`OR` 項の順序 | — （下記の副作用に注意） |
| `optimizer.optimize` | 上記を全部＋述語のプッシュダウン、CTE のマージ／展開など**クエリ形状を変える最適化** | — |
| `sqlglot.diff` | — （比較用。`Insert` / `Remove` / `Move` / `Update` / `Keep` の編集列を返す） | — |

`qualify` の主要引数（既定値）: `validate_qualify_columns=True`、`quote_identifiers=True`、`identify=True`、`expand_stars=True`、`infer_schema=None`、`schema=None`。

### 例外の型

- すべて `sqlglot.errors.SqlglotError` を継承する。`ParseError`、`TokenError`、`UnsupportedError`、`OptimizeError`、`SchemaError`。
- `ParseError.errors` に `{description, line, col, start_context, highlight, end_context, into_expression}` の list が入る。
- `parse_one(..., error_level=...)`: `IMMEDIATE` / `RAISE`（既定）は例外、`WARN` / `IGNORE` は**壊れた式を黙って返す**（`AGE_GROUP =` が `AGE_GROUP =` としてパース成功扱いになる）。エスケープハッチの検証では既定の `RAISE` を使う。

## 実際に動かした結果

### 1. 題材 SQL の dialect 別描画

入力（`read="duckdb"`、`docs/wayfinder/research` の題材 SQL）:

```sql
WITH sub_1 AS (
  SELECT p.MEMBER_ID FROM warehouse.dim_members AS p WHERE p.AGE_GROUP = '40代'
), sub_2 AS (
  SELECT p.MEMBER_ID FROM warehouse.dim_members AS p
  LEFT JOIN (
    SELECT MEMBER_ID AS k0, COUNT(RENTAL_ID) AS m0
    FROM warehouse.fact_rental_progress
    WHERE RENTAL_DATE > CURRENT_DATE - INTERVAL '30' DAY
    GROUP BY MEMBER_ID
  ) AS a0 ON p.MEMBER_ID = a0.k0
  WHERE COALESCE(a0.m0, 0) = 0
)
SELECT MEMBER_ID FROM sub_1 INTERSECT SELECT MEMBER_ID FROM sub_2
```

dialect 間で**変わった箇所だけ**を抜き出す（`sqlglot.transpile(SQL, read="duckdb", write=D, pretty=True)`）:

| write | `INTERVAL` | 集合演算 | その他 |
|---|---|---|---|
| `""` / `duckdb` / `bigquery` / `trino` / `mysql` / `databricks` / `athena` | `INTERVAL '30' DAY` | `INTERSECT`（bigquery のみ `INTERSECT DISTINCT`） | — |
| `postgres` / `snowflake` / `redshift` | `INTERVAL '30 DAY'` | `INTERSECT` | — |
| `tsql` | `INTERVAL '30' DAY` | `INTERSECT` | `CURRENT_DATE` → `GETDATE()`、`COUNT` → `COUNT_BIG`、`SELECT p.MEMBER_ID` → `SELECT p.MEMBER_ID AS MEMBER_ID` |

**`'40代'` は全 dialect でそのまま `'40代'` として描画された。**日本語リテラルによる描画差は観測されなかった。

`write="tsql"` の出力は `GETDATE() - INTERVAL '30' DAY` という、T-SQL に存在しない構文になる。しかも `UnsupportedError` も出ない。sqlglot の transpile は「完全な変換」を保証しない。

### 2. 構文別の dialect 差（`read="duckdb"`）

```
### ILIKE      in: SELECT 1 FROM t WHERE TITLE ILIKE '%ghibli%'
    duckdb / postgres / snowflake / tsql / databricks / redshift
                 SELECT 1 FROM t WHERE TITLE ILIKE '%ghibli%'
    bigquery / trino / mysql / oracle
                 SELECT 1 FROM t WHERE LOWER(TITLE) LIKE LOWER('%ghibli%')
```

> `tsql` に `ILIKE` はないが無警告でそのまま出る。上表の tsql と同じ落とし穴。

```
### EXCEPT ALL   in: SELECT a FROM t EXCEPT ALL SELECT a FROM u
    duckdb / postgres / trino / mysql / databricks / oracle
                 SELECT a FROM t EXCEPT ALL SELECT a FROM u
    snowflake / bigquery / tsql / redshift
                 SELECT a FROM t EXCEPT ALL SELECT a FROM u
                 <<< UnsupportedError: EXCEPT ALL is not supported
```

> `unsupported_level=ErrorLevel.RAISE` を渡すと `UnsupportedError` が上がる（既定は `WARN` で stderr に出るだけ）。ただし例外が上がっても、出力文字列は壊れたままである。`transpile` の戻り値を採用するかどうかは、呼び出し側で判断する必要がある。

```
### FILTER     in: SELECT COUNT(x) FILTER (WHERE y > 0) FROM t
    duckdb ほか   SELECT COUNT(x) FILTER(WHERE y > 0) FROM t   # 括弧前の空白が落ちる
    snowflake    SELECT COUNT(IFF(y > 0, x, NULL)) FROM t      # 意味的に書き換えられる
    tsql         SELECT COUNT_BIG(x) FILTER(WHERE y > 0) FROM t  # 無警告で壊れる
```

```
### COALESCE / COUNT(DISTINCT x) / CURRENT_DATE
    COALESCE(m, 0)        全 dialect で同一
    COUNT(DISTINCT x)     tsql のみ COUNT_BIG(DISTINCT x)、他は同一
    CURRENT_DATE          tsql のみ GETDATE()、他は同一
```

`INTERVAL '90' DAY`（ISO 形）と `INTERVAL '90 DAY'`（postgres 形）は **duckdb でパースすると同じ AST になる**（どちらも `write="duckdb"` で `INTERVAL '90' DAY`、`write="postgres"` で `INTERVAL '90 DAY'`）。つまり書き方の揺れは正規化で吸収される。

### 3. 識別子の大小文字・引用

入力: `SELECT p.Member_Id AS "Out Col" FROM Warehouse.Dim_Members AS p WHERE p.age_group = '40代'`

```
dialect = duckdb   (CASE_INSENSITIVE)
  plain            : SELECT p.Member_Id AS "Out Col" FROM Warehouse.Dim_Members AS p WHERE p.age_group = '40代'
  identify=True    : SELECT "p"."Member_Id" AS "Out Col" FROM "Warehouse"."Dim_Members" AS "p" WHERE "p"."age_group" = '40代'
  normalize_ident  : SELECT p.member_id AS "out col" FROM warehouse.dim_members AS p WHERE p.age_group = '40代'
  norm + identify  : SELECT "p"."member_id" AS "out col" FROM "warehouse"."dim_members" AS "p" WHERE "p"."age_group" = '40代'
  .sql(normalize=True): SELECT p.member_id AS "Out Col" FROM warehouse.dim_members AS p WHERE p.age_group = '40代'

dialect = postgres (LOWERCASE)
  normalize_ident  : SELECT p.member_id AS "Out Col" FROM warehouse.dim_members AS p WHERE p.age_group = '40代'

dialect = snowflake (UPPERCASE)
  normalize_ident  : SELECT P.MEMBER_ID AS "Out Col" FROM WAREHOUSE.DIM_MEMBERS AS P WHERE P.AGE_GROUP = '40代'

dialect = bigquery (CASE_INSENSITIVE, ` 引用)
  normalize_ident  : SELECT p.member_id AS `out col` FROM Warehouse.Dim_Members AS p WHERE p.age_group = '40代'

dialect = mysql    (CASE_SENSITIVE)
  normalize_ident  : SELECT p.Member_Id AS `Out Col` FROM Warehouse.Dim_Members AS p WHERE p.age_group = '40代'   # 変化なし
```

読み取れること:

- `identify=True` は**引用だけ**を付ける。大小文字は変えない。golden 比較で大小の揺れを吸収したいなら `normalize_identifiers`（または `qualify`）が必須。
- `NORMALIZATION_STRATEGY` の分布: `LOWERCASE` = athena, dax, dremio, drill, druid, materialize, postgres, prql, risingwave, tableau, teradata ／ `UPPERCASE` = exasol, oracle, snowflake ／ `CASE_INSENSITIVE` = bigquery, databricks, duckdb, dune, hive, presto, redshift, solr, spark, spark2, sqlite, trino, tsql ／ `CASE_SENSITIVE` = clickhouse, doris, mysql, starrocks。
- **`CASE_INSENSITIVE` dialect では引用済み識別子も正規化される**（duckdb: `"Mixed_Case"` → `"mixed_case"`）。`LOWERCASE` / `UPPERCASE` dialect では引用済みは保たれる（postgres: `"Mixed_Case"` → `"Mixed_Case"`、`plain_col` → `"plain_col"`）。`CASE_SENSITIVE` dialect では何も起きない。
- `.sql(normalize=True)`（生成器オプション）と `normalize_identifiers`（optimizer）は**別物**。snowflake では前者が小文字化、後者が大文字化と逆方向に動く。混ぜないこと。
- 個別に正規化を免除したい識別子には `SELECT a /* sqlglot.meta case_sensitive */ FROM t` というマーカーコメントが使える。

### 4. optimizer の各関数

`qualify(parse_one(題材SQL, read="duckdb"), dialect="duckdb")`（schema なし・`validate_qualify_columns` 既定・schema あり、いずれも同じ出力）:

```sql
WITH "sub_1" AS (
  SELECT "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  WHERE "p"."age_group" = '40代'
), "sub_2" AS (
  SELECT "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT "fact_rental_progress"."member_id" AS "k0",
           COUNT("fact_rental_progress"."rental_id") AS "m0"
    FROM "warehouse"."fact_rental_progress" AS "fact_rental_progress"
    WHERE "fact_rental_progress"."rental_date" > CURRENT_DATE - INTERVAL '30' DAY
    GROUP BY "fact_rental_progress"."member_id"
  ) AS "a0" ON "p"."member_id" = "a0"."k0"
  WHERE COALESCE("a0"."m0", 0) = 0
)
SELECT "sub_1"."member_id" AS "member_id" FROM "sub_1" AS "sub_1"
INTERSECT
SELECT "sub_2"."member_id" AS "member_id" FROM "sub_2" AS "sub_2"
```

`qualify` がしたことは次の 4 点である。

- 識別子の小文字化と引用
- 無名テーブルへのエイリアス補完（`fact_rental_progress`、`sub_1`、`sub_2`）
- 全列へのテーブル修飾
- 出力列への `AS` 補完

クエリの形（CTE の構成、JOIN、INTERSECT）は変えない。

`qualify` の失敗モード:

```
SELECT * (schema なし)  validate=True  OK   SELECT * FROM "warehouse"."dim_members" AS "dim_members"   # 展開されない
未知の列                 validate=True  OK   SELECT "dim_members"."no_such" AS "no_such" FROM ...      # 落ちない
曖昧な列(JOIN)           validate=True  ERR  OptimizeError: Column 'member_id' could not be resolved. Line: 1, Col: 16
曖昧な列(JOIN)           validate=False OK   SELECT "member_id" AS "member_id" FROM ...
```

→ golden 比較では `validate_qualify_columns=False` を渡しておくのが安全（生成器が両側同じ SQL を出す限り、検証は生成器の役目で比較器の役目ではない）。

`optimize`（フル）は**クエリ形状を壊す**ので golden 比較には使えない。CTE `sub_1` / `sub_2` が消え、サブクエリ `a0` が CTE に昇格した:

```sql
WITH "a0" AS (SELECT ... FROM "warehouse"."fact_rental_progress" AS "fact_rental_progress" ... )
SELECT "p"."member_id" AS "member_id" FROM "warehouse"."dim_members" AS "p" WHERE "p"."age_group" = '40代'
INTERSECT
SELECT "p"."member_id" AS "member_id" FROM "warehouse"."dim_members" AS "p" LEFT JOIN "a0" AS "a0" ON "a0"."k0" = "p"."member_id" WHERE COALESCE("a0"."m0", 0) = 0
```

`normalize`（CNF / DNF）:

```
a AND (b OR c)        -> CNF: a AND (b OR c)          | DNF: (a AND b) OR (a AND c)
NOT (a AND b)         -> CNF: NOT (a AND b)           | DNF: NOT (a AND b)
b OR a                -> CNF: b OR a                  | DNF: b OR a
(a OR b) AND (c OR d) -> CNF: (a OR b) AND (c OR d)   | DNF: (a AND c) OR (b AND c) OR (a AND d) OR (b AND d)
```

→ `normalize` は**項の順序を変えない**し de Morgan も掛けない。「同じ意味の真偽値式を同じ形にする」用途には弱い。

`canonicalize`（`qualify` + `annotate_types` を先に掛けた上で、schema `{t: {d: DATE, s: TEXT, n: INT}}`）:

```
d > '2024-01-01'  ->  WHERE "t"."d" > CAST('2024-01-01' AS DATE)   # 暗黙キャストが明示化される
s = 1             ->  WHERE "t"."s" = 1                            # 変化なし
n = '5'           ->  WHERE "t"."n" = '5'                          # 変化なし
```

→ `annotate_types` なしだと**何もしない**（`d > '2024-01-01'` がそのまま）。

`simplify`:

```
'SELECT 1 FROM t WHERE a AND TRUE'    -> 'SELECT 1 FROM t WHERE a AND TRUE'   # 畳み込まれない
'SELECT 1 FROM t WHERE a OR FALSE'    -> 'SELECT 1 FROM t WHERE a AND TRUE'   # OR が AND に化ける
'SELECT 1 FROM t WHERE NOT NOT a'     -> 'SELECT 1 FROM t WHERE NOT NOT a'    # 畳み込まれない
'SELECT 1 FROM t WHERE a AND FALSE'   -> 'SELECT 1 FROM t WHERE FALSE'
'SELECT 1 FROM t WHERE a OR TRUE'     -> 'SELECT 1 FROM t'                    # WHERE 節が消える
x BETWEEN 1 AND 3                     -> x <= 3 AND x >= 1
b OR a                                -> a OR b                               # 項が並び替えられる
1 + 2 = x                             -> x = 3
```

意味は保たれるが、正規形としては素直ではない（`a OR FALSE` → `a AND TRUE`）。`WHERE` 節ごと消す書き換えも行う。生成器のバグを隠す方向に強すぎる。

### 5. 断片（真偽値式）のパース

`sqlglot.parse_one(s, into=exp.Condition, read="duckdb")`（`sqlglot.condition(s, dialect=...)` は完全に同じ結果）:

```
  OK   'CAST(RENTAL_AT AS DATE) >= CURRENT_DATE - 90'    -> GTE
  OK   'COUNT(DISTINCT TITLE_ID) >= 5'                   -> GTE
  OK   "AGE_GROUP ILIKE '%40%'"                          -> ILike
  OK   'a AND b OR c'                                    -> Or
  OK   'NOT EXISTS (SELECT 1 FROM t WHERE t.id = x.id)'  -> Not
  OK   'MEMBER_ID IN (SELECT MEMBER_ID FROM other)'      -> In
  OK   'COUNT(*) FILTER (WHERE x > 0) > 3'               -> GT
  OK   'AGE_GROUP'                                       -> Column     # 真偽値でないが通る
  OK   '1'                                               -> Literal    # 真偽値でないが通る
  ERR  'AGE_GROUP ='                                     -> ParseError
  ERR  '1 +'                                             -> ParseError
  ERR  'SELECT 1'                                        -> ParseError
  ERR  'DROP TABLE t'                                    -> ParseError
  ERR  "AGE_GROUP = '40代'; DROP TABLE t"                 -> ParseError
  ERR  'FROM t'                                          -> ParseError
  ERR  ')))'                                             -> ParseError
  ERR  ''                                                -> ParseError: No expression was parsed from ''
```

対して `into` を指定しない `parse_one(s)` は `SELECT 1` / `DROP TABLE t` / `FROM t` / `AGE_GROUP = '40代'; DROP TABLE t`（`Block` になる）を**全部通してしまう**。文字列連結で `SELECT 1 WHERE <断片>` を作る方法も `;` による複文を通す（`Block`）。**`into=exp.Condition` が唯一の安全な断片パース手段。**

`into` の他の選択肢:

```
into=exp.Where    'x > 0' -> ParseError、'WHERE x > 0' -> OK      # WHERE キーワードが必要
into=exp.Having   どれも ParseError                                # 実質使えない
into=exp.Predicate どれも TypeError                                # 抽象クラスで使えない
```

→ **`WHERE` 用も `HAVING` 用も `into=exp.Condition` を使う。** キーワード `WHERE` / `HAVING` は含めない。

エラーメッセージの出方（`into=` 指定時は `str(e)` が位置情報を落とすので `e.errors` を見る）:

```python
try:
    sqlglot.parse_one("AGE_GROUP =", into=exp.Condition, read="duckdb")
except sqlglot.errors.ParseError as e:
    str(e)     # "Failed to parse 'AGE_GROUP =' into <class '...Condition'>"   ← 位置情報なし
    e.errors   # [{'description': "Required keyword: 'expression' missing for <class '...EQ'>",
               #   'line': 1, 'col': 11, 'start_context': 'AGE_GROUP ',
               #   'highlight': '=', 'end_context': '',
               #   'into_expression': <class '...Condition'>}]
```

`ParseError` が通すが仕様上は弾きたいもの（**AST を歩いて別途検査する必要がある**）:

| 断片 | `into=Condition` | 仕様上の扱い（要決定） |
|---|---|---|
| `AGE_GROUP`、`1` | 通る（`Column` / `Literal`） | 真偽値でない。`exp.Condition` の中で `exp.Predicate` / `exp.Connector` / `exp.Not` 以外の根ノードを弾く検査が必要 |
| `MEMBER_ID IN (SELECT x FROM secret)` | 通る（内部に `Select` あり） | サブクエリ。`expr.find(exp.Select)` で検出できる |
| `EXISTS (SELECT 1 FROM t)` | 通る | 同上 |
| `(SELECT COUNT(*) FROM t) > 0` | 通る | 同上 |
| `x > 0 -- trailing` | 通る。`x > 0 /* trailing */` に**書き換えられる** | コメントは保持される。golden 比較では `comments=False` で落とす |
| `x > 0) UNION ALL SELECT * FROM secret --` | `ParseError` | 括弧の不整合で落ちる |
| `AGE_GROUP = '40代'; DROP TABLE t` | `ParseError` | 複文は弾かれる |

### 6. golden 比較の各方式の誤検知・見逃し

正規化関数を

```python
def canon(sql, dialect="duckdb"):
    e = sqlglot.parse_one(sql, read=dialect)
    e = qualify(e, dialect=dialect, validate_qualify_columns=False)
    return e.sql(dialect=dialect, pretty=True, comments=False, normalize_functions="upper")
```

として、題材 SQL の変種を比較した結果:

| 変種 | 意味 | `qualify` のみ | `qualify` + `simplify` |
|---|---|---|---|
| 改行/インデント/大小文字/引用の違いのみ | 同じ | 一致 | 一致 |
| `AS` 省略（`... AS p` → `... p`） | 同じ | 一致 | 一致 |
| `GROUP BY MEMBER_ID` → `GROUP BY 1` | 同じ | **一致（見逃し）** | 一致 |
| `INTERVAL '30' DAY` → `INTERVAL '30 DAY'` | 同じ | 一致 | 一致 |
| 先頭にコメント追加 | 同じ | 一致 | 一致 |
| 余分な括弧 `((COALESCE(a0.m0, 0)) = 0)` | 同じ | **不一致（誤検知）** | 一致 |
| `COALESCE(a0.m0, 0) = 0` → `0 = COALESCE(a0.m0, 0)` | 同じ | **不一致（誤検知）** | 一致 |
| `ON p.MEMBER_ID = a0.k0` → `ON a0.k0 = p.MEMBER_ID` | 同じ | **不一致（誤検知）** | 一致 |
| `WHERE x = 1 AND y = 2` → `WHERE y = 2 AND x = 1` | 同じ | **不一致（誤検知）** | 一致 |
| `INTERVAL '30'` → `'31'` | 違う | 不一致 | 不一致 |
| `LEFT JOIN` → `INNER JOIN` | 違う | 不一致 | 不一致 |
| `>` → `>=` | 違う | 不一致 | 不一致 |
| `INTERSECT` → `INTERSECT ALL` | 違う | 不一致 | 不一致 |
| `COUNT(x)` → `COUNT(DISTINCT x)` | 違う | 不一致 | 不一致 |
| 内部エイリアス `a0` → `agg0` | 実質同じ | 不一致（**これは検知したい**） | 不一致 |
| CTE 名 `sub_1` → `s1` | 実質同じ | 不一致（**これは検知したい**） | 不一致 |
| `sub_1 INTERSECT sub_2` → `sub_2 INTERSECT sub_1` | 同じ | 不一致（**これは検知したい**） | 不一致 |

`simplify` を足せば誤検知は全部消える。しかし代わりに `WHERE` 節を消したり、`OR` を `AND` に書き換えたりする（上記 4 節）。golden テストで検証したいのは「生成器が決めた形どおりに出ているか」であり、「意味が等しいか」ではない。述語の左右や項の順序が違えば、落ちてほしい。生成器がその形を決めているはずだからだ。よって既定は `qualify` のみとする。

AST 一致（`==`）と正規化後文字列一致は、上記の全ケースで**同じ判定**だった（`hash()` も一致）。

```
  A vs B(書式のみ)  : sql-equal=True   ast-equal=True
  A vs C(30→31)     : sql-equal=False  ast-equal=False
  A vs F(左右入替)   : sql-equal=False  ast-equal=False
  A vs E(JOIN 種別)  : sql-equal=False  ast-equal=False
```

`sqlglot.diff` は編集列を返す。差が小さければ読みやすいが、大きいと使いにくい:

```
A vs C ('30'->'31'):
    Remove | Remove(expression=Literal(this='30', is_string=True))
    Insert | Insert(expression=Literal(this='31', is_string=True))

A vs F (述語の左右入れ替え):
    Move   | Move(source=Coalesce(this=Column(...m0, table=a0), expressions=[Literal(...

A vs B (書式だけ違う。正規化せずに diff を取った場合):
    非 Keep の件数 = 20    ← 識別子の大小の違いが全部 Insert/Remove になる
```

→ `diff` を使うなら**正規化後の AST 同士**に掛ける。生の AST に掛けると書式差でノイズが出る。差分表示の目的なら `difflib.unified_diff` のほうが読みやすい:

```
--- golden
+++ generated
@@ -10,3 +10,3 @@
   FROM "WAREHOUSE"."DIM_MEMBERS" AS "P"
-  LEFT JOIN (
+  INNER JOIN (
     SELECT
@@ -16,3 +16,3 @@
     WHERE
-      "FACT_RENTAL_PROGRESS"."RENTAL_DATE" > CURRENT_DATE - INTERVAL '30 DAY'
+      "FACT_RENTAL_PROGRESS"."RENTAL_DATE" > CURRENT_DATE - INTERVAL '31 DAY'
     GROUP BY
```

### 7. 冪等性

```
c1 = canon(SQL); c2 = canon(c1); c3 = canon(c2)
  c1 == c2 : True   c2 == c3 : True
```

→ `qualify` ベースの正規化は冪等。**golden file には正規化済みの文字列をそのまま置ける**（テスト側が golden を再度正規化しても変わらない）。

### 8. 正規化 dialect の選択が golden file の見た目を決める

`canon(題材SQL, "snowflake")`:

```sql
WITH "SUB_1" AS (
  SELECT "P"."MEMBER_ID" AS "MEMBER_ID"
  FROM "WAREHOUSE"."DIM_MEMBERS" AS "P"
  WHERE "P"."AGE_GROUP" = '40代'
), ...
      "FACT_RENTAL_PROGRESS"."RENTAL_DATE" > CURRENT_DATE - INTERVAL '30 DAY'
```

`canon(題材SQL, "duckdb")`:

```sql
WITH "sub_1" AS (
  SELECT "p"."member_id" AS "member_id"
  FROM "warehouse"."dim_members" AS "p"
  ...
      "fact_rental_progress"."rental_date" > CURRENT_DATE - INTERVAL '30' DAY
```

pickset-cdp の物理名は `MEMBER_ID` / `AGE_GROUP` のように大文字なので、**snowflake（`UPPERCASE`）で正規化すると semantic model の記述と golden file の見た目が一致する。** duckdb / postgres / trino（`LOWERCASE` / `CASE_INSENSITIVE`）で正規化すると全部小文字になり、semantic model と突き合わせづらい。

`qualify` は既定で全識別子に引用符を付ける（`quote_identifiers=True`）。引用を外したいなら:

```python
qualify(e, dialect="snowflake", validate_qualify_columns=False, quote_identifiers=False)
# -> WITH SUB_1 AS (SELECT P.MEMBER_ID AS MEMBER_ID FROM WAREHOUSE.DIM_MEMBERS AS P WHERE P.AGE_GROUP = '40代'), ...
```

大小文字の正規化は `quote_identifiers=False` でも効く（`normalize_identifiers` が別段で走るため）。**golden file の可読性を取るなら `quote_identifiers=False` が良い。**

### 9. DuckDB による検算

```
### EXPLAIN による構文/名前解決チェック（実行せずに検算）
  OK  元の SQL (duckdb)
  OK  transpile write=duckdb   の出力を duckdb で EXPLAIN
  OK  transpile write=postgres の出力を duckdb で EXPLAIN     # INTERVAL '30 DAY' も受ける
  OK  transpile write=snowflake の出力を duckdb で EXPLAIN
  OK  transpile write=bigquery  の出力を duckdb で EXPLAIN     # INTERSECT DISTINCT も受ける
  OK  transpile write=trino     の出力を duckdb で EXPLAIN
  ERR transpile write=tsql      の出力: CatalogException: Scalar Function with name getdate does not exist!

### 実行結果（テストデータ: m1/40代/直近レンタルあり、m2/40代/レンタルなし、m3/30代）
  元 SQL     : ['m2']
  qualify 後 : ['m2']      ← 正規化が意味を保っていることの確認になる
  全部小文字化 : ['m2']      ← duckdb は識別子を case-insensitive に扱う
```

DuckDB でエスケープハッチ断片を検査した場合（`EXPLAIN SELECT 1 FROM <table> WHERE <断片>`）:

```
  OK  'CAST(RENTAL_DATE AS DATE) >= CURRENT_DATE - 90'
  ERR 'COUNT(DISTINCT TITLE) >= 5'   BinderException: WHERE clause cannot contain aggregates!
  ERR 'NO_SUCH_COL = 1'              BinderException: Referenced column "NO_SUCH_COL" not found in FROM clause!
  ERR 'AGE_GROUP ILIKE '%40%''       BinderException: Referenced column "AGE_GROUP" not found in FROM clause!
```

→ DuckDB は名前解決まで行う。そのため、テーブルを用意しないと断片の構文検査には使えない。一方で、「集約を `WHERE` に書いた」ような誤りも捕まえられる。仕様は「意味・型・名前解決は検査しない」としている（`segment-spec.md` の Escape Hatches）。したがって、コンパイル時の断片検査は sqlglot の `into=exp.Condition` に留め、DuckDB は golden case 全体のスモークテストに使うのが仕様と整合する。

### 10. 推奨手順のコードを実際に動かした結果

下の「golden 比較の推奨手順」に載せたコードをそのまま実行した（`<scratchpad>/s17_verify_doc.py`）。

`normalize_sql(題材SQL)`（`CANON_DIALECT = "snowflake"`、`quote_identifiers=False`）:

```sql
WITH SUB_1 AS (
  SELECT
    P.MEMBER_ID AS MEMBER_ID
  FROM WAREHOUSE.DIM_MEMBERS AS P
  WHERE
    P.AGE_GROUP = '40代'
), SUB_2 AS (
  SELECT
    P.MEMBER_ID AS MEMBER_ID
  FROM WAREHOUSE.DIM_MEMBERS AS P
  LEFT JOIN (
    SELECT
      FACT_RENTAL_PROGRESS.MEMBER_ID AS K0,
      COUNT(FACT_RENTAL_PROGRESS.RENTAL_ID) AS M0
    FROM WAREHOUSE.FACT_RENTAL_PROGRESS AS FACT_RENTAL_PROGRESS
    WHERE
      FACT_RENTAL_PROGRESS.RENTAL_DATE > CURRENT_DATE - INTERVAL '30 DAY'
    GROUP BY
      FACT_RENTAL_PROGRESS.MEMBER_ID
  ) AS A0
    ON P.MEMBER_ID = A0.K0
  WHERE
    COALESCE(A0.M0, 0) = 0
)
SELECT
  SUB_1.MEMBER_ID AS MEMBER_ID
FROM SUB_1 AS SUB_1
INTERSECT
SELECT
  SUB_2.MEMBER_ID AS MEMBER_ID
FROM SUB_2 AS SUB_2
```

冪等性: `normalize_sql(normalize_sql(SQL)) == normalize_sql(SQL)` → `True`。
この正規形（snowflake 描画）を `transpile(write="duckdb")` してから `EXPLAIN` に掛けると通る。

`assert_sql_equal(SQL.replace("'30'", "'31'"), SQL)` の失敗メッセージ:

```
生成 SQL が golden と一致しない（dialect=snowflake）
--- golden
+++ generated
@@ -15,5 +15,5 @@
     FROM WAREHOUSE.FACT_RENTAL_PROGRESS AS FACT_RENTAL_PROGRESS
     WHERE
-      FACT_RENTAL_PROGRESS.RENTAL_DATE > CURRENT_DATE - INTERVAL '30 DAY'
+      FACT_RENTAL_PROGRESS.RENTAL_DATE > CURRENT_DATE - INTERVAL '31 DAY'
     GROUP BY
       FACT_RENTAL_PROGRESS.MEMBER_ID
```

`parse_escape_hatch(..., "snowflake")` の判定:

```
  OK  'CAST(RENTAL_AT AS DATE) >= CURRENT_DATE - 90'   GTE
  OK  'COUNT(DISTINCT TITLE_ID) >= 5'                  GTE
  OK  "AGE_GROUP ILIKE '%40%'"                         ILike
  OK  'a AND b OR c'                                   Or
  OK  'NOT (a AND b)'                                  Not
  OK  "x > 0 AND y IN ('a','b')"                       And
  NG  'AGE_GROUP ='            構文エラー: Required keyword: 'expression' missing for ...EQ (line 1, col 11)
  NG  'SELECT 1'               構文エラー: Invalid expression / Unexpected token (line 1, col 6)
  NG  "AGE_GROUP = '40代'; DROP TABLE t"
                               構文エラー: Invalid expression / Unexpected token (line 1, col 23)
  NG  'AGE_GROUP'              真偽値式でなければならない
  NG  '1'                      真偽値式でなければならない
  NG  'MEMBER_ID IN (SELECT x FROM t)'   サブクエリは書けない
  NG  'CASE WHEN x > 0 THEN TRUE ELSE FALSE END'   真偽値式でなければならない  ← 過剰に弾いている
```

`e.errors[0]` を使えば `str(e)` では落ちる行・列が取れることが確認できた（`str(e)` は `into=` 指定時に
`Failed to parse '...' into <class '...Condition'>` だけになる）。
最後の `CASE WHEN ... END` は真偽値を返すが `exp.Case` なので根ノード型の近似検査では弾かれる。
仕様として許すなら `_BOOLEAN_ROOTS` に `exp.Case` を足すか、別の判定方法が必要（「分からなかったこと」参照）。

## golden 比較の推奨手順

### 正規化関数

```python
import sqlglot
from sqlglot import exp
from sqlglot.optimizer.qualify import qualify

# 正規形の dialect。T6 で決める。ここでは snowflake を仮置き
CANON_DIALECT = "snowflake"


def normalize_sql(sql: str, dialect: str = CANON_DIALECT) -> str:
    """golden 比較用の正規形へ落とす。冪等。"""
    e = sqlglot.parse_one(sql, read=dialect)
    e = qualify(
        e,
        dialect=dialect,
        validate_qualify_columns=False,  # 曖昧な列で OptimizeError にしない
        quote_identifiers=False,         # golden file の可読性を優先
    )
    return e.sql(
        dialect=dialect,
        pretty=True,
        comments=False,                  # 生成器が入れるコメントを無視
        normalize_functions="upper",
    )
```

`normalize_sql` がすること／しないこと:

- **する**: 識別子の大小統一（dialect の strategy に従う）、テーブル修飾と出力列エイリアスの補完、`GROUP BY` 序数の展開、`AS` の補完、`INTERVAL` 表記の統一、関数名の大文字化、コメント除去、インデント統一
- **しない**: 述語の左右入れ替え、`AND` / `OR` 項の並べ替え、余分な括弧の除去、CTE / エイリアス名の正規化、集合演算のオペランド順の正規化

### 比較アサーション

```python
import difflib
import pytest


def assert_sql_equal(generated: str, golden: str, dialect: str = CANON_DIALECT) -> None:
    got = normalize_sql(generated, dialect)
    want = normalize_sql(golden, dialect)
    if got != want:
        d = "\n".join(
            difflib.unified_diff(
                want.splitlines(), got.splitlines(), "golden", "generated", lineterm="", n=2
            )
        )
        pytest.fail(f"生成 SQL が golden と一致しない（dialect={dialect}）\n{d}")
```

`normalize_sql` は冪等なので、golden file には `normalize_sql` の出力をそのまま保存してよい（保存後に再度正規化しても変わらない）。

### 意味等価の補助アサーション（任意・別テスト）

「形は変わったが意味は同じ」の変更をレビューするときだけ使う。既定のアサーションには**入れない**。

```python
from sqlglot.optimizer.simplify import simplify


def sql_semantically_equal(a: str, b: str, dialect: str = CANON_DIALECT) -> bool:
    """述語の左右・AND/OR 項の順序・余分な括弧を無視して比較する。
    simplify は `a OR TRUE` で WHERE 節を落とすなど攻撃的なので既定では使わない。"""
    def f(sql):
        e = qualify(sqlglot.parse_one(sql, read=dialect), dialect=dialect,
                    validate_qualify_columns=False)
        return simplify(e)
    return f(a) == f(b)
```

### エスケープハッチ断片の検証（コンパイル時）

```python
import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

# 真偽値式の根として許すノード
_BOOLEAN_ROOTS = (exp.Predicate, exp.Connector, exp.Not, exp.Paren, exp.Boolean)


def parse_escape_hatch(expression: str, dialect: str) -> exp.Condition:
    """{kind: sql, expression: ...} の中身をパースして検証する。

    - 構文エラー -> ValueError（位置情報付き）
    - 複文 / DDL / SELECT 文 -> ParseError（into=exp.Condition が弾く）
    - 真偽値でない式 / サブクエリ -> 仕様側の追加検査で弾く
    """
    try:
        node = sqlglot.parse_one(expression, into=exp.Condition, read=dialect)
    except ParseError as e:
        err = e.errors[0] if e.errors else {}
        raise ValueError(
            f"エスケープハッチの構文エラー: {err.get('description', e)}"
            f" (line {err.get('line')}, col {err.get('col')}): {expression!r}"
        ) from e

    # sqlglot は `AGE_GROUP` や `1` のような非真偽値も Condition として通す
    if not isinstance(node, _BOOLEAN_ROOTS):
        raise ValueError(f"エスケープハッチは真偽値式でなければならない: {expression!r}")

    # sqlglot は `IN (SELECT ...)` / `EXISTS (...)` も通す。仕様として許すかは要決定
    if node.find(exp.Select):
        raise ValueError(f"エスケープハッチにサブクエリは書けない: {expression!r}")

    return node
```

`error_level` は既定（`RAISE`）のままにする。`WARN` / `IGNORE` は壊れた式を黙って返すので使わない。

### 生成 SQL のスモークテスト（DuckDB）

golden file の文字列一致とは別に、「生成 SQL が実際に構文として通るか」を DuckDB で確かめられる。

```python
import duckdb


def smoke_test_sql(sql: str, ddl: list[str]) -> None:
    """テスト用 semantic model 相当のテーブルを作り、EXPLAIN で構文＋名前解決を確認する。"""
    con = duckdb.connect()
    for stmt in ddl:
        con.execute(stmt)
    con.execute("EXPLAIN " + sqlglot.transpile(sql, read=CANON_DIALECT, write="duckdb")[0])
```

DuckDB は `INTERVAL '30' DAY` と `INTERVAL '30 DAY'` の両方、`INTERSECT DISTINCT` も受けるので、正規形の dialect を何にしても transpile 経由で検算できる。

## 分からなかったこと

- 正規形の dialect を何にすべきかは、T6 の決定事項である。この調査だけでは決まらない。pickset-cdp が実際に投げる先の warehouse（Snowflake か BigQuery か、複数か）が分からなかった。そのため上記コードでは、`CANON_DIALECT = "snowflake"` を仮置きしている。理由は「物理名が大文字なので見た目が揃う」ことのみである。複数 warehouse を対象にするなら、golden file を dialect ごとに持つことになる（例: `cases/<case>/expected.snowflake.sql`）。その本数が許容できるかは判断していない。
- `{kind: sql}` エスケープハッチにサブクエリを許すかを、仕様が明言していない。`segment-spec.md` は「サブセグメント全体・セグメント全体を生 SQL にする形は持たない」としか書いていない。そのため、述語の中のサブクエリ（`MEMBER_ID IN (SELECT ...)`）が意図的に許されているのか、単に書いていないだけなのかが読み取れなかった。上のサンプルコードでは、弾く側に倒してある。
- `into=exp.Condition` は「真偽値」を検査しない。そのため上のコードでは、根ノードの型（`exp.Predicate` / `exp.Connector` / `exp.Not` / `exp.Paren` / `exp.Boolean`）で近似している。これが仕様として十分かは検証していない。例えば `CASE WHEN ... THEN TRUE ELSE FALSE END` は、真偽値を返すが `Predicate` ではないため弾かれる。
- sqlglot のバージョン差の影響を確認していない。`simplify` の `a OR FALSE` → `a AND TRUE` のような挙動は、バージョン依存の可能性がある。`qualify` の出力形（`AS` 補完の有無など）も変わりうる。golden file を持つなら、テスト環境の sqlglot を pin する必要がある。どの粒度で pin するかは決めていない。
- `sqlglot.diff` のコストと安定性は計測していない。題材 SQL の規模では一瞬で終わった。しかし、大きなセグメント（サブセグメントが 10 個以上）での挙動は見ていない。上の推奨では `difflib` を使うため、実用上の問題にはならない。
- `write="tsql"` が無警告で壊れた SQL を吐く問題（`GETDATE() - INTERVAL '30' DAY`、`ILIKE` の素通し）が、他の dialect にも同種のものがあるかは網羅していない。`unsupported_level=ErrorLevel.RAISE` は、`EXCEPT ALL` のような明示登録されたケースしか捕まえない。
