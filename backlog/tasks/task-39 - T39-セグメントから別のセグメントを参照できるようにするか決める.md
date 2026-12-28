---
id: TASK-39
title: T39 セグメントから別のセグメントを参照できるようにするか決める
status: 対応待ち
assignee:
  - '@職人-39'
created_date: '2026-12-26T18:16:36Z'
updated_date: '2026-12-28T07:22:15Z'
field_updated_at:
  status: '2026-12-28T07:22:15.235Z'
  assignee: '2026-12-28T07:13:07.019Z'
  labels: '2026-12-26T18:39:04.655Z'
  content: '2026-12-28T07:22:14.636Z'
labels:
  - wayfinder:grilling
milestone: m-1
dependencies:
  - TASK-6
references:
  - 仕様書
documentation:
  - docs/wayfinder/research/R4-segment-reuse.md
ordinal: 39000
workflow_history:
  - at: '2026-12-26T18:16:37Z'
    status: To Do
  - at: '2026-12-28T06:22:21Z'
    from: To Do
    status: 対応待ち
  - at: '2026-12-28T06:38:46Z'
    checked: {ac: [8]}
  - at: '2026-12-28T06:38:46Z'
    unchecked: {ac: [8]}
  - at: '2026-12-28T07:13:07Z'
    from: 対応待ち
    status: In Progress
  - at: '2026-12-28T07:18:56Z'
    checked: {ac: [3]}
  - at: '2026-12-28T07:22:15Z'
    from: In Progress
    status: 対応待ち
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

セグメント仕様の集合式から、別のファイルのセグメントを部品として参照できるようにするか。するなら、参照の書き方と、生成 SQL の形を決める。

### 背景

今の仕様では、配信禁止の顧客やオプトアウトを外す条件を、セグメントごとに書き写すしかない。一般的なユースケースでは、この条件を部品にして参照する。部品化の組み方は次の 3 通りある。

| 組み方 | 内容 |
| --- | --- |
| 3 点セット | 1 施策を、本体・配信条件・除外条件の 3 点で組む。共通部品を使う |
| 3 層 | 原子部品（条件 1 つ）→ 施策ごとの除外の束 → 完成形 |
| テンプレートの複製 | テンプレートを複製して値を入れる |

部品化では次の問題が起きうる。

- 同じ種類の除外の部品を、チームごとに作り直す。
- 本番の完成形が、作業用のフォルダにある部品を参照する。作業用を整理すると本番が変わる。
- 除外の部品を「含める」で参照する作成ミスが起きる。

### 決めること

1. 参照を入れるか。入れないなら、ガイドで書き写しの運用をどう勧めるか。
2. 参照の書き方。新しい `kind`（例: `{kind: segment_ref, path: ...}`）にするか、ファイルの読み込み時に展開するか。
3. 参照元と参照先の `population` が違うときの扱い。
4. 循環参照と入れ子の段数の検査。
5. 生成 SQL の形。参照ノードが独自の CTE を持つか、参照先の定義を展開してから今の規則で描くか。展開してからハッシュするなら、同じ部品を 2 回参照しても CTE は 1 つにまとまる。`sql-generation.md` が既に「同じ名前を得るノードが同一の `WITH` 節に複数現れる場合、CTE の定義は 1 つだけ書く」と定めているためである（3. 識別子の節と、最適化の節）。
6. 部品と完成形を区別するか。部品だけのファイルを出力の対象から外す方法。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| 部品化の組み方が 3 通りある | どの文書にも書かれていない | **未検査。** 一般的なユースケースについての仮説 |
| 1 つの集合式ノードが 1 つの CTE になる | `sql-generation.md`、T10（TASK-8） | **未検査。** golden case で形を固定している |
| 集合式の `kind` は 5 つだけである | `segment-spec.md` Set Expressions | 検査で保証される。5 つ以外は検査 2 で落ちる（`src/pickset/segment_spec_parser.py`） |

### やること

1. R4 の結果（`docs/wayfinder/research/R4-segment-reuse.md`）を読み、上の 6 点を決める。
2. 入れると決めたら、`segment-spec.md` と `sql-generation.md` に書く。`CONTEXT.md` に用語を足す。
3. 入れると決めたら、`test-cases.md` に Golden case と Negative case の行を足す。golden ファイル（入力 YAML と期待 SQL）を作り、`tests/test_golden.py` の `PENDING` に入れる。コンパイラの実装はこのマップの外で行う。
4. T32 除外を except で書く節を authoring.md に足す（TASK-32） が閉じていれば、部品参照で除外を書く形をガイドに足すチケットを起こす。

