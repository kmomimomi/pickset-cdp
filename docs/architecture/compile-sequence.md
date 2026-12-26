# セグメント仕様から SQL ができるまで

この文書は、セグメント仕様の YAML が SQL になるまでの4つの段階を、1段階ずつ説明する。各段階の規則について、その規則を外すと何が壊れるかも示す。

規則を変える前に読む。「この分岐を消して大丈夫か」「この検査は何を防いでいるか」を確かめるためである。

規則の文面は [`sql-generation.md`](../spec/sql-generation.md) と [`segment-spec.md`](../spec/segment-spec.md) にある。モジュールの分け方は [`code-structure.md`](./code-structure.md) にある。この文書は、どちらも繰り返さない。

例の値は、関数を実際に動かして印字したものである。境界を置く過程の出力は、`_Placer.place` を包んだ追跡用の関数で印字し、読みやすいように条件の書き方を整えた。golden と一致する例には、その ID を付けた。次の2つは、関数の出力ではない。

- 「先に知っておく SQL の部品」の小さな表と、それを読んで導いた結果
- 「外すと何が起きるか」で示す、pickset が出力しない形の SQL（手で書いたもの）

## 目次

- [先に知っておく SQL の部品](#先に知っておく-sql-の部品)
  - [説明用のテーブル](#説明用のテーブル)
  - [一側へは LEFT JOIN、多側へは EXISTS](#一側へは-left-join多側へは-exists)
- [処理の流れ](#処理の流れ)
- [言葉](#言葉)
- [1つの入力で4段階を追う（G28）](#1つの入力で4段階を追うg28)
- [段階1: 読み取り](#段階1-読み取り)
  - [semantic model を見ずに検査する](#semantic-model-を見ずに検査する)
  - [ハッシュの入力を、書かれた形のまま持つ](#ハッシュの入力を書かれた形のまま持つ)
- [段階2: 解決](#段階2-解決)
  - [列ごとに経路を決める](#列ごとに経路を決める)
  - [経路の形を (多側へ)\*(一側へ)\* に限る（検査15）](#経路の形を-多側へ一側へ-に限る検査15)
  - [1つの述語の多側へのホップは入れ子にする（検査14）](#1つの述語の多側へのホップは入れ子にする検査14)
  - [集約のキーを解決する（検査7）](#集約のキーを解決する検査7)
  - [事実は resolver で作り切る](#事実は-resolver-で作り切る)
- [段階3: 論理プラン](#段階3-論理プラン)
  - [not を原子まで押し下げる（NNF）](#not-を原子まで押し下げるnnf)
  - [境界を置く4つの分岐](#境界を置く4つの分岐)
  - [分岐1: 展開先が多側へのホップ1つだけなら、EXISTS で包む](#分岐1-展開先が多側へのホップ1つだけならexists-で包む)
  - [分岐2: 展開先が「なし」だけなら、そのまま置く](#分岐2-展開先がなしだけならそのまま置く)
  - [分岐3: or は包まずに子へ降りる](#分岐3-or-は包まずに子へ降りる)
  - [分岐4: and は子を組に分ける](#分岐4-and-は子を組に分ける)
  - [同じ行で判定できない3つの形](#同じ行で判定できない3つの形)
  - [多側へのホップが2本続くとき（G36）](#多側へのホップが2本続くときg36)
  - [一側へのホップを登録するスコープ](#一側へのホップを登録するスコープ)
  - [集約サブセグメントのスコープ](#集約サブセグメントのスコープ)
- [段階4: 描画](#段階4-描画)
  - [識別子は描画で決める](#識別子は描画で決める)
  - [列の別名を scopes\[n\] で引く](#列の別名を-scopesn-で引く)
  - [多側へのホップは EXISTS でしか描かない](#多側へのホップは-exists-でしか描かない)
  - [相関条件と ON 条件の向き](#相関条件と-on-条件の向き)
- [関数の一覧](#関数の一覧)

---

## 先に知っておく SQL の部品

### 説明用のテーブル

この節の表は、説明のために作った小さな例である。実際のデータでも、テストの入力でもない。

**dim_prefecture（都道府県）**

| PREFECTURE_ID | REGION |
| --- | --- |
| 13 | 関東 |
| 27 | 近畿 |

**dim_members（会員）**

| MEMBER_ID | PREFECTURE_ID |
| --- | --- |
| 1 | 13 |
| 2 | 27 |
| 3 | 13 |

**fact_rental_progress（レンタル）**

| RENTAL_ID | MEMBER_ID | DUE_DATE | RETURN_DATE |
| --- | --- | --- | --- |
| 101 | 1 | 10/01 | 10/05 |
| 102 | 1 | 10/10 | 10/08 |
| 103 | 2 | 10/03 | 10/09 |

テーブルの間には、次の関係がある。

- 複数の会員が、同じ都道府県に住める。会員から都道府県を見ると、行き先は常に1行である。
- 1人の会員が、複数のレンタルをできる。会員からレンタルを見ると、行き先は0行以上である。

### 一側へは LEFT JOIN、多側へは EXISTS

会員から都道府県へつなぐときは、`LEFT JOIN` を使う。会員1人に都道府県は1つなので、行は増えない。

```sql
SELECT p.MEMBER_ID, pref.REGION
FROM dim_members AS p
LEFT JOIN dim_prefecture AS pref ON p.PREFECTURE_ID = pref.PREFECTURE_ID
```

| MEMBER_ID | REGION |
| --- | --- |
| 1 | 関東 |
| 2 | 近畿 |
| 3 | 関東 |

会員からレンタルへ同じようにつなぐと、行が増える。会員1が2行になる。

```sql
SELECT p.MEMBER_ID, r.RENTAL_ID
FROM dim_members AS p
LEFT JOIN fact_rental_progress AS r ON p.MEMBER_ID = r.MEMBER_ID
```

| MEMBER_ID | RENTAL_ID |
| --- | --- |
| 1 | 101 |
| 1 | 102 |
| 2 | 103 |
| 3 | （空） |

行が増えると、2つのことが壊れる。

1. 会員の ID が重複する。`sql-generation.md` の「不変条件」は、各ノードが `population_key` の重複なし集合を表すと定めている。
2. 増えた行の上で集約すると、二重に数える。たとえばレンタルごとの金額を合計するときに、レンタルの明細を `JOIN` したとする。レンタル1件の金額を、明細の本数だけ足してしまう。`DISTINCT` を付けても直らない。集約は、重複を畳む前に計算されるからである（[T1](../wayfinder/tickets/T1-reachability-graph.md) の決定1）。

そこで、行き先が0行以上になる側の条件は `EXISTS` で書く。`EXISTS` は、会員1人ごとに「条件に合うレンタルが1件以上あるか」を調べる。会員の行は増えない。

```sql
SELECT p.MEMBER_ID
FROM dim_members AS p
WHERE EXISTS (
  SELECT 1
  FROM fact_rental_progress AS r
  WHERE r.MEMBER_ID = p.MEMBER_ID
    AND r.RETURN_DATE > r.DUE_DATE
)
```

| MEMBER_ID |
| --- |
| 1 |
| 2 |

`r.MEMBER_ID = p.MEMBER_ID` は、`EXISTS` の中のレンタルと、外側の会員を結ぶ条件である。この文書では「相関条件」と呼ぶ。

| 向き | 呼び方 | SQL | 行の数 |
| --- | --- | --- | --- |
| 会員 → 都道府県（行き先が1行） | 一側へ | `LEFT JOIN` | 増えない |
| 会員 → レンタル（行き先が0行以上） | 多側へ | `EXISTS` | 増えない |

一側へのホップを `INNER JOIN` にしない理由は、`sql-generation.md` の「一側へのホップ」にある。行を落とす判断は述語だけに持たせ、JOIN は列を供給するだけにする。

## 処理の流れ

条件の YAML から SQL までは、4つの段階を通る。semantic model は、その前に別に読み込む。

```mermaid
flowchart TD
    YM["semantic model の YAML"]
    YS["セグメント仕様の YAML"]
    M["SemanticModel と ReachGraph"]
    S["SegmentSpec"]
    R["ResolvedSegment<br/>列ごとの経路を決めた条件"]
    L["LogicalPlan<br/>EXISTS の境界と、FROM ごとの一側への JOIN の並び"]
    Q["SQL の文字列"]
    YM -->|"parse_semantic_model"| M
    YS -->|"1. parse_segment"| S
    S -->|"2. resolve_segment"| R
    M --> R
    R -->|"3. plan_segment<br/>（place_exists_boundaries を使う）"| L
    L -->|"4. render_sql"| Q
    M --> Q
```

| 段階 | 関数 | 受け取るもの | 返すもの | 決めること |
| --- | --- | --- | --- | --- |
| 1. 読み取り | `parse_segment` | YAML を読んだ dict | `SegmentSpec` | YAML が正しい形か。CTE 名のハッシュの入力 |
| 2. 解決 | `resolve_segment` | `SegmentSpec`、`SemanticModel`、`ReachGraph` | `ResolvedSegment` | 条件が名指す列ごとに、起点からどの関係を辿るか |
| 3. 論理プラン | `plan_segment` | `ResolvedSegment` | `LogicalPlan` | どの条件を `EXISTS` で囲むか。どの一側への `LEFT JOIN` をどの `FROM` に置くか |
| 4. 描画 | `render_sql` | `LogicalPlan`、`SemanticModel` | SQL の文字列 | CTE 名・別名・列名。SQL の構文 |

段階3の中心は `place_exists_boundaries` である。`planner.py` の大半は、サブセグメントの種類ごとに値を詰め替える処理である。

## 言葉

コードの名前と、この文書の言葉を対応させる。

| 言葉 | 意味 | コードでの形 |
| --- | --- | --- |
| ホップ | 関係を1本辿ること。関係と向きを持つ | `Hop` |
| 一側へ・多側へ | ホップの向き。関係を N:1 の向きに辿るホップが一側へのホップである。1:N の向きに辿るホップが多側へのホップである | `Hop.direction`（`Direction.TO_ONE` / `TO_MANY`） |
| 経路 | 起点のデータセットから、列があるデータセットまでのホップの並び | `FieldReference.path` |
| 先頭の多側へのホップ | 経路の先頭から続く多側へのホップ。経路の残りは一側へのホップだけである | `FieldReference.leading_to_many_hops`・`trailing_to_one_hops` |
| 原子 | `and` / `or` / `not` を含まない、条件1つ | `PredicateAtom`・`EscapeHatchAtom` |
| 展開の並び | 原子が名指す列の先頭の多側へのホップのうち、最も長いもの | `expansion_chain` |
| EXISTS の段 | `EXISTS` の入れ子の段。0 はサブセグメント直下の `FROM` | `_Placer.place` の `exists_level` |
| 展開先 | EXISTS の段 `d` で、原子が次に進む多側へのホップ。展開の並びの `d` 番目である。無ければ「なし」 | `_atom_expansion(atom, exists_level)`。「なし」は `None` |
| 基底側 | 今の段で、展開先が「なし」の列。今いるスコープの起点と、そこから一側へ辿って届くデータセットの列である。段0では、サブセグメントの起点の側になる | 展開先が `None` |
| 必須の展開先 | `and` の子のうち、展開先が多側へのホップ1つだけに定まる子の、その多側へのホップ。`sql-generation.md` は「必須の到達先」と呼ぶ | `_group_by_required_expansion` の `required` |
| スコープ | 1つの `FROM` の起点と、そこに `LEFT JOIN` で並べる一側へのホップ | `FromScope`（`FromScope.to_one_hops`） |

## 1つの入力で4段階を追う（G28）

「関東に住んでいて、返却期限を過ぎたレンタルがある会員」を例にする。一側へのホップと多側へのホップを、1つの `and` に含む。集約サブセグメントの例は、`code-structure.md` の「1つの例で追う」（G35）にある。

```yaml
population: dim_members
set_expression:
  kind: attribute_subsegment
  where:
    kind: and
    nodes:
    - {kind: predicate, field: dim_prefecture.REGION, op: eq, value: 関東}
    - kind: predicate
      field: fact_rental_progress.RETURN_DATE
      op: gt
      value: {kind: field, name: fact_rental_progress.DUE_DATE}
```

**1. 読み取り。** `parse_segment` は、型の付いた `AttributeSubsegment` を返す。`hash_input` は、YAML に書かれた `where` を正規化した JSON である。

```
AttributeSubsegment(
  hash_input='{"where":{"kind":"and","nodes":[{"field":"dim_prefecture.REGION","kind":"predicate","op":"eq","value":"関東"},{"field":"fact_rental_progress.RETURN_DATE","kind":"predicate","op":"gt","value":{"kind":"field","name":"fact_rental_progress.DUE_DATE"}}]}}',
  where=BooleanExpression(kind='and', nodes=(
    Predicate(field='dim_prefecture.REGION', op='eq', value='関東'),
    Predicate(field='fact_rental_progress.RETURN_DATE', op='gt',
              value=FieldValue(kind='field', name='fact_rental_progress.DUE_DATE')))))
```

**2. 解決。** `resolve_segment` は、名指された列ごとに経路を決める。経路から、先頭の多側へのホップ（`leading_to_many_hops`）と残りの一側へのホップ（`trailing_to_one_hops`）を引ける。

| 条件 | 名指す列 | 経路 | `leading_to_many_hops` | `trailing_to_one_hops` | 展開の並び |
| --- | --- | --- | --- | --- | --- |
| `REGION = 関東` | `dim_prefecture.REGION` | `[members_to_prefecture:to_one]` | なし | `[members_to_prefecture:to_one]` | なし |
| `RETURN_DATE > DUE_DATE` | `fact_rental_progress.RETURN_DATE` | `[rental_to_member:to_many]` | `[rental_to_member:to_many]` | なし | `[rental_to_member:to_many]` |
| 同上 | `fact_rental_progress.DUE_DATE` | `[rental_to_member:to_many]` | `[rental_to_member:to_many]` | なし | 同上 |

**3. 論理プラン。** `not` が無いので、NNF にしても木の形は変わらない。`_Placer.place` は、木を根から降りながら境界を置く。次の出力は、1行が `place` の1回の呼び出しである。

```
place(and, exists_level=0): 展開先=(None, rental_to_member:to_many)
  組: Noneの組(1件) / rental_to_member:to_manyの組(1件)
  place(REGION = 関東, exists_level=0): 展開先=(None)
    登録後の scopes = [['members_to_prefecture:to_one']]
  place(RETURN_DATE > DUE_DATE, exists_level=0): 展開先=(rental_to_member:to_many)
    place(RETURN_DATE > DUE_DATE, exists_level=1): 展開先=(None)
      登録後の scopes = [['members_to_prefecture:to_one'], []]
```

1. 根の `and` の子を、必須の展開先ごとの組に分ける。組は2つで、どちらも子1件である。
2. 1つ目の条件は、展開先が「なし」である。境界を置かない。一側へのホップ `members_to_prefecture` を、段0のスコープに登録する。
3. 2つ目の条件は、展開先が `rental_to_member` の1つである。`EXISTS` で包み、段1へ進む。段1で展開先は「なし」になる。

できる論理プランは、次のとおりである。

```
AttributeSubsegmentNode
  スコープ: 起点=dim_members、一側へのホップ=[members_to_prefecture:to_one]
  └─ and
       ├─ REGION = 関東
       └─ ExistsNode（rental_to_member:to_many、dim_members → fact_rental_progress）
            スコープ: 起点=fact_rental_progress、一側へのホップ=なし
            └─ RETURN_DATE > DUE_DATE
```

**4. 描画。** `render_sql` の出力である。golden G28 と一致する。

```sql
WITH "s_attr_69ac6394" AS (
  SELECT
    "p"."MEMBER_ID"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN "warehouse"."dim_prefecture" AS "dim_prefecture_4ba88a14"
    ON "p"."PREFECTURE_ID" = "dim_prefecture_4ba88a14"."PREFECTURE_ID"
  WHERE
    "dim_prefecture_4ba88a14"."REGION" = '関東'
    AND EXISTS(
      SELECT
        1
      FROM "warehouse"."fact_rental_progress" AS "fact_rental_progress_72159461"
      WHERE
        "fact_rental_progress_72159461"."MEMBER_ID" = "p"."MEMBER_ID"
        AND "fact_rental_progress_72159461"."RETURN_DATE" > "fact_rental_progress_72159461"."DUE_DATE"
    )
)
SELECT
  "s_attr_69ac6394"."MEMBER_ID"
FROM "s_attr_69ac6394"
```

| SQL の部分 | 論理プランの部分 |
| --- | --- |
| 外側の `LEFT JOIN dim_prefecture` | `AttributeSubsegmentNode` のスコープの一側へのホップ |
| `"REGION" = '関東'` | `and` の1つ目の子 |
| `AND EXISTS( ... )` | `and` の2つ目の子（`ExistsNode`） |
| `"MEMBER_ID" = "p"."MEMBER_ID"` | `ExistsNode` のホップ（`rental_to_member`）から作った相関条件 |
| `"RETURN_DATE" > "DUE_DATE"` | `ExistsNode` の本体 |
| `s_attr_69ac6394`、`dim_prefecture_4ba88a14` | 論理プランには無い。描画で決まる |

説明用のテーブルで読むと、結果は会員1だけになる。会員3は関東に住むが、レンタルが無い。会員2は近畿に住んでいる。

---

## 段階1: 読み取り

`parse_segment` は、YAML を読んだ dict を `SegmentSpec` にする。Stage 1 の検査（検査1〜4・16〜18）とエスケープハッチの構文は、ここで確かめる。`SegmentSpec` を作れた時点で、Stage 1 の検査はすべて通っている。

### semantic model を見ずに検査する

Stage 1 の検査は、semantic model を見ない。`parse_segment` の引数に semantic model は無い。Stage 2 の検査（検査5〜15）は、段階2で semantic model と突き合わせて行う。

Stage 1 を先に単独で行うのは、欠陥が2つ以上ある入力でも、報告する検査を1つに決めるためである。次の入力は、2つの欠陥を持つ。

- 1つ目のサブセグメントの `field` が `AGE_GRUOP`（綴りの誤り）である。Stage 2 の検査6に当たる
- 2つ目のサブセグメントの `in` のリストに NULL がある。Stage 1 の検査18に当たる

```yaml
set_expression:
  kind: intersect
  nodes:
  - kind: attribute_subsegment
    where: {kind: predicate, field: AGE_GRUOP, op: eq, value: 40代}
  - kind: attribute_subsegment
    where: {kind: predicate, field: MEMBERSHIP_TIER, op: in, value: [GOLD, null]}
```

```
segment-spec 検査18: set_expression.nodes[1].where.value
  リストの要素は str / int / float / bool / date / datetime にします（1 番目）
```

書き順では検査6の欠陥が先にあるが、検査18が報告される。NULL を直して動かし直すと、次に検査6が報告される。

```
segment-spec 検査6: set_expression.nodes[0].where.field
  dim_members から参照できる field に 'AGE_GRUOP' がありません。候補: AGE_GROUP
```

**外すと何が起きるか。** 検査を生成しながら行うと、報告する検査がセグメント仕様の書き順で決まる。利用者は、Stage 1 の誤りを直す前に Stage 2 の誤りを指摘される。今の Negative ケースは、どれも欠陥を1つだけ持つ。そのため、この順序はテストでは固定されていない。

### ハッシュの入力を、書かれた形のまま持つ

サブセグメントの `hash_input` は、YAML を読んだままの dict から作る。型に変換した後の値からは作らない。`hash_input` は、正規化した JSON の文字列として持つ。

| サブセグメント | `hash_input` に入れるもの |
| --- | --- |
| 属性サブセグメント | `where` |
| 集約サブセグメント | `dataset`、`having`、`where`（書かれていれば） |

`hash_input` は、段階4で CTE 名を決めるときに使う。CTE 名のハッシュの入力は、`sql-generation.md` の「`a_<hash8>`・`s_<attr|agg>_<hash8>`のハッシュ入力」が、YAML に書かれた形と定めている。同じ意味でも、書き方が違えば CTE 名は変わる。

| `where` の `field` | CTE 名 |
| --- | --- |
| `AGE_GROUP` | `s_attr_39abe67f` |
| `dim_members.AGE_GROUP` | `s_attr_55866ba6` |

**外すと何が起きるか。** 型に変換した後では、書かれた形が分からない。型付きのフィールドからハッシュの入力を組み立て直すと、値の書き方や省略したキーが YAML とずれる。そうなると、golden の CTE 名と一致しなくなる。

dict のまま持たずに文字列にするのは、frozen dataclass に dict を持たせるとハッシュできないからである。ノードを集合や dict のキーに使うと `TypeError: unhashable type: 'dict'` になる。同じ理由で、`in` / `not_in` の値のリストはタプルに変える。比べた別案は、`why-this-structure.md` の「ハッシュの入力をどう持つか」にある。

---

## 段階2: 解決

`resolve_segment` は、`SegmentSpec` を semantic model と突き合わせる。Stage 2 の検査（検査5〜15）を当てながら、次の値を作る。

| 作る値 | 型 | 対応する検査 |
| --- | --- | --- |
| 列ごとの経路と、その先頭の多側へのホップ・一側へのホップ | `FieldReference`（`path`・`leading_to_many_hops`・`trailing_to_one_hops`） | 検査15 |
| 原子の展開の並び | `ResolvedPredicate.expansion_chain` | 検査14 |
| 集約のキー解決 | `KeyResolution`（`path`・`column`） | 検査7 |
| メトリック式が参照する列 | `ResolvedMetricHaving.metric_references` | ― |

### 列ごとに経路を決める

経路は `ReachGraph.path` が幅優先で探す。関係のグラフは、各データセットから population への経路がちょうど1本だけ、という semantic model の不変条件を満たす。そのため、任意の2つのデータセットの間の経路も1本に定まる。経路の候補を比べて選ぶ処理は無い。この不変条件の理由は、[T1](../wayfinder/tickets/T1-reachability-graph.md) の決定10にある。

ドットの無い参照（`AGE_GROUP`）は、起点のデータセットの列を指す。起点は、属性サブセグメントでは population、集約サブセグメントでは `dataset` である。

### 経路の形を (多側へ)\*(一側へ)\* に限る（検査15）

経路は、多側へ0回以上辿ってから、一側へ0回以上辿る形に限る。一度一側へ辿ったら、もう多側へは辿れない。

| 形 | 例（起点は `fact_rental_progress`） | 判定 |
| --- | --- | --- |
| 一側へだけ | `fact_rental_progress → dim_members → dim_prefecture` | 通る |
| 多側へ辿ってから一側へ | `fact_rental_progress → fact_rental_lines → dim_titles` | 通る |
| 多側へ2回 | `fact_rental_progress → fact_rental_lines → fact_rental_line_events` | 通る |
| 一側へ辿ってから多側へ | `fact_rental_progress → dim_members → fact_payments` | 落ちる |

次の集約サブセグメントは、レンタルを数える条件に、支払いの金額を書いている。`fact_rental_progress` から `fact_payments` へは、一側へ辿ってから多側へ辿る経路しか無い。

```yaml
kind: aggregate_subsegment
dataset: fact_rental_progress
where: {kind: predicate, field: fact_payments.AMOUNT, op: gte, value: 1}
having: {kind: metric, name: rental_count, op: gte, value: 3}
```

```
segment-spec 検査15: set_expression.where.field
  fact_payments への経路が (1:N)* → (N:1)* の形になっていません
```

**外すと何が起きるか。** 多側へ辿ると、起点の子孫に狭まる。条件は起点の行についてのままである。一側へ辿ってから多側へ辿ると、起点の兄弟に届く。上の例を通すと、条件は「そのレンタルをした会員に、1円以上の支払いがある」になる。レンタルの行についての条件ではなくなる。

### 1つの述語の多側へのホップは入れ子にする（検査14）

1つの述語が名指す列は、左辺と右辺の最大2つである。2つの列の先頭の多側へのホップは、片方がもう片方の先頭部分でなければならない。一側へのホップは判定に関係しない。

resolver は、この検査と一緒に展開の並び（`expansion_chain`）を作る。展開の並びは、2つの列の先頭の多側へのホップのうち長いほうである。

次の述語は、レンタルの DVD の点数と、支払いの金額を比べる。会員から見て、レンタルと支払いへは、別々の多側へのホップで辿る。

```yaml
kind: attribute_subsegment
where:
  kind: predicate
  field: fact_rental_progress.DVD_BLURAY_ITEMS
  op: gt
  value: {kind: field, name: fact_payments.AMOUNT}
```

```
segment-spec 検査14: set_expression.where
  fact_rental_progress と fact_payments への多側へのホップの並びが入れ子になっていません。経路が分かれた先の2つのデータセットは、1つの述語で名指しできません
```

**外すと何が起きるか。** 無理に描くと、次の形になる（この SQL は手で書いた。pickset は出力しない）。

```sql
WHERE EXISTS (
  SELECT 1 FROM fact_rental_progress AS r
  WHERE r.MEMBER_ID = p.MEMBER_ID
    AND EXISTS (
      SELECT 1 FROM fact_payments AS y
      WHERE y.MEMBER_ID = p.MEMBER_ID
        AND r.DVD_BLURAY_ITEMS > y.AMOUNT   -- どのレンタルとどの支払いを対応させるかが宣言されていない
    )
)
```

この SQL は「あるレンタルとある支払いの組」を探す。どのレンタルとどの支払いを対応させるかは、semantic model のどこにも宣言されていない。対応の無い組を返すより、検査で落とす。書きたい場合は、述語のエスケープハッチで書く。理由の出典は、[T2](../wayfinder/tickets/T2-reached-field-syntax.md) の決定4である。

検査14を通った述語は、展開の並びを1つだけ持つ。段階3は、この展開の並びに沿って `EXISTS` を入れ子にする。

### 集約のキーを解決する（検査7）

集約サブセグメントでは、`dataset` の行を会員ごとにまとめる。resolver は、まとめるための経路 `key.path` と、`GROUP BY` に使う列 `key.column` を決める。

| 値 | 条件 |
| --- | --- |
| `key.path` | `dataset` から population への経路。一側へのホップだけで、1ホップ以上ある |
| `key.column` | `key.path` の最後のホップの `on` のうち、population 側が `population_key` を指す条件の、反対側の列 |

たとえば、`dataset` が `fact_rental_lines` のとき、`key.path` は `[lines_to_progress:to_one, rental_to_member:to_one]` である。最後のホップ `rental_to_member` の `on` は `MEMBER_ID = MEMBER_ID` なので、`key.column` は `fact_rental_progress.MEMBER_ID` になる。

`dataset` が `dim_prefecture` のときは、population へ一側へのホップだけでは辿れない。

```
segment-spec 検査7: set_expression.dataset
  dim_prefecture から population dim_members へ、一側へ（N:1）のホップだけの経路がありません
```

仕様の検査7は「`dataset` が宣言済み」だけを定めている。`key.path` の2つの条件は、仕様に無い判断として実装が検査7に含めた（`code-structure.md` の「セグメント仕様のパースと解決」）。2つの条件を仕様に書くかは、[T44](../wayfinder/tickets/T44-check7-upward-path.md) で決まっていない。T44 は、2つの条件を [T3](../wayfinder/tickets/T3-multi-hop-key-resolution.md) の正規形が成り立つための条件と読んでいる。T3 の正規形は、キー解決の最後のホップの列で `GROUP BY` する形である。ただし、条件を置いた理由として書かれた文書は無い。

### 事実は resolver で作り切る

経路の多側へのホップと一側へのホップの分け方、展開の並び、キー解決は、resolver が作る。planner は `SemanticModel` を受け取らない。planner が決めるのは、SQL の形だけである。

**外すと何が起きるか。** 以前は、resolver が経路だけを作っていた。経路の多側へのホップの部分は、resolver・`exists_boundaries`・renderer の3か所で計算していた。キー列の探索は、resolver と planner の2か所で計算していた。同じ計算を2か所に書くと、規則がずれうる。ずれると、検査を通った参照が、描画で別の意味になる。比べた別案は、`why-this-structure.md` の「解決と計画の境界をどこに引くか」にある。

スコープ（`FromScope`）は resolver が作らず、planner が作る。`EXISTS` の中のスコープに入る一側へのホップは、どの原子がどの `EXISTS` に入るかで決まる。それは planner が境界を置いて初めて決まる。経緯は [T57 の Addendum](../wayfinder/tickets/T57-resolver-planner-boundary-and-exists-rule.md#addendum-スコープは-resolver-ではなく-planner-が作る2026-11-09) にある。

---

## 段階3: 論理プラン

`plan_segment` は、`ResolvedSegment` から `LogicalPlan` を作る。サブセグメントごとに、`place_exists_boundaries` が述語木に `EXISTS` の境界を置く。処理は次の順である。

1. `_to_unplaced` が、`not` を原子まで押し下げる（NNF）
2. `_Placer.place` が、木を根から降りながら境界を置く
3. `_Placer` が、各スコープに一側へのホップを登録する

論理プランは識別子を持たない。CTE 名や別名は、段階4で決まる。

### not を原子まで押し下げる（NNF）

境界を置く前に、ド・モルガンの法則で `not` を原子まで押し下げる。ド・モルガンの法則は「A かつ B ではない」と「A ではない、または B ではない」が同じ意味になる、という法則である。押し下げた `not` は、原子の `negated` に移す。`op` は反転しない。

```yaml
where:
  kind: not
  node:
    kind: and
    nodes:
    - {kind: predicate, field: AGE_GROUP, op: eq, value: 40代}
    - {kind: predicate, field: fact_rental_progress.RETURN_DATE, op: is_null}
```

```
# 解決した木                      # _to_unplaced の出力
not                                or
└─ and                             ├─ AGE_GROUP = '40代'      negated=True
     ├─ AGE_GROUP = '40代'         └─ RETURN_DATE が空         negated=True
     └─ RETURN_DATE が空
```

描画すると、`NOT` は `EXISTS` の中の条件に付く。`NOT EXISTS` にはならない。意味は「返却日が空でないレンタルが、1件でもある」である（golden ではない）。

```sql
WITH "s_attr_932bffe1" AS (
  SELECT
    "p"."MEMBER_ID"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    NOT (
      "p"."AGE_GROUP" = '40代'
    )
    OR EXISTS(
      SELECT
        1
      FROM "warehouse"."fact_rental_progress" AS "fact_rental_progress_72159461"
      WHERE
        "fact_rental_progress_72159461"."MEMBER_ID" = "p"."MEMBER_ID"
        AND NOT (
          "fact_rental_progress_72159461"."RETURN_DATE" IS NULL
        )
    )
)
SELECT
  "s_attr_932bffe1"."MEMBER_ID"
FROM "s_attr_932bffe1"
```

`op` を反転しないのは、op の一覧に `not_like` が無いからである。`like` の否定は、`not` を付けて書くしかない。

**外すと何が起きるか。** NNF にせずに境界を置くと、`not` が `EXISTS` の外に残る。その SQL は、多側へのホップを `LEFT JOIN` で描いた場合と違う行を選ぶ。次の例は [T1](../wayfinder/tickets/T1-reachability-graph.md) の決定5で確かめたもので、この節だけ注文と明細のデータを使う。条件は「web で DVD を買う、という組み合わせに当てはまらない注文」である。

```yaml
where:
  kind: not
  node:
    kind: and
    nodes:
      - {kind: predicate, field: "fact_order_lines.CATEGORY", op: eq, value: DVD}
      - {kind: predicate, field: CHANNEL, op: eq, value: web}
```

```sql
-- 基準。多側へのホップを LEFT JOIN で描いた場合
FROM fact_orders AS o
LEFT JOIN fact_order_lines AS l ON l.ORDER_ID = o.ORDER_ID
WHERE NOT (l.CATEGORY = 'DVD' AND o.CHANNEL = 'web')
```

```sql
-- NNF なし（採らない）
WHERE NOT (
  EXISTS (SELECT 1 FROM fact_order_lines AS l
          WHERE l.ORDER_ID = o.ORDER_ID AND l.CATEGORY = 'DVD')
  AND o.CHANNEL = 'web'
)
```

```sql
-- NNF あり（採用）
WHERE EXISTS (SELECT 1 FROM fact_order_lines AS l
              WHERE l.ORDER_ID = o.ORDER_ID AND NOT (l.CATEGORY = 'DVD'))
   OR NOT (o.CHANNEL = 'web')
```

```
fact_orders                     fact_order_lines
ORDER_ID  CHANNEL               ORDER_ID  CATEGORY
O1        web                   O1        DVD
O2        web                   O1        BOOK
O3        shop                  O2        DVD
O4        web                   O3        DVD
                                （O4 は明細なし）
```

| 注文 | 基準 | NNF なし | NNF あり |
| --- | --- | --- | --- |
| O1　web・DVD と BOOK | 残る（BOOK の行が `NOT(偽 ∧ 真)` で真） | **落ちる**（`NOT(真 ∧ 真)`） | 残る |
| O2　web・DVD のみ | 落ちる | 落ちる | 落ちる |
| O3　shop・DVD | 残る | 残る | 残る |
| O4　web・明細なし | 落ちる（NULL の行が unknown） | **残る**（`NOT(偽 ∧ 真)`） | 落ちる |

NNF なしは、4件中2件で基準とずれる。NNF ありは、4件すべてで基準と一致する。

### 境界を置く4つの分岐

`_Placer.place` は、部分木の「展開先の一覧」を見て、4つの分岐のどれかを選ぶ。展開先の一覧は `_subtree_expansions(node, exists_level)` が作る。部分木の原子の展開先を、重複を除いて出現順に並べたものである。

| 分岐 | 条件 | 動作 | `sql-generation.md` の規則 |
| --- | --- | --- | --- |
| 1 | 展開先の一覧が、多側へのホップ1つだけ | `_wrap` で `ExistsNode` に包み、EXISTS の段を1つ進めて中を処理する | 規則1 |
| 2 | 展開先の一覧が「なし」だけ | 境界を置かない。原子の一側へのホップをスコープに登録する | 規則2 |
| 3 | 上記以外で、部分木が `or` | 包まずに、子へ降りる | 規則3 |
| 4 | 上記以外で、部分木が `and` | 入れ子の `and` を平らにし、子を必須の展開先ごとの組に分ける。子が2件以上の組は、1つの `ExistsNode` に包む | 規則4 |

原子は、展開先を1つしか持たない。そのため、原子は分岐1か分岐2のどちらかに入る。

次の4節は、分岐ごとに、例と「外すと何が起きるか」を示す。

### 分岐1: 展開先が多側へのホップ1つだけなら、EXISTS で包む

部分木のすべての原子が同じ多側へのホップに進むなら、部分木全体を1つの `EXISTS` で包む。次の例は、レンタルの2つの条件を `and` で結ぶ（golden ではない）。

```yaml
where:
  kind: and
  nodes:
  - {kind: predicate, field: fact_rental_progress.RETURN_DATE, op: is_not_null}
  - {kind: predicate, field: fact_rental_progress.DVD_BLURAY_ITEMS, op: gte, value: 2}
```

```
place(and, exists_level=0): 展開先=(rental_to_member:to_many)
  place(and, exists_level=1): 展開先=(None)
    place(RETURN_DATE is_not_null, exists_level=1): 展開先=(None)
      登録後の scopes = [[], []]
    place(DVD_BLURAY_ITEMS >= 2, exists_level=1): 展開先=(None)
      登録後の scopes = [[], []]
```

```sql
WITH "s_attr_2d260b90" AS (
  SELECT
    "p"."MEMBER_ID"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    EXISTS(
      SELECT
        1
      FROM "warehouse"."fact_rental_progress" AS "fact_rental_progress_72159461"
      WHERE
        "fact_rental_progress_72159461"."MEMBER_ID" = "p"."MEMBER_ID"
        AND NOT "fact_rental_progress_72159461"."RETURN_DATE" IS NULL
        AND "fact_rental_progress_72159461"."DVD_BLURAY_ITEMS" >= 2
    )
)
SELECT
  "s_attr_2d260b90"."MEMBER_ID"
FROM "s_attr_2d260b90"
```

この SQL は、1件のレンタルが両方の条件を満たすことを求める。多側へのホップを `LEFT JOIN` で描いた場合も、1つの行で両方を満たす必要がある。

**外すと何が起きるか。** 条件ごとに別々の `EXISTS` に分けると、2つの条件を別々のレンタルで満たす会員も選ばれる。「返却済みのレンタルがあり、別のレンタルで2点以上借りた」会員である。

### 分岐2: 展開先が「なし」だけなら、そのまま置く

部分木のどの原子も多側へのホップに進まないなら、境界を置かない。部分木は、今いる `FROM` の `WHERE` にそのまま入る。原子が名指す列の一側へのホップは、スコープに登録する（[一側へのホップを登録するスコープ](#一側へのホップを登録するスコープ)）。

G28 の `REGION = 関東` が、この分岐に入る。一側へのホップ `members_to_prefecture` が段0のスコープに入り、外側の `FROM` に `LEFT JOIN dim_prefecture` が付く。

### 分岐3: or は包まずに子へ降りる

`or` の子が別々の展開先に進むなら、`or` 全体を `EXISTS` で包まない。子へ降りて、子ごとに分岐を選び直す。次の例は、レンタルの条件と支払いの条件を `or` で結ぶ（golden ではない）。

```yaml
where:
  kind: or
  nodes:
  - {kind: predicate, field: fact_rental_progress.RETURN_DATE, op: is_null}
  - {kind: predicate, field: fact_payments.AMOUNT, op: gte, value: 5000}
```

```
place(or, exists_level=0): 展開先=(rental_to_member:to_many, payments_to_member:to_many)
  place(RETURN_DATE is_null, exists_level=0): 展開先=(rental_to_member:to_many)
    place(RETURN_DATE is_null, exists_level=1): 展開先=(None)
      登録後の scopes = [[], []]
  place(AMOUNT >= 5000, exists_level=0): 展開先=(payments_to_member:to_many)
    place(AMOUNT >= 5000, exists_level=1): 展開先=(None)
      登録後の scopes = [[], []]
```

```sql
WITH "s_attr_bc933b94" AS (
  SELECT
    "p"."MEMBER_ID"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    EXISTS(
      SELECT
        1
      FROM "warehouse"."fact_rental_progress" AS "fact_rental_progress_72159461"
      WHERE
        "fact_rental_progress_72159461"."MEMBER_ID" = "p"."MEMBER_ID"
        AND "fact_rental_progress_72159461"."RETURN_DATE" IS NULL
    )
    OR EXISTS(
      SELECT
        1
      FROM "warehouse"."fact_payments" AS "fact_payments_9424a3f4"
      WHERE
        "fact_payments_9424a3f4"."MEMBER_ID" = "p"."MEMBER_ID"
        AND "fact_payments_9424a3f4"."AMOUNT" >= 5000
    )
)
SELECT
  "s_attr_bc933b94"."MEMBER_ID"
FROM "s_attr_bc933b94"
```

**外すと何が起きるか。** `or` が基底側の列を含むとき、`or` 全体を `EXISTS` で包むと会員が落ちる。説明用のテーブルで、`or[REGION = 関東, RETURN_DATE > DUE_DATE]` を考える。

| 描き方 | 会員3（関東、レンタル0件） |
| --- | --- |
| 多側へのホップを `LEFT JOIN` で描いた基準 | 選ばれる。レンタルの列が NULL の行が1つでき、`REGION = 関東` が真になる |
| `or` を子へ降りて描く（採用） | 選ばれる。`REGION = 関東 OR EXISTS(...)` の左が真 |
| `or` 全体をレンタルの `EXISTS` で包む | **落ちる。** レンタルが0件なので、`EXISTS` が偽になる |

この結果は、表を読んで導いた。SQL は実行していない。理由の出典は、[T1](../wayfinder/tickets/T1-reachability-graph.md) の決定4である。

### 分岐4: and は子を組に分ける

`and` の子が別々の展開先に進むなら、子を必須の展開先ごとの組に分ける。組の分け方は `_group_by_required_expansion` が決める。

1. 入れ子の `and` を平らにする（`_flatten_and`）
2. 子のうち、展開先が多側へのホップ1つだけのものを探す。その多側へのホップが、必須の展開先である。必須の展開先は、出現順に並べる
3. 必須の展開先 `h` を持つ子と、展開先が `h` と「なし」だけの兄弟を、`h` の組に入れる
4. どの組にも入らない子は、1つずつの組になる。組の位置は、組の最初の子の位置にする

子が2件以上の組は、1つの `and` にまとめて `EXISTS` で包む。子が1件の組は、その子に分岐を選び直す。

次の例は、レンタルの2条件と支払いの条件を `and` で結ぶ。golden G38 である。

```yaml
where:
  kind: and
  nodes:
  - {kind: predicate, field: fact_rental_progress.RETURN_DATE, op: is_not_null}
  - {kind: predicate, field: fact_rental_progress.DVD_BLURAY_ITEMS, op: gte, value: 3}
  - {kind: predicate, field: fact_payments.AMOUNT, op: gte, value: 1}
```

```
place(and, exists_level=0): 展開先=(rental_to_member:to_many, payments_to_member:to_many)
  組: rental_to_member:to_manyの組(2件) / payments_to_member:to_manyの組(1件)
  place(and, exists_level=1): 展開先=(None)
    place(RETURN_DATE is_not_null, exists_level=1): 展開先=(None)
      登録後の scopes = [[], []]
    place(DVD_BLURAY_ITEMS >= 3, exists_level=1): 展開先=(None)
      登録後の scopes = [[], []]
  place(AMOUNT >= 1, exists_level=0): 展開先=(payments_to_member:to_many)
    place(AMOUNT >= 1, exists_level=1): 展開先=(None)
      登録後の scopes = [[], []]
```

```sql
WITH "s_attr_1488d3ee" AS (
  SELECT
    "p"."MEMBER_ID"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    EXISTS(
      SELECT
        1
      FROM "warehouse"."fact_rental_progress" AS "fact_rental_progress_72159461"
      WHERE
        "fact_rental_progress_72159461"."MEMBER_ID" = "p"."MEMBER_ID"
        AND NOT "fact_rental_progress_72159461"."RETURN_DATE" IS NULL
        AND "fact_rental_progress_72159461"."DVD_BLURAY_ITEMS" >= 3
    )
    AND EXISTS(
      SELECT
        1
      FROM "warehouse"."fact_payments" AS "fact_payments_9424a3f4"
      WHERE
        "fact_payments_9424a3f4"."MEMBER_ID" = "p"."MEMBER_ID"
        AND "fact_payments_9424a3f4"."AMOUNT" >= 1
    )
)
SELECT
  "s_attr_1488d3ee"."MEMBER_ID"
FROM "s_attr_1488d3ee"
```

**外すと何が起きるか。** 組に分けずに子を1つずつ処理すると、レンタルの2条件が別々の `EXISTS` に入る。次の会員 `M1` で、結果が基準と食い違う。

| レンタル | 返却日 | DVD の点数 |
| --- | --- | --- |
| `R1` | あり（返却済み） | 0 |
| `R2` | なし（未返却） | 3 |

`M1` には、1円以上の支払いが1件ある。1件で「返却済み」と「DVD が3点以上」を両方満たすレンタルは無い。

| 条件 | 基準（`LEFT JOIN`） | 組に分けない場合 | 組に分ける場合（採用） |
| --- | --- | --- | --- |
| `and[返却済み, DVD>=3]` | 選ばれない | 選ばれない（分岐1で1つの `EXISTS`） | 選ばれない |
| `and[返却済み, DVD>=3, 支払い>=1]` | 選ばれない | **選ばれる**（`R1` と `R2` が別々の `EXISTS` を満たす） | 選ばれない |

組に分けない場合は、支払いの条件を足しただけで、レンタルの2条件の意味が変わる。この食い違いは実装レビューで見つかり、規則を直した。経緯と検証の数値は [T57](../wayfinder/tickets/T57-resolver-planner-boundary-and-exists-rule.md) にある。

組に入れる兄弟は「展開先が `h` と『なし』だけ」の子に限る。この条件には、2つの理由がある。

- **「なし」の展開先を持つ子を入れてよい理由。** 兄弟が `h` の行を必須にしているので、`h` の行が0件の会員は、どちらの形でも偽になる。そのため、基底側の列を `h` の `EXISTS` の中に入れても、結果は変わらない。分岐3で会員が落ちた問題は、ここでは起きない。
- **別の展開先 `k` に進む子を入れない理由。** `h` の `EXISTS` の中に `k` の `EXISTS` を置くと、`k` の `EXISTS` は2段外の会員に相関する必要がある。今の renderer は、その形を描けない（[同じ行で判定できない3つの形](#同じ行で判定できない3つの形)の形 A）。

次の例は、基底側の列を含む `or` が、必須の展開先の組に入る場合である。golden G39 である。

```yaml
where:
  kind: and
  nodes:
  - {kind: predicate, field: fact_rental_progress.RETURN_DATE, op: is_not_null}
  - kind: or
    nodes:
    - {kind: predicate, field: fact_rental_progress.DVD_BLURAY_ITEMS, op: gte, value: 3}
    - {kind: predicate, field: AGE_GROUP, op: eq, value: 40代}
```

```
place(and, exists_level=0): 展開先=(rental_to_member:to_many, None)
  組: rental_to_member:to_manyの組(2件)
  place(and, exists_level=1): 展開先=(None)
    place(RETURN_DATE is_not_null, exists_level=1): 展開先=(None)
      登録後の scopes = [[], []]
    place(or, exists_level=1): 展開先=(None)
      place(DVD_BLURAY_ITEMS >= 3, exists_level=1): 展開先=(None)
        登録後の scopes = [[], []]
      place(AGE_GROUP = '40代', exists_level=1): 展開先=(None)
        登録後の scopes = [[], []]
```

```sql
WITH "s_attr_5b9d4e83" AS (
  SELECT
    "p"."MEMBER_ID"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    EXISTS(
      SELECT
        1
      FROM "warehouse"."fact_rental_progress" AS "fact_rental_progress_72159461"
      WHERE
        "fact_rental_progress_72159461"."MEMBER_ID" = "p"."MEMBER_ID"
        AND NOT "fact_rental_progress_72159461"."RETURN_DATE" IS NULL
        AND (
          "fact_rental_progress_72159461"."DVD_BLURAY_ITEMS" >= 3
          OR "p"."AGE_GROUP" = '40代'
        )
    )
)
SELECT
  "s_attr_5b9d4e83"."MEMBER_ID"
FROM "s_attr_5b9d4e83"
```

1つ目の条件が、レンタルの行を必須にする。そのため `or` も同じ組に入り、`and` 全体が1つの `EXISTS` に入る。`or` の中の `AGE_GROUP` は、`EXISTS` の中から外側の `"p"` を参照する。「返却済み」と「DVD が3点以上」は、同じレンタルで判定される。

G38〜G40 の期待 SQL は、多側へのホップを `LEFT JOIN` で描いた SQL と同じ会員を返すことを、DuckDB で確かめてから保存した。

### 同じ行で判定できない3つの形

分岐4を入れても、次の3つの形の `and` は、同じ行で判定されない。各 `EXISTS` が、別々の行で成り立ってよい。この3つは `sql-generation.md` の「同じ行にならない式の形」に列挙してある。

| 形 | 例 | 別々の行になる条件 |
| --- | --- | --- |
| A. `and` の兄弟が、必須の展開先とは別の多側へのホップを `or` の中に含む | `and[返却済み, or[DVD>=3, 支払い>=1]]` | `DVD>=3` は、返却済みのレンタルと別のレンタルでもよい |
| B. `and` のどの子も、必須の展開先を持たない | `and[or[返却済み, 支払い>=1], or[DVD>=3, 40代]]` | 返却済みと `DVD>=3` は、別のレンタルでもよい |
| C. 必須の展開先の中で、さらに必須の展開先を持つ子がいない | `and[or[返却済み, 明細のタイトルが T1], or[返却済み, 明細のレンタル日あり]]` | 2つの明細の条件は、別の明細でもよい |

形 A の例を動かすと、次の境界になる（golden ではない）。

```
place(and, exists_level=0): 展開先=(rental_to_member:to_many, payments_to_member:to_many)
  組: rental_to_member:to_manyの組(1件) / Noneの組(1件)
  place(RETURN_DATE is_not_null, exists_level=0): 展開先=(rental_to_member:to_many)
    place(RETURN_DATE is_not_null, exists_level=1): 展開先=(None)
      登録後の scopes = [[], []]
  place(or, exists_level=0): 展開先=(rental_to_member:to_many, payments_to_member:to_many)
    place(DVD_BLURAY_ITEMS >= 3, exists_level=0): 展開先=(rental_to_member:to_many)
      place(DVD_BLURAY_ITEMS >= 3, exists_level=1): 展開先=(None)
        登録後の scopes = [[], []]
    place(AMOUNT >= 1, exists_level=0): 展開先=(payments_to_member:to_many)
      place(AMOUNT >= 1, exists_level=1): 展開先=(None)
        登録後の scopes = [[], []]
```

```sql
WITH "s_attr_626b061b" AS (
  SELECT
    "p"."MEMBER_ID"
  FROM "warehouse"."dim_members" AS "p"
  WHERE
    EXISTS(
      SELECT
        1
      FROM "warehouse"."fact_rental_progress" AS "fact_rental_progress_72159461"
      WHERE
        "fact_rental_progress_72159461"."MEMBER_ID" = "p"."MEMBER_ID"
        AND NOT "fact_rental_progress_72159461"."RETURN_DATE" IS NULL
    )
    AND (
      EXISTS(
        SELECT
          1
        FROM "warehouse"."fact_rental_progress" AS "fact_rental_progress_72159461"
        WHERE
          "fact_rental_progress_72159461"."MEMBER_ID" = "p"."MEMBER_ID"
          AND "fact_rental_progress_72159461"."DVD_BLURAY_ITEMS" >= 3
      )
      OR EXISTS(
        SELECT
          1
        FROM "warehouse"."fact_payments" AS "fact_payments_9424a3f4"
        WHERE
          "fact_payments_9424a3f4"."MEMBER_ID" = "p"."MEMBER_ID"
          AND "fact_payments_9424a3f4"."AMOUNT" >= 1
      )
    )
)
SELECT
  "s_attr_626b061b"."MEMBER_ID"
FROM "s_attr_626b061b"
```

`or` の展開先は、レンタルと支払いの2つである。「展開先が `h` と『なし』だけ」に当たらないので、`or` はレンタルの組に入らない。返却済みの条件と `DVD>=3` の条件が、別々のレンタルの `EXISTS` に入る。

基準に合う形は、次のとおりである。支払いの `EXISTS` が、レンタルの `EXISTS` の中に入る。この SQL は手で書いた要点だけで、データで基準との一致は確かめていない。

```sql
EXISTS (SELECT 1 FROM レンタル r
        WHERE r.会員 = m.会員
          AND 返却日あり
          AND (DVD点数 >= 3
               OR EXISTS (SELECT 1 FROM 支払い y WHERE y.会員 = m.会員 AND 金額 >= 1)))
```

今の planner と renderer は、この形を作れない。理由は2つある。

| 箇所 | 今の動き | 基準の形に要るもの |
| --- | --- | --- |
| `renderer._render_exists` | 多側へのホップの出発側が、直前の外側のスコープの起点であることを表明する（`hop.source == outer.root`） | 支払いの `EXISTS` を、直前のレンタルではなく、2段外の会員に相関させる |
| `renderer._reference_column` と `_Placer._register_to_one_hops` | 列の別名を、先頭の多側へのホップの本数 `n` で `scopes[n]` から引く。スコープは EXISTS の段の順に並ぶ | EXISTS の段ではなく、展開の並びでスコープを引く |

形 B を直すには、`or` を分配して、項の `or` にする必要がある。`and[or[返却済み, 支払い], or[DVD>=3, 40代]]` は4つの項になる。項の数は、式が大きくなると増える。

形 C は、段0では両方の子がレンタルを必須にする。しかし段1では、どの子も明細を必須にしない。形 B と同じ問題が、1段内側で起きる。

どの形を直すか、または仕様の基準を弱めたまま残すかは、別の判断である。選択肢と検証の数値は [T57](../wayfinder/tickets/T57-resolver-planner-boundary-and-exists-rule.md) にある。

### 多側へのホップが2本続くとき（G36）

展開の並びに多側へのホップが2本以上あると、`EXISTS` は入れ子になる。EXISTS の段が1つ進むたびに、`_atom_expansion` は同じ展開の並びの次の多側へのホップを返す。

「メディアに破損イベントがあるレンタルを3件以上した会員」を例にする。golden G36 である。

```yaml
kind: aggregate_subsegment
dataset: fact_rental_progress
having: {kind: metric, name: rental_count, op: gte, value: 3}
where: {kind: predicate, field: fact_rental_line_events.EVENT_TYPE, op: eq, value: DAMAGED}
```

`where` の起点は `fact_rental_progress` である。`EVENT_TYPE` の経路は `[lines_to_progress:to_many, events_to_line:to_many]` で、多側へのホップが2本ある。

```
place(EVENT_TYPE = 'DAMAGED', exists_level=0): 展開先=(lines_to_progress:to_many)
  place(EVENT_TYPE = 'DAMAGED', exists_level=1): 展開先=(events_to_line:to_many)
    place(EVENT_TYPE = 'DAMAGED', exists_level=2): 展開先=(None)
      登録後の scopes = [[], [], []]
```

`_Placer.scopes` は、次のように変わる。

1. 最初の `scopes` は `[[]]` である。段0のスコープだけがある
2. 段0で `_wrap` が `EXISTS` で包むとき、`scopes.append([])` する。`scopes` は `[[], []]` になる
3. 段1でもう一度 `append` する。`scopes` は `[[], [], []]` になる
4. 段2で展開先が「なし」になり、一側へのホップを登録する。この例では登録するホップが無い
5. `_wrap` から戻るときに `pop` する。取り出した一側へのホップで、その `ExistsNode` の `FromScope` を作る

```
ExistsNode（lines_to_progress:to_many、fact_rental_progress → fact_rental_lines）
  スコープ: 起点=fact_rental_lines、一側へのホップ=なし
  └─ ExistsNode（events_to_line:to_many、fact_rental_lines → fact_rental_line_events）
       スコープ: 起点=fact_rental_line_events、一側へのホップ=なし
       └─ EVENT_TYPE = 'DAMAGED'
```

```sql
WITH "s_agg_00d8e10f" AS (
  SELECT
    "p"."MEMBER_ID"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "s_agg_00d8e10f_main"."MEMBER_ID" AS "key_MEMBER_ID",
      COUNT("s_agg_00d8e10f_main"."RENTAL_ID") AS "count_RENTAL_ID"
    FROM "warehouse"."fact_rental_progress" AS "s_agg_00d8e10f_main"
    WHERE
      EXISTS(
        SELECT
          1
        FROM "warehouse"."fact_rental_lines" AS "fact_rental_lines_90d644da"
        WHERE
          "fact_rental_lines_90d644da"."RENTAL_ID" = "s_agg_00d8e10f_main"."RENTAL_ID"
          AND EXISTS(
            SELECT
              1
            FROM "warehouse"."fact_rental_line_events" AS "fact_rental_line_events_3489d0f1"
            WHERE
              "fact_rental_line_events_3489d0f1"."LINE_ID" = "fact_rental_lines_90d644da"."LINE_ID"
              AND "fact_rental_line_events_3489d0f1"."EVENT_TYPE" = 'DAMAGED'
          )
      )
    GROUP BY
      "s_agg_00d8e10f_main"."MEMBER_ID"
  ) AS "a_00d8e10f"
    ON "p"."MEMBER_ID" = "a_00d8e10f"."key_MEMBER_ID"
  WHERE
    COALESCE("a_00d8e10f"."count_RENTAL_ID", 0) >= 3
)
SELECT
  "s_agg_00d8e10f"."MEMBER_ID"
FROM "s_agg_00d8e10f"
```

- 内側の `SELECT ... GROUP BY` が、会員ごとのレンタル件数を数える。数えるのは、破損イベントを持つレンタルだけである
- 内側の `EXISTS` の相関条件は、1段外の `EXISTS` の起点（`fact_rental_lines_90d644da`）を参照する
- レンタルが無い会員は、`LEFT JOIN` で件数が NULL になる。`COALESCE(..., 0)` が0に直す

レンタルの `COUNT` が明細の数で増えないのは、明細を `EXISTS` で描くからである。明細を `JOIN` すると、レンタル1件が明細の本数だけ数えられる。

### 一側へのホップを登録するスコープ

分岐2に入った原子の一側へのホップは、`_register_to_one_hops` がスコープに登録する。登録先は、今いる段のスコープとは限らない。列ごとに、`scopes[その列の先頭の多側へのホップの本数]` に登録する。

次の述語は、レンタルのタイトルと、会員の都道府県名を比べる（golden ではない）。

```yaml
where:
  kind: predicate
  field: fact_rental_progress.TITLE
  op: eq
  value: {kind: field, name: dim_prefecture.PREFECTURE_NAME}
```

```
place(TITLE = PREFECTURE_NAME, exists_level=0): 展開先=(rental_to_member:to_many)
  place(TITLE = PREFECTURE_NAME, exists_level=1): 展開先=(None)
    登録後の scopes = [['members_to_prefecture:to_one'], []]
```

| 名指す列 | 先頭の多側へのホップ | 一側へのホップ | 登録先 |
| --- | --- | --- | --- |
| `fact_rental_progress.TITLE` | 1本 | なし | スコープ1（`EXISTS` の中） |
| `dim_prefecture.PREFECTURE_NAME` | 0本 | `members_to_prefecture` | **スコープ0（`EXISTS` の外）** |

原子は段1で分岐2に入る。それでも、`PREFECTURE_NAME` の一側へのホップは、段0のスコープに入る。

```sql
WITH "s_attr_ad9b6a09" AS (
  SELECT
    "p"."MEMBER_ID"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN "warehouse"."dim_prefecture" AS "dim_prefecture_4ba88a14"
    ON "p"."PREFECTURE_ID" = "dim_prefecture_4ba88a14"."PREFECTURE_ID"
  WHERE
    EXISTS(
      SELECT
        1
      FROM "warehouse"."fact_rental_progress" AS "fact_rental_progress_72159461"
      WHERE
        "fact_rental_progress_72159461"."MEMBER_ID" = "p"."MEMBER_ID"
        AND "fact_rental_progress_72159461"."TITLE" = "dim_prefecture_4ba88a14"."PREFECTURE_NAME"
    )
)
SELECT
  "s_attr_ad9b6a09"."MEMBER_ID"
FROM "s_attr_ad9b6a09"
```

`dim_prefecture` の `LEFT JOIN` は、外側の `FROM` に付く。`EXISTS` の中からは、外側の別名 `dim_prefecture_4ba88a14` を参照する。

**外すと何が起きるか。** 今いる段に登録すると、`members_to_prefecture` が `EXISTS` の中のスコープに入る。このスコープの起点はレンタルである。`members_to_prefecture` の出発側の会員は、このスコープに無い。そのため段階4の `ScopeAliases` は、`LEFT JOIN` の別名を作れずに止まる。登録先と別名を引く先は、どちらも `scopes[n]` で、対になっている（[列の別名を scopes\[n\] で引く](#列の別名を-scopesn-で引く)）。

反対向きの例は、`tests/test_exists_boundaries.py` の `test_to_one_inside_exists_goes_to_inner_scope` にある。`EXISTS` の中で一側へ辿る列は、内側のスコープに入る。

### 集約サブセグメントのスコープ

集約サブセグメントでは、`_plan_aggregate_subsegment` が事前集約の `FROM` のスコープを作る。一側へのホップは、次の3つの出どころから、この順に集める。到達先がすでにあるホップは、`FromScope.of` が捨てる。

| 順 | 出どころ |
| --- | --- |
| 1 | キー解決の経路から、最後のホップを除いたもの（`key.join_hops`） |
| 2 | `where` の境界の外側に残った一側へのホップ |
| 3 | `having` が参照する列の一側へのホップ（メトリック式の列、またはエスケープハッチのタグ） |

次の例は「会員ランクが GOLD の会員のうち、レンタル明細の価格合計が3000以上の会員」である（golden ではない）。メトリック `rental_line_price_total` の式は `SUM(dim_titles_history.RENTAL_PRICE)` である。

```yaml
kind: aggregate_subsegment
dataset: fact_rental_lines
where: {kind: predicate, field: dim_members.MEMBERSHIP_TIER, op: eq, value: GOLD}
having: {kind: metric, name: rental_line_price_total, op: gte, value: 3000}
```

| 出どころ | この例での値 |
| --- | --- |
| 1. キー解決 | `key.path` は `[lines_to_progress:to_one, rental_to_member:to_one]`。最後を除いて `lines_to_progress:to_one` |
| 2. `where` | `MEMBERSHIP_TIER` の経路の `lines_to_progress:to_one`、`rental_to_member:to_one` |
| 3. `having` | `RENTAL_PRICE` の経路の `lines_to_title_history:to_one` |

2の `lines_to_progress` は、1と到達先が同じなので捨てる。結果は `lines_to_progress`、`rental_to_member`、`lines_to_title_history` の3つである。

```
AggregateSubsegmentNode（dataset=fact_rental_lines）
  スコープ: 起点=fact_rental_lines
           一側へのホップ=[lines_to_progress:to_one, rental_to_member:to_one, lines_to_title_history:to_one]
  key_join_hops=[lines_to_progress:to_one]、key_column=MEMBER_ID
  where: MEMBERSHIP_TIER = 'GOLD'
  having: メトリック rental_line_price_total
```

```sql
WITH "s_agg_68050d7f" AS (
  SELECT
    "p"."MEMBER_ID"
  FROM "warehouse"."dim_members" AS "p"
  LEFT JOIN (
    SELECT
      "fact_rental_progress_f8f87a25"."MEMBER_ID" AS "key_MEMBER_ID",
      SUM("dim_titles_history_6248b745"."RENTAL_PRICE") AS "sum_RENTAL_PRICE"
    FROM "warehouse"."fact_rental_lines" AS "s_agg_68050d7f_main"
    LEFT JOIN "warehouse"."fact_rental_progress" AS "fact_rental_progress_f8f87a25"
      ON "s_agg_68050d7f_main"."RENTAL_ID" = "fact_rental_progress_f8f87a25"."RENTAL_ID"
    LEFT JOIN "warehouse"."dim_members" AS "dim_members_24576931"
      ON "fact_rental_progress_f8f87a25"."MEMBER_ID" = "dim_members_24576931"."MEMBER_ID"
    LEFT JOIN "warehouse"."dim_titles_history" AS "dim_titles_history_6248b745"
      ON "s_agg_68050d7f_main"."TITLE_ID" = "dim_titles_history_6248b745"."TITLE_ID"
      AND "s_agg_68050d7f_main"."RENTAL_DATE" >= "dim_titles_history_6248b745"."VALID_FROM"
      AND "s_agg_68050d7f_main"."RENTAL_DATE" < "dim_titles_history_6248b745"."VALID_TO"
    WHERE
      "dim_members_24576931"."MEMBERSHIP_TIER" = 'GOLD'
    GROUP BY
      "fact_rental_progress_f8f87a25"."MEMBER_ID"
  ) AS "a_68050d7f"
    ON "p"."MEMBER_ID" = "a_68050d7f"."key_MEMBER_ID"
  WHERE
    COALESCE("a_68050d7f"."sum_RENTAL_PRICE", 0) >= 3000
)
SELECT
  "s_agg_68050d7f"."MEMBER_ID"
FROM "s_agg_68050d7f"
```

キー解決の最後のホップ `rental_to_member` は、キーのためには `JOIN` にしない。事前集約は、このホップの出発側（`fact_rental_progress`）の列 `MEMBER_ID` で `GROUP BY` する。この例で `dim_members` の `JOIN` が入るのは、`where` が `dim_members.MEMBERSHIP_TIER` を参照するからである。

並べる順を論理プランで決めるのは、`LEFT JOIN` の並び順が golden と一致させるうえで間違えやすい部分だからである。論理プランで決めれば、ハッシュ値を見ずにテストできる（`why-this-structure.md` の「論理プランに何を持たせるか」）。一側へのホップを「キー解決 → `where` → `having`」の順に並べることは、仕様に書かれていない。`_plan_aggregate_subsegment` の docstring とコードが決めている。この順を選んだ理由は、どの文書にも書かれていない。

1つのスコープの一側へのホップは、到達先1つにつき1本である。この決まりは、`sql-generation.md` の「多段キー解決とJOINの共有」が定めている。キー解決・属性到達・メトリック列供給で同じ到達先が要るときも、`JOIN` は1本を共有する（[T4](../wayfinder/tickets/T4-metric-namespace-and-join.md) の決定3）。共有にした理由は、どの文書にも書かれていない。描画で付けるテーブルの別名も、到達先のデータセット1つにつき1つである。

---

## 段階4: 描画

`render_sql` は、論理プランの木を辿って SQL を組み立てる。SQL は sqlglot の AST で組み、最後に文字列にする。

| 論理プランの部分 | 描画での扱い |
| --- | --- |
| `FromScope` | `ScopeAliases` を1つ作る。一側へのホップごとに別名を決め、`to_one_hops` の順に `LEFT JOIN` を出す |
| `ExistsNode` | `_render_exists` が `SELECT 1 FROM <到達先> [一側への LEFT JOIN] WHERE <相関条件> AND <本体>` を作る |
| `_render_predicate` の引数 `scopes` | EXISTS の段の順に並べた `ScopeAliases`。先頭がサブセグメント直下、末尾が今いる `EXISTS` |
| `PredicateAtom` の列 | `_reference_column` が `scopes[n]` の別名で修飾する。`n` は列の先頭の多側へのホップの本数 |
| `SetOperationNode` | 子の CTE を、書かれた順に `UNION` / `INTERSECT` / `EXCEPT` で結ぶ |

### 識別子は描画で決める

CTE 名・別名・列名は、描画の段階で初めて決まる。論理プランは名前を持たない。

| 識別子 | 決め方 | G28 での値 |
| --- | --- | --- |
| サブセグメントの CTE 名 | `s_attr_` または `s_agg_` に、`hash_input` の sha256 の先頭8桁を付ける | `s_attr_69ac6394` |
| population の別名 | `p` に固定 | `p` |
| 一側へのホップや多側へのホップで届いたテーブルの別名 | `<物理テーブル名>_<hash8>`。ハッシュの入力は、前のホップの別名・関係の `on` を正規化した文字列・到達先の物理テーブル名をつないだもの | `dim_prefecture_4ba88a14` |

テーブルの別名は、前のホップの別名を入力に含む。そのため、同じ物理テーブルでも、辿った経路が違えば別名が変わる。自己参照する関係を2回辿る例は、`sql-generation.md` の「識別子」にある。

名前を描画で決めるのは、論理プランのテストがハッシュ値に依存しないようにするためである。論理プランのテストは構造だけを見ればよく、命名規則を変えても壊れない。もう1つの理由は、CTE の重複排除を名前で行うことである。名前を決める場所と CTE を定義する場所が同じなら、重複排除の漏れが起きにくい。比べた別案は、`why-this-structure.md` の「識別子をいつ決めるか」にある。

### 列の別名を scopes\[n\] で引く

`_reference_column` は、列の先頭の多側へのホップの本数 `n` を数え、`scopes[n]` の `ScopeAliases` を使う。そこから残りの一側へのホップを辿り、着いたデータセットの別名で列を修飾する。

[一側へのホップを登録するスコープ](#一側へのホップを登録するスコープ)の例では、次のようになる。

| 列 | `n` | 引く `ScopeAliases` | 別名 |
| --- | --- | --- | --- |
| `fact_rental_progress.TITLE` | 1 | `scopes[1]`（`EXISTS` の中） | `fact_rental_progress_72159461` |
| `dim_prefecture.PREFECTURE_NAME` | 0 | `scopes[0]`（外側） | `dim_prefecture_4ba88a14` |

段階3の `_register_to_one_hops` も、一側へのホップを `scopes[n]` に登録した。登録する側と引く側が同じ規則なので、引く先には必ず別名がある。片方だけを変えると、描画が別名を引けずに止まる。

この規則は、スコープを EXISTS の段の順に並べることを前提にしている。[同じ行で判定できない3つの形](#同じ行で判定できない3つの形)の形 A を直すには、この前提を変える必要がある。

### 多側へのホップは EXISTS でしか描かない

多側へのホップを描くコードパスは、`_render_exists` だけである。多側へのホップを素の `JOIN` で描く関数は、意図的に作っていない。

**外すと何が起きるか。** 生成した SQL が重複行を返さないことは、静的には確かめられない。結合が行を増やすかどうかは、データに依存する。pickset は SQL を実行しないので、データを見られない。そのため、誤った形を後で見つけるのではなく、最初から作れないようにしている（`why-this-structure.md` の「重複なし集合をどう守るか」）。

一側への `LEFT JOIN` が結合相手を1行に定めない場合（有効期間が重なった履歴表など）は、重複行が出うる。この場合の結果は、`sql-generation.md` の「一側へのホップ」が関係の宣言側の責任と定めている。

### 相関条件と ON 条件の向き

相関条件と `LEFT JOIN` の `ON` 条件は、辿る向きに関わらず、関係の `from` 側を左、`to` 側を右に置く。`_render_exists` は、多側へのホップの出発側が関係の `from` 側か `to` 側かを見て、外側と内側の別名を入れ替える。

G28 の相関条件は `"fact_rental_progress_72159461"."MEMBER_ID" = "p"."MEMBER_ID"` である。関係 `rental_to_member` の `from` は `fact_rental_progress` なので、多側へ辿っても、レンタルの別名が左に来る。

---

## 関数の一覧

関数を読むときは、右端の例の出力を並べて見る。読む順番は、`place_exists_boundaries`、`_Placer.place`、`_subtree_expansions` と `_atom_expansion`、`_group_by_required_expansion`、`_register_to_one_hops` の順を勧める。`_to_unplaced` は独立していて、最後でよい。

| 段階 | 関数 | 入力 | 出力 | 例 |
| --- | --- | --- | --- | --- |
| 1 | `parse_segment` | セグメント仕様の dict | `SegmentSpec` | G28、検査18 |
| 1 | `subsegment_hash_input` | サブセグメントの dict | `hash_input` の文字列 | `AGE_GROUP` と `dim_members.AGE_GROUP` |
| 2 | `resolve_segment` | `SegmentSpec`、`SemanticModel`、`ReachGraph` | `ResolvedSegment` | G28、検査7・14・15 |
| 2 | `_Resolver._resolve_field_reference` | 参照トークン、起点 | `FieldReference`（検査15を当てる） | G28、検査15 |
| 2 | `_Resolver._longest_expansion_chain` | 述語の参照 | 展開の並び（検査14を当てる） | 検査14 |
| 2 | `_Resolver._resolve_key` | 集約サブセグメント | `KeyResolution`（検査7を当てる） | 検査7、集約のスコープ |
| 3 | `plan_segment` | `ResolvedSegment` | `LogicalPlan` | G28 |
| 3 | `_plan_aggregate_subsegment` | 解決済みの集約サブセグメント | `AggregateSubsegmentNode` | G36、集約のスコープ |
| 3 | `place_exists_boundaries` | 解決済みの述語式、起点 | 境界を置いた述語と、外側の `FromScope` | すべて |
| 3 | `_to_unplaced` | 解決済みの述語式、否定の有無 | `negated` を持つ原子と `_UnplacedBoolean` の木 | NNF |
| 3 | `_atom_expansion` | 原子、EXISTS の段 | その段の展開先 | G28、G36 |
| 3 | `_subtree_expansions` | 部分木、EXISTS の段 | 重複を除いた展開先の一覧 | すべて |
| 3 | `_flatten_and` | `and` の子 | 入れ子の `and` を平らにした子の並び | 分岐4 |
| 3 | `_group_by_required_expansion` | `and` の子、EXISTS の段 | 必須の展開先ごとの組 | G38、G39、形 A |
| 3 | `_Placer.place` | 部分木、EXISTS の段 | 境界を置いた `PredicateNode` | すべて |
| 3 | `_Placer._wrap` | 多側へのホップ、部分木、EXISTS の段 | その多側へのホップの `ExistsNode` | 分岐1、G36 |
| 3 | `_Placer._register_to_one_hops` | 原子 | なし（`scopes` を更新する） | 一側へのホップを登録するスコープ |
| 3 | `FromScope.of` | 起点、一側へのホップの組 | 到達先の重複を除いた `FromScope` | 集約のスコープ |
| 4 | `render_sql` | `LogicalPlan`、`SemanticModel` | SQL の文字列 | すべて |
| 4 | `ScopeAliases` | `FromScope`、起点の別名 | 別名の表と `LEFT JOIN` の並び | 一側へのホップを登録するスコープ |
| 4 | `_render_exists` | `ExistsNode`、`scopes` | `EXISTS` の式 | G36、形 A |
| 4 | `_reference_column` | 参照、`scopes` | 別名で修飾した列 | 列の別名を scopes[n] で引く |
