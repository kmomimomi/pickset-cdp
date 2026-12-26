# P2 論理プランのデータ構造の先行事例

- チケット: [P2 論理プランのデータ構造の先行事例を調べる](../tickets/P2-logical-plan-prior-art.md)
- 調査日: 2026-10-08
- 一次情報のみを根拠とし、推測は「推測」と明記する（R1 の方針を踏襲）。

## 要約

- ノード種別の区別方法は、調査した4者で2つの設計に分かれる。sqlglot・Calcite・MetricFlowは**クラス階層（継承）＋isinstance/Visitorによる識別**、Malloyは**判別可能なユニオン（`type`フィールドを持つプレーンデータ）**である。Malloyは`CONTEXT.md`に「IRはシリアライズ可能なプレーンデータであり、クラスインスタンスではない」と明記しており、意図的な設計判断である。
- **不変条件の保証強度は、4者とも「意味的な制約」に関しては一様に弱い。** 「このノードは重複のないキー集合を表す」のような制約を型システムで縛っている例は1つも見つからなかった。保証の形は次の3層に分かれる。(1) 構造的な必須項目（行の型・必須引数）は型やdataclass生成時に保証されることがある、(2) JOINキーの存在のような狭い構造的制約は実行時アサーションで保証されることがある（Calcite・MetricFlow）、(3) キーの一意性・列の起源のような意味的制約は、保証ではなくベストエフォートの推定機構（Calciteの`RelMetadataQuery`、MetricFlowの`aggregated_to_elements`）か、ドキュメントの散文（Malloy）に留まる。sqlglotは構造的な必須引数チェックさえ、パーサー経由で構築した場合にしか効かない（直接コンストラクタを呼ぶ経路は素通りする）。
- 論理プランと物理プランの分離方法も2系統に分かれる。**(a) 同じ型のまま区別する**方式（Calciteの`Convention`トレイト、sqlglotのoptimizerによる`exp.Expression`へのin-place破壊的変換）と、**(b) 継承関係のない別クラス階層として分離し、明示的なコンバータで変換する**方式（MetricFlowの`DataflowPlanNode`→`SqlPlanNode`、sqlglotの`planner.Step`）。Malloyは物理プランに相当する独立データ構造を持たず、IRから直接SQL文字列を組み立てる。
- **本ツールが実装に採用予定のsqlglot自身は、SQL生成の文脈では(a)の立場を取っている。** optimizerの各ルール（`qualify`・`normalize_identifiers`・`annotate_types`等）はすべて`exp.Expression`木を直接書き換え、最適化前後で型は変わらない。sqlglotにも`planner.Step`という別クラス階層は存在するが、これは参照実行エンジン（`executor`）向けであり、SQL文字列を組み立てる経路（本ツールが使う経路）には関与しない。sqlglot自身は`Step`DAGをログ上で"Logical Plan"と呼んでおり、本チケットの用語法（論理プラン＝木の形が固まった段階、物理プラン＝識別子確定後の描画直前の形）とは対応しない。
- MetricFlowは「論理プラン／物理プランを別データ構造として分離し、明示的なVisitorで変換する」という、このチケットが調べたい構造に最も近い先行事例である。`DataflowPlanNode`（論理）→`SqlPlanNode`（物理）への変換は`DataflowToSqlPlanConverter`が`DataflowPlanNodeVisitor`を実装することで行われる。

---

## 調査対象ごとの詳細

### 1. sqlglot の `exp` ノード階層

調査対象: github.com/tobymao/sqlglot の `main` ブランチ（2026-10-08時点）。

**前提確認（重要）**: 現在の`main`では`sqlglot/expressions.py`は単一ファイルではなく`sqlglot/expressions/`パッケージに分割されている（`core.py`, `query.py`, `dml.py`, `ddl.py`, `aggregate.py`, `builders.py`, `functions.py`等）。導入予定バージョンでこの前提を再確認する必要がある。

#### 観点1: ノードの種類をどう区別しているか

Pythonの**多重継承クラス階層＋`isinstance`判定**で区別する。種別タグやenumは使わない。

クラス階層の骨格（`sqlglot/expressions/core.py`）:

```
Expr (L52)                      ... 全ノードの基底。args, arg_types, parent, key を持つ
├── Expression (L824)           ... 具象ノードの基底（copy, replace, set などの操作を実装）
├── Condition(Expr) (L1575)     ... 値を返す式全般（@trait）
│   ├── Predicate(Condition) (L1580)   ... 真偽値に評価される式（@trait）
│   │   └── SubqueryPredicate(Predicate) (L1611)  ... ALL/ANY等
│   ├── Binary(Condition) (L1624)      ... 二項演算の基底（@trait）
│   │   └── Connector(Binary) (L1637) ... AND/OR（@trait）
│   └── Func(Condition) (L1642)        ... 関数呼び出し全般（@trait）
│       └── AggFunc(Func) (L1697)      ... 集約関数（@trait）
```

