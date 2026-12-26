---
id: TASK-40
title: T4 メトリック式の名前空間と JOIN 導出を決める
status: Done
assignee:
  - '@t.kodama@datumstudio.jp'
created_date: '2026-12-26T18:16:37Z'
updated_date: '2026-12-26T18:42:25Z'
field_updated_at:
  labels: '2026-12-26T18:38:50.923Z'
  content: '2026-12-26T18:42:01.453Z'
  assignee: '2026-12-26T18:42:25.652Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies:
  - TASK-7
references:
  - 仕様書
  - references
  - checks
decisions:
  - decision-27
  - decision-28
  - decision-29
  - decision-30
  - decision-31
  - decision-32
ordinal: 40000
workflow_history:
  - at: '2026-12-26T18:16:37Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

メトリック式に書かれたテーブル参照を、生成 SQL でどう解決するかを決める。`semantic-model.md` は式の書き方を要求しているが、それを成立させる規則を書いていない。

Metrics / Expression の記述:

> カラムは常に `<テーブル名>.<field名>` で定義される。サブセグメントで指定されたデータセットではなく、そのテーブルと結合された population 等の別テーブルにあるカラムを使用することも考えられる。

決めること:

- `fact_rental_progress.DVD_BLURAY_ITEMS` の左側はデータセットの `id` か `name` か。両者は独立に宣言できる（`id: dim_members` に対して `name: 顧客` と書ける）
- 右側は field の `name` か物理列名か。`semantic-model.md` の Fields は「物理列名はここ（`expression`）にしか現れない」と言っている。`name` だとすると、`id.field名` から `別名.物理列` への書き換えが必要になる
- 式が別データセットの列を参照したとき、JOIN を自動で足すか、明示宣言を要求するか
- `COUNT(*)` をどう扱うか。「どのデータセットにも使える」と明記されている
- 別データセットを参照した集約で fan-out が起きる場合をどうするか。1:N 方向を参照したときに起きる
- `default_value` をリテラルとしてどう描画するか。schema 上は string 型だが、`0` のような値が入る

### 前提

- メトリックは「パラメータを持たない。セグメント仕様からは名前だけで呼び出される」。
- `having.kind: metric` は右辺に別のメトリックを書けない。`AND` / `OR` も書けない。

---
元ファイル: `docs/wayfinder/tickets/T4-metric-namespace-and-join.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 メトリック式のテーブル参照の左側をデータセットの id と name のどちらにするか決める
- [x] #2 右側を field の name と物理列名のどちらにするか決める
- [x] #3 別データセットの列を参照したとき、JOIN を自動で足すか明示宣言を要求するか決める
- [x] #4 COUNT(*) の扱いを決める
- [x] #5 1:N 方向の参照で fan-out が起きる場合の扱いを決める
- [x] #6 default_value をリテラルとしてどう描画するか決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

メトリック式は `<データセット id>.<field の name>` で書く。

- SQL 生成時に別名と物理列へ書き換える。物理列名は式に書かせない。
- JOIN は自動導出し、到達先 1 つにつき 1 本を共有する。
- `COUNT(*)` はそのまま出力する。
- 多側へのホップを含むメトリック式は検査で落とす。二重計上になるためである。
- `default_value` はメトリックの `datatype` と同じ型にする。`string` 固定は Complete Example の整数と食い違っていた。

### Resolution

#### 1. 左側は `id`

`semantic-model.md` の Datasets 節がすでに「`id`: 識別子。参照はすべてこの名前で行う」と定めている。メトリック式もこの規約に従うだけで、T4 固有の新しい決定ではない。`<テーブル名>` という表記を `<データセット id>` に統一する。

```yaml
datasets:
  - id: dim_members
    name: 顧客
    ...

metrics:
  - name: dvd_bluray_items
    dataset: dim_members
    expression: SUM(dim_members.SOME_COL)   # id を書く。name（顧客）は書けない
```

---

#### 2. 右側は field の `name`。物理列名は露出させない

Fields 節の「物理列名はここ（`expression`）にしか現れない」という不変条件を、メトリック式にも適用する。SQL 生成時に `<id>.<name>` を `<エイリアス>.<物理列>` へ書き換える処理が要る。書き換え規則そのものの記述は T16（TASK-14） に送る。

```yaml
fields:
  - name: DVD_BLURAY_ITEMS
    expression: DVD_BLURAY_ITEMS_CNT   # 物理列名が name と違う例
    datatype: Integer
```

```yaml
metrics:
  - name: dvd_bluray_items
    dataset: fact_rental_progress
    expression: SUM(fact_rental_progress.DVD_BLURAY_ITEMS)   # field の name
```

```sql
SUM(t.DVD_BLURAY_ITEMS_CNT)   -- 生成 SQL では物理列名に書き換わる
```

---

#### 3. JOIN は自動導出する。到達先データセット1つにつき JOIN は1本、目的間で共有する

`relationships` を辿る経路の自動導出は T1 で既に決まっている（T1 本文の場面表は「メトリック式の列供給」を最初から対象に含む）。

T4 で新しく決めるのは、同じ到達先が複数の目的（キー解決・属性到達・メトリック列供給）で必要になったときの扱いである。JOIN は目的ごとに分けず、到達先データセット1つにつき1本へ共有する。

```sql
-- fact_orders への JOIN が、キー解決（GROUP BY の元）と属性到達（WHERE の ORDER_DATE）を兼ねる。
-- メトリック列供給（例えば SUM(fact_orders.AMOUNT)）が加わっても、同じ JOIN を使う
LEFT JOIN warehouse.fact_orders AS o
  ON l.ORDER_ID = o.ORDER_ID
