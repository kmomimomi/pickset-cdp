---
id: TASK-63
title: T8 述語エスケープハッチの名前解決を決める
status: Done
assignee: []
created_date: '2026-12-26T18:16:53Z'
updated_date: '2026-12-26T18:42:02Z'
field_updated_at:
  labels: '2026-12-26T18:38:52.479Z'
  content: '2026-12-26T18:42:02.971Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies:
  - TASK-62
references:
  - 仕様書
  - tags
decisions:
  - decision-47
  - decision-48
  - decision-49
  - decision-50
  - decision-51
  - decision-52
ordinal: 63000
workflow_history:
  - at: '2026-12-26T18:16:53Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

述語エスケープハッチの中で、どの名前が見えているかを決める。

エスケープハッチは物理名で書かれる。

```yaml
where: {kind: sql, expression: "CAST(RENTAL_AT AS DATE) >= CURRENT_DATE - 90"}
```

一方、生成 SQL 側はテーブルに別名を付ける（`FROM warehouse.fact_rental_progress AS f`）。すると式の中の修飾なし列名（`RENTAL_AT`）は解決できるが、修飾付き参照（`fact_rental_progress.RENTAL_AT`）は壊れる。

決めること:

- 別名を付けない形を規範にするか、別名を付けたうえで「エスケープハッチでは修飾なし列名だけを書く」という制約を課すか
- 到達 JOIN が入って同名列が複数のテーブルに現れたとき、曖昧な列参照をどう扱うか
- 式をどこに挿入するか。`WHERE` に `AND` で連結するか、括弧で囲むか
- どの別名が見えているかを spec に書くか

### 前提

- `segment-spec.md` の Escape Hatches は「構文エラーはコンパイル時に出る（断片も sqlglot でパースされる）。意味・型・名前解決は検査しない」と明記している。名前解決を検査しないなら、**どの名前が見えているかを spec が約束する**しかない。
- 同じ節が「サブセグメント全体・セグメント全体を生 SQL にする形は持たない」とも明記している。

---
元ファイル: `docs/wayfinder/tickets/T8-escape-hatch-predicate.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 テーブルに別名を付けない形にするか、エスケープハッチは修飾なし列名だけという制約にするか決める
- [x] #2 到達 JOIN で同名列が複数現れたときの曖昧な参照の扱いを決める
- [x] #3 式の挿入位置と、括弧や AND での合成方法を決める
- [x] #4 どの名前が見えているかを spec に書くか決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

エスケープハッチの列参照は `{{ field }}` か `{{ id.field }}` のタグで書く。
コンパイラがタグを別名に展開する。式は文字列連結せず AST で合成する。
`aggregate_subsegment` の起点テーブルの別名は `<CTE 名>_main` にする。

- 物理名の直書きは不採用。別名がハッシュ由来なので修飾付き参照を書けない。同名列の曖昧さも実行時エラーになる。
- 起点の固定名 (例: `d`) は不採用。どのサブセグメントのものか名前から分からない。
- タグ外の列名の直書きは誤用とし、検査は足さない。

### Resolution

**列参照は物理名の直書きではなく、`{{ }}` タグで書く。** Hightouch の Traits（`{{column "field_name"}}`）を参考にした。生の物理名を直書きする方式だと、T7 の別名がすべてハッシュ由来のため、修飾付き参照が原理的に解決できず、同名列の曖昧さも warehouse の実行時エラーに委ねるしかなかった。タグ方式は、`{kind: field}` と同じ検査・同じ到達導出ロジックを再利用できるため、この2点が構造的に解消する。

```yaml
# 旧版（物理名の直書き）
where: {kind: sql, expression: "CAST(RENTAL_AT AS DATE) >= CURRENT_DATE - 90"}