- 集合演算: `SetOperation(Expression, Query)`（query.py L1062）を基底に`Union`/`Except`/`Intersect`（L1130-1138）が多重継承。
- フィルタ: `Where(Expression)`（query.py L1928）が`Select`の`args["where"]`に格納される。述語そのものは`Predicate`系クラス（`EQ`, `GT`, `Like`, `In`, `Between`等、core.py L2157〜）。
- 集約: `Group(Expression)`（query.py L625）＋`Cube`/`Rollup`/`GroupingSets`（L636-644）。集約関数は`AggFunc`を継承（`Count`は`aggregate.py` L104で`class Count(Expression, AggFunc)`）。
- JOIN: `Join(Expression)`という単一クラス（query.py L675）。INNER/LEFT/CROSS等はクラスを分けず、`side`/`kind`という文字列引数（`args`）で表現する。
- クエリ全体: `Query(Selectable)`（L114）を基底に`Select(Expression, Query)`（L1174）、`Subquery(Expression, DerivedTable, Query)`（L1713）が並ぶ。

`Condition`, `Predicate`, `Binary`, `Connector`, `Func`, `AggFunc`等には`@trait`が付く（core.py内11箇所）。`sqlglot/helper.py`（L17, L23-24）を見ると、`mypy_extensions.trait`のインポートに失敗した場合は`def trait(f): return f`というno-opにフォールバックする。sqlglotはmypycによるネイティブコンパイルを前提にしており、`@trait`は「直接インスタンス化されないミックスイン的な意味カテゴリ」という**意図の注釈**であって、通常のCPython実行時には何も強制しない。

AST合成の補助関数（`and_`, `or_`, `not_`, `condition`、core.py L2894, L2924, L2343, L2854）:

```python
def _combine(expressions, operator, dialect=None, copy=True, wrap=True, **opts):
    conditions = [condition(e, dialect=dialect, copy=copy, **opts) for e in expressions if e is not None]
    this, *rest = conditions
    if rest and wrap:
        this = _wrap(this, Connector)   # Connectorが入れ子になる場合は括弧(Paren)で包む
    for expression in rest:
        this = operator(this=this, expression=_wrap(expression, Connector) if wrap else expression)
    return this
```

`condition()`は文字列が渡された場合は`maybe_parse(..., into=Condition)`でパーサーを通す（観点2の検査を経由する）が、`Expr`インスタンスをそのまま渡した場合は検証を経由しない。

#### 観点2: 不変条件をどう表現・保証しているか

**型システムによる静的な保証はない。実行時の検査（`error_messages`/`validate_expression`）はあるが、パーサー経由で構築した場合に限られる。** Pythonコードで直接コンストラクタを呼んでASTを組み立てる経路（optimizerや本ツールが論理プランを合成する場面）は、この検査を素通りできる。

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| ノード生成時に必須引数・型は強制されない | `expressions/core.py` L115-127 (`Expr.__init__`) | **未検査。** `__init__`は受け取った引数をそのまま格納するだけで、検査を行うコード自体が無い |
| 必須引数チェックはパーサー経由構築時のみ発動 | `parser.py` L2130-2138 (`validate_expression`)、`expressions/builders.py` L995 | **未検査。** 本ツールが使う直接コンストラクタ呼び出しの経路には、この検査が適用されない |
| 未知キーの検査は`UNITTEST`フラグ時のみ | `expressions/core.py` L1307-1310 | **未検査。** `UNITTEST`フラグが立たない通常実行時には、このチェックは走らない |
| 「単一値を返す」等の意味的不変条件を縛るコードは無い | `expressions/core.py`全体をキーワード検索（該当コード無し） | 未検査（「無いことの確認」であり見落としの可能性は残る） |

根拠（`error_messages`の実装、core.py L1306-1334）:

```python
def error_messages(self, args=None):
    if UNITTEST:
        for k in self.args:
            if k not in self.arg_types:
                raise TypeError(...)   # UNITTESTフラグがオフなら実行されない
    errors = None
    for k in self.required_args:
        v = self.args.get(k)
        if v is None or (isinstance(v, list) and not v):
            ...
            errors.append(f"Required keyword: '{k}' missing for {self.__class__}")
    return errors or []
```

このメソッド自体は副作用を持たない（例外を投げず、エラー文字列のリストを返すだけ）。これを実際に呼んで例外につなげているのは`parser.py`の`validate_expression()`（L2130-2138、SQL文字列を構文木に変換する過程でのみ呼ばれる）と、`expressions/builders.py` L995（ビルダー関数経由の構築時のみ）だけである。