---
元ファイル: `docs/wayfinder/tickets/T39-segment-reference.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 セグメントの部品参照を入れるか決める（入れないなら、書き写しの運用をガイドでどう勧めるか）
- [ ] #2 参照の書き方を決める（新しい kind（例: segment_ref） / 読み込み時に展開）
- [x] #3 参照元と参照先の population が違うときの扱いを決める
- [ ] #4 循環参照と入れ子の段数の検査を決める
- [ ] #5 生成 SQL の形を決める（参照ノードが独自の CTE を持つ / 定義を展開してから今の規則で描く）
- [ ] #6 部品と完成形を区別するか、部品だけのファイルを出力から外す方法を決める
- [ ] #7 入れる場合は仕様、CONTEXT.md、test-cases.md、golden ファイルを足す
- [ ] #8 決定と、選ばなかった案の理由をチケットに記録する
- [ ] #9 入れる場合は golden ファイルを tests/test_golden.py の PENDING に入れる
- [ ] #10 入れる場合で TASK-32 が Done なら、部品参照で除外を書く形をガイドに足すチケットを起票する
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 受け入れ条件をすべて確認した
- [ ] #2 uv run pytest、uv run ruff check、uv run lint-imports、uv run ty check、backlog doctor が成功する
- [ ] #3 決定を伴う場合は、決定と理由を Final Summary か backlog decision に記録した（チケット本文の「Resolution」は Final Summary に書く）
- [ ] #4 Final Summary に、変更点、理由、実行した確認と結果、申し送りを書いた
- [ ] #5 未回答の質問が無い
- [ ] #6 残った問題を新しいチケットにした
- [ ] #7 工場長が受入試験のケースを消化し、受入OKにした
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. R4、segment-spec.md、sql-generation.md、CONTEXT.md、authoring.md、src/pickset を読む
2. 展開方式の生成 SQL を、今のコンパイラで確かめる(src は変更しない)
3. 受け入れ条件 #1〜#6 の決定案と、選ばなかった案を Final Summary に書く
4. 発注者の判断が要る点を task ask で聞く
5. ゲートを実行し、TASK-39 でコミットする(docs/spec と src は変更しない。マージと push はしない)
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
ネクストアクション: 発注者が Qネクストアクション: 班長が割り当てた職人が作業する。A の Q1〜Q3 に回答する。

受入試験ケース
1. Final Summary を読む。期待: 受け入れ条件 #1〜#6 のそれぞれに、決定案、選ばなかった案、理由がある。
2. population が違う参照と循環参照を確かめる。期待: どちらも許さないと書かれている。
3. 議論を知らない人が読む。期待: 用語の説明と YAML や SQL の具体例だけで内容が分かる。
4. git diff main を見る。期待: 発注者の承認前は docs/spec/ が変わっていない。
<!-- SECTION:NOTES:END -->

## Comments

<!-- COMMENTS:BEGIN -->
created: 2026-12-28T06:39:39Z

---

他のセグメントを参照する、という仕様はいずれ取り入れたいと強く思っていました。ただ、モチベーションにある「配信除外」や「オプトアウト」は、オーケストレーション側でやる作業として捉えてもいいかなと言う気もしています。（もちろん、オーサリング側でやれてもいいと思うのですが。）

・元と先のpが違う時には、参照を許さないでください。
・循環参照を許さないでください。DAGにして。

他のDoneの定義には違和感ありません。

アウトプットでは、「決定と、選ばなかった案の理由」について、議論の様子を見ていない発注者向けの説明資料として、できるだけ具体的に書くことを推奨します。

---

author: @班長
created: 2026-12-28T07:12:57Z

---

発注者が 2026-12-28 の Comment で受け入れ条件を承認した。指定は2点。population が違う参照は許さない。循環参照は許さず DAG にする。決定と選ばなかった案の理由は、議論を見ていない発注者が読んで分かる説明資料として具体的に書く。

---
<!-- COMMENTS:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
**セグメントから別のセグメント(ファイル)を参照できるようにすることを提案します。** コンパイラは参照先の定義をその場に展開し、今の規則で SQL を作ります。これは決定案です。population と循環の 2 点は発注者の指定(Comment #1)で、ほかは承認待ちです。参照の機能はまだ実装されていません。

## 用語

| 用語 | 意味 |
| --- | --- |
| セグメントファイル | 配信対象の条件を 1 件書いた YAML |
| 参照 | あるセグメントファイルから、別のセグメントファイルを呼び出すこと |
| 参照元 / 参照先 | 呼び出す側 / 呼び出される側のファイル |
| 部品 | ほかから参照する目的で書いたセグメントファイル |
| population | 配信先の単位。会員、世帯など |
| 集合式 | 条件を intersect(かつ)、union(または)、except(除く)で組み合わせる式 |
| CTE | SQL の `WITH` 句で名前を付けた途中結果 |
| Orchestration | 配信の実行を受け持つ範囲。抑制や接触頻度の制御を含む。このリポジトリの対象外 |

## 具体例: 今と提案後

今は、メール拒否の会員を外す条件を、施策ごとに書き写します。

```yaml
# 今: segments/campaigns/gold_mail.yaml
version: "0.0.1"
segment:
  name: gold_mail
  population: dim_members
  set_expression:
    kind: except
    nodes:
      - kind: attribute_subsegment
        where: {kind: predicate, field: MEMBERSHIP_TIER, op: eq, value: GOLD}
      - kind: attribute_subsegment
        where: {kind: predicate, field: EMAIL_OPT_OUT, op: eq, value: true}