# 新版（タグ）
where: {kind: sql, expression: "CAST({{ RENTAL_AT }} AS DATE) >= CURRENT_DATE - 90"}
where: {kind: sql, expression: "{{ RETURN_DATE }} > {{ dim_products.RESTOCK_DATE }}"}
```

#### 決定1: タグの記法

`{{ field }}`（修飾なし＝起点の列）と `{{ id.field }}`（修飾あり＝到達列）の両方を許す。Reachable Fields（`docs/spec/segment-spec.md`） 決定2（起点は `attribute_subsegment` では `population`、`aggregate_subsegment` では `dataset`）と同じ規則を再利用する。新しい省略規則は作らない。

#### 決定2: 複数タグが複数データセットを名指ししたときの判定

1つのエスケープハッチは、何個でもタグを書けるため3つ以上のデータセットを名指しできる。T2（TASK-18） 決定4の「述語が名指しする2つのデータセットは、起点からの多側へのホップの並びが入れ子でなければならない」を、「2つ」から「タグが名指しした全データセット」に一般化して適用する。入れ子でなければ落とす。一側へのホップ（`LEFT JOIN`）を指すタグは判定に関係しない。

エスケープハッチの式全体は1つの葉として扱う。タグが名指しした到達先を束ねる `EXISTS` の境界の中に、式全体をそのまま置く（式をタグの境界で分割しない）。

#### 決定3: aggregate_subsegment の起点テーブルの別名

T7 は「到達で JOIN したテーブル」の別名（`<物理テーブル名>_<hash8>`、連鎖ハッシュ）しか決めておらず、`aggregate_subsegment` の事前集約サブクエリの起点テーブル自体（`dataset` そのもの）の別名は未定だった。

**`<そのサブセグメントの CTE 名>_main` にする。** 例えば、サブセグメントの CTE 名が `s_agg_edb00c07` なら、起点テーブルの別名は `s_agg_edb00c07_main` になる。

population と同じ扱いで固定名（例: `d`）にする案も検討したが、採らなかった。1つの生成 SQL に複数の aggregate サブクエリが並んだとき、固定名だとどの `d` がどのサブセグメントのものか名前だけでは読み取れない。CTE 名から派生させれば、生成 SQL を読むときに起点テーブルがどのサブセグメントに属するかが名前だけで分かる。T7 決定3の「部品が名前で識別できる」という理由と同じ方向である。

この別名は、T7 決定1の連鎖ハッシュの種にもなる。population 起点の連鎖の種が `p` であるのと同様に、`aggregate_subsegment` 内部の連鎖（T3（TASK-29） の多段キー解決）の種は `<サブセグメントの CTE 名>_main` になる。

#### 決定4: 式の挿入方法

タグ展開後の文字列を sqlglot でパースし、既存の述語木の AST と `exp.and_` / `exp.or_` で合成する。文字列連結はしない。括弧は sqlglot の出力ロジックに任せる。エスケープハッチの中身がトップレベルの `OR` を含んでいても、手動の括弧管理は不要になる。

#### 決定5: 地の文（タグの外側）で列名を直書きすることの扱い

**想定した使い方ではない。特別な検査は追加しない。** タグを経由しない列参照は、コンパイラがその存在を認識できないため、必要な `JOIN` / `EXISTS` が導出されない。直書きした列がその時点の `FROM` / `JOIN` に無ければ実行時エラーになる。誤用として扱い、静的検査で防ぐことはしない。

#### 決定6: 検査の再利用

新しい検査番号は振らない。既存の検査 4（参照トークンのドット数）・6・8・9（`field` / `{kind: field}.name` が起点または到達先の field 名である）・14（多側へのホップの入れ子）を、タグ内の参照トークンにも同様に適用する。文言は `segment-spec.md` の Validation に反映済み。

#### 文書の改修

| 文書 | 改修内容 | 担当 |
| --- | --- | --- |
| `docs/spec/segment-spec.md` | Escape Hatches の Important Notes / Examples をタグ記法に更新。Validation にタグ内参照への適用を明記 | **本チケットで完了** |
| `docs/spec/sql-generation.md` | 決定1〜4の別名・展開順序・AST 合成方法を正典として書き込む | T16（TASK-14） |

#### 他チケットへの申し送り

| チケット | 送る内容 |
| --- | --- |
| T9（TASK-64） | Having 側のエスケープハッチにも同じタグ機構を再利用できる。ただし集約後の式にどう当てはめるか（`GROUP BY` に無い列を参照できるか等）は T9 が置き場所を決めた後に判断する |
| T16（TASK-14） | 決定1〜4（タグ展開の順序、AST 合成、起点テーブルの別名、複数タグの判定の一般化）を `sql-generation.md` にそのまま反映する |
| T20（TASK-19） | タグ展開は sqlglot パースより**前**に行う必要がある（`{{ }}` は SQL として不正なため）。パイプラインの順序は「タグ抽出・検査・展開 → 展開後の文字列を sqlglot でパース」になる。T20 が決める構文検査の範囲は、展開後の文字列に対して適用する |

#### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| Hightouch は列参照を `{{column "field_name"}}` というタグで書き、物理スキーマへの解決をコンパイラに委ねている | 2026-09-24 に取得した `https://hightouch.com/docs/customer-studio/traits` の内容（WebFetch による要約） | **未検査。** 要約を経由しており、原文ページを直接確認していない |
| サブセグメントの CTE 名（`s_agg_<hash8>` 等）は一意に決まる | T7 Resolution 命名規則表 | **未検査。** T7 自身の設計判断であり、これを強制する検査は無い |
| 到達で JOIN したテーブルの連鎖ハッシュは「前のホップの別名」を種にする | T7 Resolution 決定1 | **未検査。** T7 自身も「実 DB でも sqlglot でも実行していない」と明記 |
| T2 決定4の入れ子判定は、2つを超えるデータセット参照にも同じ判定原理で一般化できる | 本セッションでの導出（T1 の `EXISTS` 境界規則が「1本の連鎖で束縛できるか」を見ていることに基づく） | **未検査。** 形式的な証明はしていない |
| `{{ }}` を含む文字列は sqlglot の `parse_one` に直接渡すと `ParseError` になる | `{{` `}}` は SQL の字句として定義されていないという一般知識 | **未検査。** タグ展開前の文字列を実際に sqlglot に通していない |
| タグを経由しない列参照は、対応する `JOIN` / `EXISTS` が導出されないため実行時エラーになる | 本セッションでの推論（SQL の一般的な名前解決の挙動） | **未検査。** 実際の warehouse で実行していない |
<!-- SECTION:FINAL_SUMMARY:END -->