#### 観点3: 論理プランと物理プランを別構造として扱うか

**optimizerは`exp.Expression`木に対する破壊的（in-place）変換の連鎖として実装されている。最適化後の木は元の構文木と同じクラス階層のインスタンス。** 一方、参照実行エンジン（`executor`）向けには`planner.py`に`exp.Expr`を継承しない完全に別のクラス階層（`Plan`/`Step`/`Scan`/`Join`/`Aggregate`/`Sort`/`SetOperation`）が存在する。

optimizer側（`optimizer/optimizer.py` L58-114）:

```python
optimized = exp.maybe_parse(expression, dialect=dialect, copy=True)  # 最初に1回だけコピー
for rule in rules:
    optimized = rule(optimized, **rule_kwargs)   # 各ルールが同じ変数に代入される
return optimized
```

`RULES`（L40-55）には`qualify`, `pushdown_projections`, `normalize`, `pushdown_predicates`, `annotate_types`, `simplify`等14個の関数が並び、全ルールの型注釈は`E -> E`（`OptimizerFn`プロトコル L25-37）。専用の中間表現型は存在しない。実際の書き換え例（`optimizer/normalize_identifiers.py`）:

```python
for node in expression.walk(prune=lambda n: bool(n.meta_get("case_sensitive"))):
    if isinstance(node, exp.Identifier):
        dialect.normalize_identifier(node)   # ノードを直接書き換え（新規ノードを作らない）
return expression   # 受け取ったのと同じオブジェクトを返す
```

planner側（`sqlglot/planner.py`）は`exp.Expr`を継承しない独立クラス:

```python
class Step:
    def __init__(self) -> None:
        self.name: str | None = None
        self.dependencies: set[Step] = set()
        self.dependents: set[Step] = set()
        self.projections: Sequence[exp.Expr] = []
class Scan(Step): ...
class Join(Step): ...
class Aggregate(Step): ...
class Sort(Step): ...
class SetOperation(Step): ...
```

`Step.from_expression()`（L48-289）が`exp.Select`/`exp.SetOperation`木を読み取り、新しい`Step`のDAGを構築する（`Plan.__init__`が`expression.copy()`してから`Step.from_expression`を呼ぶため、この変換自体は非破壊的）。駆動元は`executor/__init__.py`:

```python
expression = optimize(sql, schema, leave_tables_isolated=True, dialect=dialect)  # exp.Expression のまま最適化
plan = Plan(expression)                                                          # Step DAG へ変換
logger.debug("Logical Plan: %s", plan)
```

sqlglot自身がこの`Plan`/`Step`をログ上で**"Logical Plan"**と呼んでいる点に注意（`executor/__init__.py` L83）。この用語法は、本チケットが前提とする「論理プラン／物理プラン」の区別と一致しない。sqlglotにおける区分は実質2段階である。

1. `exp.Expression`（構文木。パース直後も`optimize()`適用後も同じ型）
2. `planner.Step` DAG（`executor`が実行するための計画。sqlglot用語では"Logical Plan"と呼ばれるが、実行順序・スキャン/結合/集約の操作分解まで含む、物理実行計画に近い性質を持つ）

**本ツールが実際に使う経路はSQL文字列の生成であり、`executor`は使わない。** つまり本ツールが直接利用するsqlglotの機構（`qualify`等のoptimizer）には、最適化前後・識別子確定前後を型で区別する仕組みが無い。

要点サマリ:

- ノード種別の区別は多重継承クラス階層＋`isinstance`。`@trait`はmypycコンパイル時のみ意味を持ち、通常実行時はno-op。
- 不変条件（必須引数）は`arg_types`という宣言的辞書で表現されるが、強制はパーサー経由構築時のみ。直接コンストラクタ呼び出し（本ツールの論理プラン合成はこれに該当）には適用されない。
- optimizerは`exp.Expression`木へのin-place破壊的変換の連鎖。最適化前後で型は変わらない。
- `planner.Step`という別クラス階層は存在するが、SQL生成の経路（本ツールが使う経路）には関与しない。

---

### 2. Apache Calcite の `RelNode`

#### 観点1: ノードの種類をどう区別しているか

