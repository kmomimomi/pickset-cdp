# T9 Having エスケープハッチの評価位置を決める

- label: `wayfinder:grilling`
- parent: [SQL 生成規則の確定と期待 SQL の反映](../map-sql-generation.md)
- status: **closed**
- blocked-by: [T3 多段キー解決の正規形を決める](./T3-multi-hop-key-resolution.md)

## Question

Having エスケープハッチを生成 SQL のどこに置くかを決める。

`having: {kind: sql, expression: "COUNT(DISTINCT TITLE_ID) >= 5"}` は集約後の真偽値を返す。[C2 集約サブセグメントの正規形と 0 行キーの既定値規則を決める](./C2-aggregate-normal-form.md) の正規形は「事前集約 → `LEFT JOIN` → 外側 `WHERE`」なので、置ける場所が限られる。

| 置き場所 | 可否 |
| --- | --- |
| 内側の `HAVING` | 置ける。ただし 0 行キーは事前集約に行が出ないため構造的に除外される |
| 外側の `WHERE` | 置けない。集約関数を書けない |
| 式を書き換えて `COALESCE` を当てる | 採れない。集約後の真偽値を受け取る契約なので、真偽値に既定値を当てることになる |

内側の `HAVING` に置くと、`kind: metric` 側と挙動が揃わない。`kind: metric` は `default_value` を宣言すれば 0 行キーが候補に残るが、`kind: sql` では残せない。

決めること:

- 評価位置
- `kind: metric` と挙動が揃わない点を spec にどう書くか

## 前提

- `test-cases.md` の G19 がこのケースである。期待 SQL を書くにはこの決定が必要になる。
- `test-cases.md` の「空けたままにするセル」は「Escape Hatch 内の式の意味・型・名前解決」をテストしないと記載済みである。ここで決めるのは置き場所だけで、式の中身の検査は増やさない。

## Resolution

**`having: {kind: sql}` は、事前集約サブクエリの内側で式全体を真偽値の1列として `SELECT` し、外側 `WHERE` で判定する。** [T8 述語エスケープハッチの名前解決を決める](./T8-escape-hatch-predicate.md) で決めた `{{ }}` タグ記法を、Having 側にも適用する。

```sql
-- default_value 未宣言。旧版で「内側の HAVING に置く」とした場合と結果は同じ
LEFT JOIN (
  SELECT MEMBER_ID AS k0,
         (COUNT(DISTINCT TITLE_ID) >= 5) AS flag_a1b2c3
  FROM warehouse.fact_rental_progress
  GROUP BY MEMBER_ID
) AS a0 ON p.MEMBER_ID = a0.k0
WHERE a0.flag_a1b2c3   -- 0行キーは NULL になり、SQL の三値論理で自然に除外される

-- default_value: false を宣言。0行キーも候補に残る
WHERE COALESCE(a0.flag_a1b2c3, FALSE)
```

### 決定1: 評価方法を「値としての SELECT」に統一する

チケット本文の消去法で、外側 `WHERE`（集約関数を書けない）と、式を書き換えて `COALESCE` を当てる案（真偽値の契約と矛盾）は落ちる。残る選択肢は「内側の `HAVING` で行を落とす」と「式全体を真偽値の列として `SELECT` し、外側 `WHERE` で見る」の2つだが、この2つは `default_value` が無ければ完全に同じ結果を返す。0行キーはどちらの案でも「事前集約サブクエリに行自体が出現しない」ため除外される。

**「値としての SELECT」を採る。** 理由は決定2で `default_value` を足すときに、この形でないと0行キーを残せないためである。

### 決定2: `default_value`（boolean）を追加し、`kind: metric` と対称にする

[C2 集約サブセグメントの正規形と 0 行キーの既定値規則を決める](./C2-aggregate-normal-form.md) は `kind: metric` の0行キー既定値を「宣言駆動の `COALESCE`」で解決した。`kind: sql` の式は意味を検査しないため、式の**内部**に `COALESCE` を当てることはできない。しかし式**全体**を1つの値として外側から `COALESCE` するなら、意味を見ずに同じ仕組みを再現できる。決定1の形にしたことで、この道が開く。

`default_value` の型は常に boolean に固定する。`kind: metric` の `default_value` はメトリックの `datatype` に従うが（[T4](./T4-metric-namespace-and-join.md)）、`kind: sql` の having は常に真偽値を返す契約なので、型を選ぶ余地が無い。