```

共有規則そのものの文書化は T16（TASK-14） に送る。

---

#### 4. `COUNT(*)` は namespace 解決の対象外

`*` はデータセット参照を持たないため、決定1・2の規則が適用される余地がない。素通しで SQL に出す。

---

#### 5. メトリック式が参照できる経路は一側へのホップ（N:1）のみ。多側へのホップを含む経路は検査で落とす

T1 決定7「メトリック式は多側の列を参照できない」を、正式な検査に昇格させる。

```yaml
# 検査で落ちる宣言の例
metrics:
  - name: broken_metric
    dataset: fact_orders                       # 集約対象は注文（上位）
    expression: SUM(fact_order_lines.AMOUNT)   # 明細（下位）の列を参照している
```

多側へのホップを `JOIN` で辿ると、集約対象の行が明細の本数だけ複製されてから集計され、`SUM` / `COUNT` が二重計上される。`EXISTS` は真偽値しか返さないため述語では回避できるが、値を返す必要があるメトリック式では回避できない（T1 決定7）。

検査の内容は「メトリック式が参照するデータセットへの経路が、`dataset` から到達先まで、一側へのホップ（N:1）だけで構成されること」。判定に必要な情報（`cardinality`、経路の一意性）は T1・T23 で semantic model 側に揃っており、追加の宣言を利用者に求めずに検査できる。

検査番号の割当と `test-cases.md` の N ケース追加は T5（TASK-51） に送る。

重複期間による実データ起因の fan-out（宣言上は一側へのホップだが実データが重複している場合）は、この検査の対象外である。引き続き T21（TASK-20） が担当する。静的検査できないためである（T21 本文）。

---

#### 6. `default_value` はメトリックの `datatype` に従う型として扱う

Schema の型定義を `string` 固定から「メトリックの `datatype` と同じ型」に書き換える。あわせて、値の型が `datatype` と互換であることを検査する項目を新設する。

```yaml
# 改修前の Schema は string 固定なのに、Complete Example は整数を書いていた
metrics:
  - name: dvd_bluray_items
    datatype: integer
    default_value: 0   # string 型のはずが整数。Schema と食い違っていた
```

型定義を `datatype` に従わせることで、この食い違いが解消する。加えて `datatype: date` に `default_value: abc` のような、型が噛み合わない宣言を読み込み時点で弾けるようになる。

リテラルとしての描画規則（クォートの要否、日付リテラルの形など）は、`segment-spec.md` の Values 節（Absolute dates）と同じ考え方を流用する。文書化は T16（TASK-14） に送る。

検査番号の割当は T5（TASK-51） に送る。

---

#### 文書の改修

| 文書 | 改修内容 | 担当 |
| --- | --- | --- |
| `semantic-model.md` | Metrics / Expression の `<テーブル名>` を `<データセット id>` に統一。右側は field の `name` であることを明記 | **本チケットで完了** |
| `semantic-model.md` | Metrics の Schema。`default_value` の型定義を「メトリックの `datatype` と同じ型」に書き換え | **本チケットで完了** |
| `semantic-model.md` | Validation に検査を2本追加（メトリック式の一側へのホップ限定、`default_value` の型互換） | **本チケットで完了**（番号は仮。T5（TASK-51） が再編） |
| `sql-generation.md` | `<id>.<name>` から `<エイリアス>.<物理列>` への書き換え規則 | T16（TASK-14） |
| `sql-generation.md` | 到達 JOIN を目的間で共有する規則（到達先データセット1つにつき1本） | T16（TASK-14） |
| `sql-generation.md` | `default_value` のリテラル描画規則（Values の Absolute dates と同じ考え方） | T16（TASK-14） |

#### 他チケットへの申し送り

| チケット | 送る内容 |
| --- | --- |
| T5（TASK-51） | 新設した2つの検査（メトリック式の一側へのホップ限定、`default_value` の型互換）の番号採番と `test-cases.md` の N ケース追加 |
| T7（TASK-62） | 到達で結合したテーブルの別名。メトリック式が起因する JOIN もこの規則の対象に含まれる |
| T16（TASK-14） | 決定2・3・6の3つの SQL 生成規則（書き換え・共有・リテラル描画）を `sql-generation.md` に書く |
| T21（TASK-20） | 宣言上は一側へのホップだが実データが重複している場合の fan-out は、引き続き T21 が担当する。決定5の検査（経路の向き）とは独立 |

#### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| データセットへの参照はすべて `id` で行う | `semantic-model.md` Datasets 節「識別子。参照はすべてこの名前で行う」 | **未検査。** 参照の綴りが id か name かを区別する検査は無い |
| `relationships` を辿る JOIN 導出の対象に、メトリック式の列供給が含まれる | T1 本文の場面表（3行目：メトリック式の列供給） | **未検査。** T1 自身が「実 DB でも sqlglot でも実行していない」と明記 |
| メトリック式は多側の列を参照できない | T1 決定7 | **未検査。** T4 で検査への昇格を決めたが、番号・実装はまだ無い |
| 到達 JOIN は目的間で共有し、1到達先につき1本にする | T22 パターン1の SQL 例（`fact_orders` への JOIN がキー解決と属性到達を兼ねている） | **未検査。** T22 自身が open で、実データでの検証は無い |
| 重複期間による実データ起因の fan-out は静的検査できない | T21 本文「静的検査は原理的に不可能」 | **静的検査は不可能** |
<!-- SECTION:FINAL_SUMMARY:END -->