enumやタグではなく、**Javaのクラス／インターフェースそのもの**で区別する。`RelNode`は「関係演算を表す式」の基底インターフェースであり、個々の演算（Sort、Join、Project、Filter、Scan等）は名前が動詞になった具象クラスである（[RelNode Javadoc](https://calcite.apache.org/javadocAggregate/org/apache/calcite/rel/RelNode.html)）。

`Filter`を例にすると、継承は`Object → AbstractRelNode → SingleRel → Filter`（[Filter Javadoc](https://calcite.apache.org/javadocAggregate/org/apache/calcite/rel/core/Filter.html)）。`core`パッケージの`Filter`・`Aggregate`・`Join`は演算の意味だけを定めた抽象クラスで、そこから2種類のサブクラスが分岐する。

- `LogicalFilter`のような`Logical`系クラス（Conventionを持たない論理表現）
- `EnumerableFilter`のような実行方式固有クラス（特定のConventionに紐づく物理表現）

集合演算も同様で、`Union`・`Intersect`・`Minus`はそれぞれ独立したクラスとして`core`パッケージに存在し、共通の抽象基底`SetOp`を継承する（**推測**: `SetOp`自体は個別に未確認）。

`RelOptRule`（変換規則）は型そのものでノードにマッチする。`RelOptRule`は`RelOptRuleOperand`のリストを持ち、`operand()`ファクトリメソッドは「対象ノードのクラス（`Class<? extends RelNode>`）、オプションのトレイト、述語」を受け取って構成する（[RelOptRule Javadoc](https://calcite.apache.org/javadocAggregate/org/apache/calcite/plan/RelOptRule.html)）。マッチングは実行時のクラス判定（instanceof相当）であり、静的な多相ディスパッチではない。

#### 観点2: 不変条件をどう表現・保証しているか

強度が異なる複数の層がある。

| 不変条件 | 表現方法 | 出典 | 保証の強度 |
| --- | --- | --- | --- |
| すべての`RelNode`は行の型（`RelDataType`）を持つ | `getRowType()`がインターフェースの必須メソッド | [RelNode Javadoc](https://calcite.apache.org/javadocAggregate/org/apache/calcite/rel/RelNode.html) | **型システムで保証される** |
| 行の型は計算後キャッシュされる | `AbstractRelNode`の`rowType`フィールド（`@MonotonicNonNull`）と`deriveRowType()` | [AbstractRelNode Javadoc](https://calcite.apache.org/javadocAggregate/org/apache/calcite/rel/AbstractRelNode.html) | 型システムで保証される（null許容アノテーションによる静的検査） |
| 規則変換の前後で行の型が変わらない | `RelOptUtil.verifyTypeEquivalence()`が不一致時にアサーション発生 | [RelOptUtil Javadoc](https://calcite.apache.org/javadocAggregate/org/apache/calcite/plan/RelOptUtil.html) | **実行時アサーションで検査される** |
| 行の一意キー集合・列の起源・述語などの意味的メタデータ | `RelMetadataQuery`の`getUniqueKeys()`、`getColumnOrigins()`、`getPulledUpPredicates()`等。「決定できない場合はnullを返す」と明記 | [RelMetadataQuery Javadoc](https://calcite.apache.org/javadocAggregate/org/apache/calcite/rel/metadata/RelMetadataQuery.html) | **未検査。** ベストエフォートの推定値であり、正しさを保証する仕組みではない |
| `RelTraitSet`（Conventionを含む）は最適化中に変更してはならない | `getTraitSet()`のJavadocに「返り値は技術的には変更可能だが、最適化中に変更してはならない」と明記 | [AbstractRelNode Javadoc](https://calcite.apache.org/javadocAggregate/org/apache/calcite/rel/AbstractRelNode.html) | **検証しないと明記されている**（規約として書かれているのみ） |

「ノードが行の型を持つこと」自体は型システムで保証されるが、「その型が正しいか」「規則が意味を保存しているか」は実行時アサーションに依存する。一意キーや述語といった高次の意味的制約は、型でもアサーションでもなく`RelMetadataQuery`という**推定機構**を通じてのみ表現され、最適化のヒントであって不変条件としての強制力は持たない。

#### 観点3: 論理プランと物理プランを別構造として扱うか

同じ`RelNode`型のまま、**トレイト（`Convention`）を切り替えることで**論理/物理を区別する。別のクラス階層（`LogicalPlan`型と`PhysicalPlan`型を分ける）は採用していない。

`Convention`は`RelTrait`を拡張したインターフェースで、`RelTraitSet`の一部として全`RelNode`が保持する（[Convention Javadoc](https://calcite.apache.org/javadocAggregate/org/apache/calcite/plan/Convention.html)）。論理表現は`Convention.NONE`を持ち、これは「どの呼び出し規約もサポートしない。実装不可能であり、何か別のものに変換される必要がある」規約として定義され、常に無限コストを持つ。

ただし、呼び出し規約ごとに対応する`RelNode`のサブインターフェースが存在する。例えば`EnumerableRel`は`EnumerableConvention`に対応するサブインターフェースで、`PhysicalNode`（これ自体が`RelNode`を拡張）をさらに拡張し、`implement()`等のメソッドを追加する（[EnumerableRel Javadoc](https://calcite.apache.org/javadocAggregate/org/apache/calcite/adapter/enumerable/EnumerableRel.html)）。つまり**基底は共通の`RelNode`型だが、Conventionに応じて追加メソッドを持つサブインターフェースが用意されている**。

論理から物理への変換は`ConverterRule`が担う。「意味を変えずに1つの呼び出し規約から別の規約へ変換する規則の抽象基底クラス」であり、`convert()`メソッドは「変換できない場合はnullを返す」（[ConverterRule Javadoc](https://calcite.apache.org/javadocAggregate/org/apache/calcite/rel/convert/ConverterRule.html)）。

最適化エンジンは2種類ある。

- `VolcanoPlanner`: コストベースのプランナー（[Javadoc](https://calcite.apache.org/javadocAggregate/org/apache/calcite/plan/volcano/VolcanoPlanner.html)）。内部では`RelSet`（同じ意味を持つ式の等価クラス）と`RelSubset`（「同じ物理特性を持つ等価クラスの部分集合」）という2段構造で、論理的に等価だが物理特性（Conventionを含む）が異なる複数の実装候補を管理する。
- `HepPlanner`: 「`RelOptPlanner`インターフェースのヒューリスティックな実装」。公式Javadocには`VolcanoPlanner`との役割分担を明記した記述は見つからず、**推測**だが、コスト計算やConvention変換のための`RelSet`/`RelSubset`機構を持たないため、主に論理レベルの書き換え（述語のプッシュダウン等）に使われ、Conventionを跨ぐ物理実装の選定は基本的に`VolcanoPlanner`が担うと考えられる。

要点サマリ:

- ノード種別の区別はenumではなくJavaクラス階層そのもの。`RelOptRule`は`Class<? extends RelNode>`によるパターンマッチで規則を適用する。
- 不変条件の保証強度は一様ではない。「行の型を持つこと」は型システムで保証されるが、「規則変換後も型が一致すること」は実行時アサーション、「一意キーや述語」は`RelMetadataQuery`による未検査の推定値にすぎない。
- 論理/物理の区別は別の型階層ではなく、`RelTraitSet`の一部である`Convention`トレイトで表現する。論理表現は`Convention.NONE`（無限コスト・実装不可）を持つ。
- 最適化は`VolcanoPlanner`（コストベース）と`HepPlanner`（ヒューリスティック）の2系統があるが、役割分担を明記した一次情報は見つからず推測にとどまる。

---

### 3. Malloy の内部表現

#### 観点1: ノードの種類をどう区別しているか

コンパイラは**2段構成**で、`src/lang/`（ソース→IR、翻訳部=translator）と`src/model/`（IR→SQL、コンパイラ）が分かれている（`packages/malloy/src/model/CONTEXT.md`に明記）。

IR自体は`packages/malloy/src/model/malloy_types.ts`に定義され、**クラス階層ではなく、`type`フィールドを持つTypeScriptの判別可能なユニオン（discriminated union）**としてノード種別を区別する。

- パイプラインの1ステージは`PipeSegment = QuerySegment | IndexSegment | RawSegment`（`malloy_types.ts:1243`）
- `QuerySegment`はさらに`type: 'reduce' | 'project' | 'partial'`で区別される（`malloy_types.ts:1267-1286`、`ReduceSegment`/`ProjectSegment`/`PartialSegment`）
- JOINは`JoinElementType = 'composite' | 'table' | 'sql_select' | 'query_source' | 'virtual' | 'array' | 'record'`という型タグを持つ`JoinBase`インターフェースで表現される（`malloy_types.ts:1089-1116`）

各種別ごとに`isReduceSegment()`、`isProjectSegment()`のような型ガード関数が併設され、TypeScriptの型narrowingで分岐する（クラスのvisitor patternではない）。

`CONTEXT.md`には「IR is plain data structures (not class instances) that are fully serializable」と明記されている。キャッシュ・ネットワーク転送・永続化を目的とした設計判断として文書化されている。

集約・フィルタの表現は、`Filtered`インターフェース（`filterList?: FilterCondition[]`、`malloy_types.ts:1213`）と`FieldDef = BasicAtomicDef | JoinFieldDef | TurtleDef`（`malloy_types.ts:1958`）の中のmeasure/dimension区別（ノード種類ではなく`FieldDef`の属性）で表現される。

IRを実際にSQLへ落とす段階では、`QueryQuery`（`query_query.ts`）が`FieldInstanceField`/`FieldInstanceResult`（`field_instance.ts`）という**可変のクラスベースの中間状態**を作って処理する。これはIR（`PipeSegment`等）とは別のクラス群だが、独立した「物理プラン」として永続化されるものではなく、SQL文字列を生成するための一時的な計算状態である（`field_instance.ts`冒頭のimport文、`FieldInstanceField implements FieldInstance`を実見して確認）。

#### 観点2: 不変条件をどう表現・保証しているか

`CONTEXT.md`の"The `name` / `as` invariant"節に、`AliasedName`の`name`（write-once、識別子）と`as`（再束縛用）の区別が**散文で説明**されている。ただしTypeScriptのコード上は両方とも通常のオプショナルフィールドであり、`readonly`修飾や型レベルでの強制は確認できなかった（**ソースコードを読んでも分からなかった**）。つまりこの不変条件は**ドキュメントによる契約であり、型システムによる静的検査ではない**。

一方、`Field usage`（`refSummary`/`expandedFieldUsage`等）の節では、「どのフィールドをどの段階で参照しているか」を`FieldUsageEntry[]`という**データとして明示的に計算・保持**する設計になっている。`CONTEXT.md`には「Field usage is the single source of truth」と明記されており、個々の消費者が式木を再走査しない設計方針が文書化されている。

総じて、Malloyは不変条件を**型タグ＋ドキュメントの散文**で表現しており、実行時の明示的なアサーション（MetricFlowの`__post_init__`のような）は、調べた範囲のファイルには見当たらなかった。

#### 観点3: 論理プランと物理プランを別構造として扱うか

`CONTEXT.md`に「compiler is read-only with respect to IR」「IR → QueryQuery → Expression Compiler → Dialect-Specific SQL」というパイプラインが明記されている。しかし、**IR（`PipeSegment`/`StructDef`等のプレーンデータ）と最終出力であるSQL文字列の間には、MetricFlowのような別個の「物理プラン」クラス階層は存在しない**。

`QueryQuery`はIRを直接読み、`FieldInstanceResult`/`JoinInstance`/`StageWriter`（CTE/サブクエリの書き出し）といった**コンパイラ内部専用のクラス**を使ってSQL文字列を逐次組み立てる。これらのクラスはMetricFlowの`SqlPlan`/`SqlPlanNode`のような、独立したDAGとして外部に公開・走査可能な構造ではない（**推測**: `REFACTOR_README.md`の記述からも、元は`malloy_query.ts`という一枚岩のファイルにすべてが同居しており、現在もクラス間の責務分離は未完成だと著者自身が述べている。「物理プラン」として意図的に設計されたものではなく、歴史的経緯による可能性が高い）。

出典: `packages/malloy/src/model/REFACTOR_README.md`（"A Eulogy for malloy_query.ts"）に「この分割の責務分担は一貫していない／正しくない面がある」と作者自身が認めている。

---

### 4. MetricFlow の内部表現

#### 観点1: ノードの種類をどう区別しているか

Malloyと対照的に、**抽象基底クラス＋Visitorパターンによるクラス階層**でノード種別を区別する。

- 基底クラス`DataflowPlanNode`（`metricflow/dataflow/dataflow_plan.py`）は`@dataclass(frozen=True, eq=False)`の`ABC`。`accept(visitor: DataflowPlanNodeVisitor)`を抽象メソッドとして持つ。
- 具体的なノード種別は`metricflow/dataflow/nodes/`配下に1クラス1ファイルで並ぶ。確認できたクラス名: `JoinOnEntitiesNode`（JOIN、`join_to_base.py`）、`WhereFilterNode`（フィルタ）、`ComputeMetricsNode`（メトリクス計算＝集約相当）、`AggregateSimpleMetricInputsNode`、`CombineAggregatedOutputsNode`、`ConstrainTimeRangeNode`、`OrderByLimitNode`、`SemiAdditiveJoinNode`、`JoinOverTimeRangeNode`、`JoinToCustomGranularityNode`、`JoinToTimeSpineNode`、`MetricTimeDimensionTransformNode`、`MinMaxNode`、`SelectorNode`（`filter_elements.py`）、`WindowReaggregationNode`、`ReadSqlSourceNode`（ソース読み込み）、`WriteToResultDataTableNode`/`WriteToResultTableNode`（シンク）。出典: `metricflow/dataflow/dataflow_plan_visitor.py`のimport一覧。
- ノード種別ごとの分岐は`visit_join_on_entities_node()`のような`DataflowPlanNodeVisitor`の抽象メソッド経由で行われ、各`Node`クラスの`accept()`が対応する`visit_*`を呼ぶ（古典的なVisitorパターン、`join_to_base.py:JoinOnEntitiesNode.accept`で確認）。

JOINの詳細（結合キー・結合種別・時間整合性窓）は`JoinDescription`（`join_to_base.py`）という別データクラスに切り出され、`JoinOnEntitiesNode.join_targets: Tuple[JoinDescription, ...]`として保持される。

#### 観点2: 不変条件をどう表現・保証しているか

型レベルでの静的保証と、**`__post_init__`による実行時アサーション**の両方が確認できた。

- `JoinDescription.__post_init__`（`join_to_base.py`）が`if self.join_on_entity is None and self.join_type != SqlJoinType.CROSS_JOIN: raise RuntimeError(...)`という**実行時検査**を行う。「CROSS JOIN以外は結合キーが必須」という不変条件は型では表現されておらず、dataclass生成時の実行時チェックで保証される。
- 各ノードは`functionally_identical(other_node)`という抽象メソッドを持ち（`dataflow_plan.py:DataflowPlanNode`）、「親ノードを除いて同じ振る舞いか」を比較する。`DataflowPlanAnalyzer.find_common_branches`（`dataflow_plan_analyzer.py`）が共通部分木（CSE相当）を検出するために使う構造比較だが、各ノードサブクラス自身が自分のフィールドに基づいて等価性を定義する設計として実装されている（Malloyのような「ドキュメントのみ」ではない）。
- 「重複のないキー集合」のような意味的制約そのものを型として表現している箇所は確認できなかった（**ソースコードを読んでも分からなかった**）。`aggregated_to_elements: Set[LinkableInstanceSpec]`というプロパティが「このノードがどの要素の組み合わせについて重複なく集約済みか」を返す設計にはなっているが、デフォルトで空集合を返す基底実装がほとんどで、各ノードが正しくoverrideしているかはドキュメンテーションコメントに依存しており、型システムによる強制ではない。

#### 観点3: 論理プラン（dataflow plan）と物理プラン（SQL plan）の区別

**完全に別のクラス階層として明示的に分離されている**ことを一次情報で確認した。

- 論理プラン側: `DataflowPlanNode`（`metricflow/dataflow/dataflow_plan.py`）、`DataflowPlan(MetricFlowDag[DataflowPlanNode])`
- 物理プラン側: `SqlPlanNode`（`metricflow/sql/sql_plan.py`）、`SqlPlan(MetricFlowDag[SqlPlanNode])`。`SqlPlanNode`は`SqlSelectStatementNode`/`SqlTableNode`/`SqlCteNode`/`SqlCreateTableAsNode`等の具象クラスを持つ、`DataflowPlanNode`とは**継承関係のない独立したABC階層**（`sql_plan.py`を実見し、`DataflowPlanNode`への参照・継承が存在しないことを確認）。
- 両者を橋渡しする変換ロジックは`metricflow/plan_conversion/to_sql_plan/dataflow_to_sql.py`の`DataflowToSqlPlanConverter`クラスと、`dataflow_to_subquery.py`の`DataflowNodeToSqlSubqueryVisitor(DataflowPlanNodeVisitor[SqlDataSet])`である。`DataflowPlanNodeVisitor`を実装してdataflow planを走査し、`SqlDataSet`（SQL plan側のノードをラップした型）を生成する——「論理プランのVisitorが物理プランを構築する」という明確な変換ステップ。
- CTE化のバリエーションとして`dataflow_to_cte.py`の`DataflowNodeToSqlCteVisitor(DataflowNodeToSqlSubqueryVisitor)`も存在し、同じdataflow planから異なるSQL構造（サブクエリ版／CTE版）を生成できる。
- 両プランそれぞれに独立した最適化パス用ディレクトリが存在する: `metricflow/dataflow/optimizer/`と`metricflow/sql/optimizer/`。最適化が「論理プラン段階」と「物理プラン段階」とで別々に行われることを示唆する（**推測**: 各optimizerの中身までは未確認）。

要点サマリ（Malloy・MetricFlow共通）:

- 設計思想が対照的。MalloyはIRを「シリアライズ可能なプレーンデータ＋判別ユニオン」として設計し、MetricFlowは「クラス階層＋Visitorパターン」で設計している。
- 論理プラン／物理プランの分離度も対照的。MetricFlowは`DataflowPlanNode`階層と`SqlPlanNode`階層が完全に独立したクラス群で、明示的な`DataflowToSqlPlanConverter`／Visitorで変換される。Malloyは翻訳部（source→IR）とコンパイラ部（IR→SQL）の2フェーズはあるが、IR自体は1種類で、SQL生成は「物理プラン」という永続データ構造を経ずに`QueryQuery`がコンパイラ内部のクラスを使って直接SQL文字列を組み立てる。
- 不変条件の保証強度もMetricFlowの方が強い。`JoinDescription.__post_init__`のようなdataclass実行時アサーションが存在する一方、Malloyの「name/as」不変条件はCONTEXT.mdの散文のみで、型やコードでの強制は確認できなかった。
- MalloyのREFACTOR_README.mdは、現在の内部クラス分割がまだ「正しい設計かどうか不確か」だと開発者自身が明言しており、歴史的経緯による未整理の状態であることが一次情報からわかる。

---

## 比較表

| | ノード種別の区別方法 | 不変条件の保証強度 | 論理/物理プランの分離 |
| --- | --- | --- | --- |
| **sqlglot** | 多重継承クラス階層＋`isinstance`（`@trait`は実行時no-op） | 必須引数チェックは**パーサー経由構築時のみ**。意味的制約（単一値を返す等）を縛るコードは無し | **同じ型**。optimizerは`exp.Expression`へのin-place破壊的変換。`planner.Step`という別階層もあるが、SQL生成経路（本ツールが使う経路）には関与しない |
| **Calcite** | Javaクラス階層＋`RelOptRule`の`Class<? extends RelNode>`マッチ | 行の型の存在は型で保証。規則変換後の型一致は実行時アサーション。一意キー等の意味的制約は`RelMetadataQuery`の**未検査の推定値** | **同じ型**。`Convention`トレイト（`RelTraitSet`の一部）で論理（`Convention.NONE`）/物理を区別。`ConverterRule`が変換を担う |
| **Malloy** | `type`フィールドを持つ判別可能なユニオン（プレーンデータ、クラスではない） | `name`/`as`等の不変条件は**ドキュメントの散文のみ**。型やコードでの強制なし | **物理プランに相当する独立データ構造が無い**。`QueryQuery`がIRを読み、内部専用クラスで直接SQL文字列を組み立てる |
| **MetricFlow** | 抽象基底クラス（ABC）＋Visitorパターン | JOINキー必須等は`__post_init__`による**実行時アサーション**。意味的制約（重複なしキー集合相当の`aggregated_to_elements`）は各ノードの自己申告で**型による強制はない** | **別クラス階層として完全分離**。`DataflowPlanNode`→`SqlPlanNode`を`DataflowToSqlPlanConverter`（Visitor）が明示的に変換する |

---

## この決定（P3）への示唆

- **「population_keyの重複なし集合を表す」という不変条件を型システムで静的に縛っている先行事例は無い。** 4者ともこの種の意味的制約は、未検査の推定機構（Calciteの`RelMetadataQuery`、MetricFlowの`aggregated_to_elements`）かドキュメントの散文（Malloy）に留まる。P3でこの不変条件を実装する場合、型による静的保証を目指すより、実行時検査（MetricFlowの`__post_init__`方式）かドキュメントによる契約（Malloy方式）のどちらかを選ぶことになる。どちらも先行事例に支持される。
- **本ツールが直接利用するsqlglotのoptimizer（`qualify`等）は、最適化前後で型を変えないin-place破壊的変換である。** このため、P3で「木の形を固める処理」の前後を型で区別したいなら、sqlglotの`exp.Expression`をそのまま使う限り、Calciteの`Convention`方式（同じ型にトレイトを足す）に近い設計を自前で作る必要がある。sqlglotの`planner.Step`はSQL生成経路に関与しないため参考にならない。
- **MetricFlowの`DataflowPlanNode`→`SqlPlanNode`分離は、P1が示した「E7（論理プラン構築）とE9（識別子確定）の間の処理」の構造と対応が良い先行事例である。** 別クラス階層＋明示的Visitorで変換する設計は、「識別子確定前の木」と「確定後の木」を型で区別したい場合の具体的なテンプレートになる。
- **ノード種別の区別方法（クラス階層 vs 判別可能なユニオン）は、Python実装という制約の下では事実上クラス階層一択になる。** Malloyの判別可能なユニオンはTypeScriptの型システムに依存した設計であり、Pythonでは`dataclass`＋`isinstance`、または`Literal`型フィールド＋`match`文のいずれかになる（後者はMalloy方式のPython版に近い）。この選択はP3で検討する。

## 分からなかったこと

- Calciteの`RelSet`（VolcanoPlanner内部で論理的に等価な式をまとめる集合）の正確な仕様。公式Javadocでは確認できず、`svn.apache.org`上のアーカイブ版でのみ記述を確認したが、`RelSubset`の説明（同一`RelSet`内でConventionが異なる部分集合に分かれる）と字面上やや整合しない記述があり、バージョン間の差異の可能性がある。
- `HepPlanner`と`VolcanoPlanner`の役割分担を明記した一次情報は見つからなかった（推測で補った）。
- Malloyの`name`/`as`不変条件がコード上で本当に無検査なのか、対象外のファイルに検査コードがある可能性は排除できていない（調査範囲は`malloy_types.ts`と関連する数ファイルに限定）。
- MetricFlowの`dataflow/optimizer/`・`sql/optimizer/`配下の具体的な書き換え規則は未確認。「論理・物理で別々に最適化する」という構造上の示唆のみ。
- sqlglotの`expressions.py`パッケージ化は2026-10-08時点の`main`での観察であり、本ツールが実際に採用するバージョンで同じ構造かは未確認。