この決定により、チケット本文が挙げていた「`kind: metric` と挙動が揃わない」という非対称性は、**書き方の工夫ではなく仕組みそのものを揃えることで解消する。**

### 決定3: Having のタグは起点の列に限る。到達列（`{{ id.field }}`）は書けない

[T8](./T8-escape-hatch-predicate.md) は `where` 側のタグに `{{ field }}`（起点）と `{{ id.field }}`（到達列）の両方を許した。Having では `{{ id.field }}` を許さない。

理由は役割分担である。行の絞り込みは `where` の責務で、到達 JOIN の導出ロジック（`EXISTS` / `LEFT JOIN` の境界決定）もそこにある。`having` は集約結果の判定だけを持つ。到達列を使った絞り込みが必要なら `where` に書く。

### 決定4: 地の文の直書きは想定しない

[T8](./T8-escape-hatch-predicate.md) 決定5をそのまま引き継ぐ。列参照は常に `{{ }}` タグで書き、地の文への直書きは誤用として扱う。検査は追加しない。

### 決定5: 真偽値の列の別名

T7 の命名規則表には、集約列（メトリック用）の別名しか無く、`kind: sql` の having が返す真偽値の列は対象外だった。**`flag_<hash6>` にする。** `hash6` は式の正規化文字列（タグ展開後、sqlglot で正規化した文字列）を sha256 にかけた先頭6桁。メトリックの列 `"<集約関数>_<物理列名>_<hash6>"` と同じ「内容決定的・hash6」の形に揃える。

### 文書の改修

| 文書 | 改修内容 | 担当 |
| --- | --- | --- |
| `docs/spec/segment-spec.md` | Having の Schema に `default_value` を追加。Important Notes・Examples を更新。Validation Stage 1 に検査16/17を追加 | **本チケットで完了** |
| `docs/test-plan/test-cases.md` | N31・N32 を追加。G18・G19 をタグ記法に更新。`default_value` を使う G19b を追加 | **本チケットで完了** |
| `docs/spec/sql-generation.md` | 決定1〜5（値としての SELECT、`flag_<hash6>`、外側 `WHERE` の形）を正典として書き込む | [T16](./T16-write-sql-generation.md) |

### 他チケットへの申し送り

| チケット | 送る内容 |
| --- | --- |
| [T16](./T16-write-sql-generation.md) | 決定1〜5をそのまま `sql-generation.md` に反映する。特に `flag_<hash6>` の命名規則と、`default_value` 宣言時／未宣言時の2パターンの SQL |
| [T18](./T18-add-axes-and-cases.md) | G19b（`default_value: false` で0行キーを残す having）の Golden ケースを正式に追加する |
| [T19](./T19-fill-expected-sql.md) | G19・G19b の期待 SQL に、決定1の形（`SELECT` した真偽値列＋外側 `WHERE`）を適用する |

### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| Hightouch の SQL Aggregation トレイトは「default value」と「resulting property type」を設定できる | 2026-09-24 に再取得した `https://hightouch.com/docs/customer-studio/traits` の記述（"You also configure: a default value, the resulting property type"） | **未検査。** 実装方式（外側から `COALESCE` を当てているか）は原文に記載が無く、本チケットの設計は Hightouch の実装の推測ではなく [C2](./C2-aggregate-normal-form.md) の既存パターンの再利用として導出した |
| `kind: metric` の0行キー既定値は宣言駆動の `COALESCE` で解決される | C2 Resolution | **未検査。** 対応する検査項目は無く、実 DB でも sqlglot でも実行していない |
| SQL の `WHERE` 句で真偽値列が `NULL` のとき、その行は三値論理により除外される | SQL標準の一般的な挙動 | **未検査。** 本ツールが生成した SQL を実 DB で実行していない |
| メトリックの列は `"<集約関数>_<物理列名>_<hash6>"` で一意に決まる | T7 Resolution 命名規則表 | **未検査。** T7 自身の設計判断であり、これを強制する検査は無い |
| `having` は `aggregate_subsegment` にのみ存在する | `segment-spec.md` の Set Expressions の Schema（`having` が `aggregate_subsegment` の行にのみ現れる） | **未検査。** 対応する検査項目は無い |