```

提案後は、外す条件を部品にして参照します。

```yaml
# 提案: segments/parts/email_opted_out.yaml (部品)
version: "0.0.1"
segment:
  name: email_opted_out
  population: dim_members
  set_expression:
    kind: attribute_subsegment
    where: {kind: predicate, field: EMAIL_OPT_OUT, op: eq, value: true}
```

```yaml
# 提案: segments/campaigns/gold_mail.yaml (参照元の set_expression)
  set_expression:
    kind: except
    nodes:
      - kind: attribute_subsegment
        where: {kind: predicate, field: MEMBERSHIP_TIER, op: eq, value: GOLD}
      - {kind: segment_ref, path: ../parts/email_opted_out.yaml}
```

どちらの書き方からも、次の SQL ができる想定です。この SQL は、今のコンパイラで「今」の YAML を実行した出力です。

```sql
WITH "s_attr_b23a05c3" AS (
  SELECT "p"."MEMBER_ID" FROM "warehouse"."dim_members" AS "p"
  WHERE "p"."MEMBERSHIP_TIER" = 'GOLD'
), "s_attr_a9ab64c6" AS (
  SELECT "p"."MEMBER_ID" FROM "warehouse"."dim_members" AS "p"
  WHERE "p"."EMAIL_OPT_OUT" = TRUE
), "n_except_0d63c5d1" AS (
  SELECT "s_attr_b23a05c3"."MEMBER_ID" FROM "s_attr_b23a05c3"
  EXCEPT
  SELECT "s_attr_a9ab64c6"."MEMBER_ID" FROM "s_attr_a9ab64c6"
)
SELECT "n_except_0d63c5d1"."MEMBER_ID" FROM "n_except_0d63c5d1"
```

(改行は読みやすいように詰めています。)

## #1 参照を入れるか

**決定案: 入れる。** どの版に入れるかは TASK-46 で決めます。

理由は次の 2 つです。

- 書き写しでは、条件を直すときに全ファイルを直す必要があります。直し忘れたファイルは、古い条件のまま配信します。
- 調査(R4)では、Hightouch、Braze、Twilio Engage、Amplitude のいずれもセグメントを参照できます。

| 選ばなかった案 | 理由 |
| --- | --- |
| 入れずに、書き写しをガイドで勧める | 直し忘れを防ぐ手段がありません |
| 除外は Orchestration に任せ、参照も入れない | 参照は除外以外にも使います。例は「優良会員」の定義を複数の施策で使う場合です |

### 配信除外とオプトアウトは、どちらの仕事か

**推奨: 全施策に必ず適用する除外は Orchestration、施策ごとの除外は Authoring(セグメントの記述)が受け持つ。**

| 除外の例 | 推奨する担当 |
| --- | --- |
| 配信禁止の顧客、オプトアウト | Orchestration |
| この施策の案内を 30 日以内に送った人 | Authoring |

- 参照を使っても、作成者が参照を書き忘れれば除外されません。必ず適用する除外は、配信する側で掛けるほうが漏れません。
- `CONTEXT.md` は、抑制と接触頻度制御を Orchestration に含めています。
- このリポジトリに Orchestration の実装はありません。接続の約束を書く `docs/spec/output-contract.md` も未執筆です。
- そのため、担当が用意されるまでは、ガイドの今の書き方(`except` で外す)を続けます。
- コンパイラは除外とほかの条件を区別しません。この担当分けがどちらになっても、#2 から #6 の案は変わりません。

## #2 参照の書き方

**決定案: 集合式に新しい `kind: segment_ref` を足し、`path` で参照先のファイルを指定する。**

- `path` は、参照元のファイルがあるフォルダからの相対パスです。
- `segment_ref` は、集合式のノードを書ける場所ならどこにでも書けます。
- 参照先は普通のセグメントファイルです。同じ semantic model で同じ検査をします。
- 参照先の `name` は SQL に現れません。

| 選ばなかった案 | 理由 |
| --- | --- |
| 名前で参照する(`name: email_opted_out`) | 名前からファイルを探す仕組みが必要です。今の CLI はファイルを 1 つずつ受け取ります |
| 読み込み時に YAML の文字列を差し込む | 差し込んだ後は、どのファイルの記述か区別できません。population の照合やエラーの場所の表示が難しくなります |

`path` の弱点は、ファイルを移動すると参照が切れることです。切れた参照はコンパイルでエラーになります。

実装上は次の変更が必要です。

- ファイルの読み込みは CLI 側で行い、読んだ内容をコンパイラ本体に渡します。本体はファイルを読まない決まりです(`pyproject.toml` の import-linter)。
- Python API の `tasks.compile` は今、モデルとセグメントの 2 つを受け取ります。参照先を渡す引数を足す必要があります。

今のコンパイラは `segment_ref` を検査 2(`kind が不正です`)で拒否します。実行して確かめました。

## #3 population が違う参照

**決定: 許さない(発注者の指定)。** 参照元と参照先の `segment.population` が同じ文字列でなければ、コンパイルをエラーにします。

```yaml
# 参照元: population は dim_members (会員)
segment:
  population: dim_members
  set_expression: {kind: segment_ref, path: ../parts/large_household.yaml}
```

```yaml
# 参照先: population は dim_households (世帯)。この組み合わせはエラー
segment:
  population: dim_households
```

理由は、会員と世帯の対応のさせ方が 1 つに決まらないためです。「条件に合う世帯の全会員」なのか「世帯主だけ」なのかを、参照の記述からは判断できません。

| 選ばなかった案 | 理由 |
| --- | --- |
| 関係を辿って自動で変換する | 上のとおり、対象者が意図と変わりえます |
| キーの列名と型が同じなら許す | 別の単位の ID が混ざっても、SQL は実行できてしまいます |

## #4 循環参照と入れ子の段数

**決定: 循環は許さない(発注者の指定)。** 参照の関係は DAG(一方向で、元に戻らない関係)にします。

```
許さない:  A → B → A        A → A
許す:      A → B → D
           A → C → D        (D を 2 回参照するが、元に戻らない)
```

検査の方法の案は次のとおりです。

1. 参照を辿りながら、今いる経路のファイルを記録します。
2. 経路にあるファイルをもう一度参照したら、エラーにします。
3. エラーには `a.yaml → b.yaml → a.yaml` のように経路を出します。
4. 同じファイルかどうかは、実際の場所(絶対パス)で判定します。

**段数の上限の案: 設けない。** 循環を禁止すれば、参照を辿る処理は必ず終わります。

| 選ばなかった案 | 理由 |
| --- | --- |
| 1 段まで(Braze の方式) | 「条件 1 つ → 除外の束 → 完成形」の 3 層が書けません |
| 3 段や 5 段などの固定値 | 値を決める根拠がありません |

R4 には「6 段の入れ子がある環境」という記述があります。この記述の根拠は確認できていません。上の案は、この記述を理由にしていません。

## #5 生成 SQL の形

**決定案: 参照先の定義をその場に展開してから、今の規則で SQL を作る。参照ノード専用の CTE は作らない。**

- 参照で書いても書き写しても、同じ SQL になります。
- 同じ部品を 2 回参照しても、CTE は 1 つです。`sql-generation.md` が、同じ名前の CTE を 1 回だけ書くと定めています。

展開した形を今のコンパイラで実行して、CTE が 1 つになることを確かめました。次は `(GOLD 会員 − 拒否) ∪ (QTY が 3 の明細がある会員 − 拒否)` の出力の要点です。

```sql
"s_attr_a9ab64c6" AS ( ... "EMAIL_OPT_OUT" = TRUE ),   -- 定義は 1 回だけ
"n_except_0d63c5d1" AS ( ... EXCEPT SELECT ... FROM "s_attr_a9ab64c6" ),
"n_except_41135541" AS ( ... EXCEPT SELECT ... FROM "s_attr_a9ab64c6" )
```

| 選ばなかった案 | 理由 |
| --- | --- |
| 参照ノードが専用の CTE を持つ | 中身を写すだけの CTE が増えます。書き写した場合と SQL が変わります |
| 参照先の結果を表に保存して読む | 表を作る実行の仕組みが必要です。このツールは SQL を作るだけです |

部品を直すと、参照元を次にコンパイルしたときの SQL が変わります。作成済みの SQL は変わりません。参照先の版を固定する機能は、最初は入れない案です。

## #6 部品と完成形の区別

**決定案: 区別しない。部品は `parts/` フォルダに置くことを、ガイドで勧める。**

- 今の CLI は、指定された 1 ファイルだけをコンパイルします。一括で出力するコマンドは無いので、部品を除外する対象がありません。
- 部品を単独でコンパイルできると、部品に該当する人数を確かめられます。

| 選ばなかった案 | 理由 |
| --- | --- |
| `segment.part: true` を書く | この印を読んで動く機能がありません。今のコンパイラは知らないキーを黙って無視します(`part: true` を付けて実行して確認) |
| 部品専用のファイル形式を作る | 形式と検査が 2 組になります |

一括出力のコマンドを作るときに、この区別を決め直します。

## この案で防げないこと

| チケットの背景にある問題 | この案の状況 |
| --- | --- |
| 同じ除外の部品をチームごとに作り直す | 防げません |
| 本番の完成形が、作業用フォルダの部品を参照する | 防げません |
| 除外の部品を「含める」で参照する | 防げません |

部品の使われ方の一覧を出すコマンドも、この案には含みません。

## 承認後の作業

承認された場合は、受け入れ条件 #7、#9、#10 の作業が必要です。

- `segment-spec.md`、`sql-generation.md`、`CONTEXT.md`、`test-cases.md` を更新します。
- 検査を 3 つ足す案です。番号は仮で、19(参照先を読めて、セグメントとして正しい)、20(population が同じ)、21(循環が無い)です。
- golden ファイルを作り、`tests/test_golden.py` の `PENDING` に入れます。
- TASK-32 の節はガイドにあるので、参照の書き方を足すチケットを起票します。

## 変更点、確認、申し送り

- 変更点: このチケットの記録だけです。`docs/spec/` と `src/` は `main` との差分がありません。
- 確認: `uv run pytest` は 482 件成功。`ruff check`、`lint-imports`(9 件)、`ty check`、`backlog doctor` も成功。
- SQL の確認: 参照は未実装です。確かめたのは、展開した形を手で書いた YAML の出力です。SQL を warehouse では実行していません。
- 未確認: 他社製品の仕様は R4 の記述を使い、今回は公開文書を読み直していません。
- 値を替えて部品を使う機能は、TASK-41 で決めます。
- チケット本文の前提にある `src/pickset/segment_spec_parser.py` は、今の構成では `src/pickset/segment_spec/` にあります。
<!-- SECTION:FINAL_SUMMARY:END -->

## Questions & answers

<!-- SECTION:QUESTIONS:BEGIN -->
### Q1

Asked 2026-12-28T07:18:57Z by @職人-39

> 論点1: 参照の設計(受け入れ条件 #1、#2、#5、#6)を、Final Summary の決定案で進めてよいですか。
> 選択肢: A) 参照を入れる。`{kind: segment_ref, path: ...}` で書き、展開して SQL を作る。部品と完成形は区別しない。 B) 一部を変える(変える点を指定してください)。 C) 参照を入れず、書き写しを続ける。
> 推奨: A。条件を 1 か所で直せます。書き写した場合と同じ SQL になります。

### Q2

Asked 2026-12-28T07:18:57Z by @職人-39

> 論点2: 配信禁止とオプトアウトの除外は、どちらが受け持ちますか。
> 選択肢: A) 全施策に適用する除外は Orchestration、施策ごとの除外は Authoring。 B) すべて Authoring で書く(部品を参照する)。 C) すべて Orchestration。
> 推奨: A。参照は書き忘れると除外されません。ただし Orchestration は未実装なので、それまではガイドどおり `except` で外します。どれを選んでも参照の設計は変わりません。

### Q3

Asked 2026-12-28T07:18:58Z by @職人-39

> 論点3: 参照の入れ子の段数に上限を設けますか(受け入れ条件 #4。循環の禁止は指定済みです)。
> 選択肢: A) 上限なし。 B) 固定の上限を設ける(段数を指定してください)。
> 推奨: A。循環を禁止すれば処理は必ず終わります。上限の値を決める根拠もありません。
<!-- SECTION:QUESTIONS:END -->
