# R4 セグメントの部品参照とパラメータ化の先行事例

- チケット: [R4 セグメントの部品参照とパラメータ化の先行事例を調べる](../tickets/R4-prior-art-segment-reuse.md)
- 調査日: 2026-10-24
- 一次情報のみを根拠とし、推測は「推測」と明記する。

## 要約

### 部品参照（T39 の判断材料）

- CDP 系の 4 製品は、どれも別のセグメントを名前で参照できる。Hightouch、Braze、Twilio Engage、Amplitude の 4 つである。
- 4 製品とも、参照には含める（＋）と除外する（－）の両方がある。片方だけの製品は無い。
- CDP 系の 4 製品では、定義を展開して埋め込む方式は参照に使われていない。展開は複製の手段（テンプレート、コピー）として別に用意されている。
- 例外は 2 つある。dbt の macro は、再利用のために定義をインライン展開する。Braze は、入れ子にしたい場合に同じフィルタでの再作成を勧めている。
- 循環への対応は 3 通りに分かれる。
  - Engage は、編集時に循環を検出してエラーにする。
  - Braze は、入れ子を 1 段に制限して循環を防ぐ。
  - dbt は、依存グラフを作るときに `Found a cycle` で止まる。
  - Hightouch と Amplitude は、公式ドキュメントに記載が無い。
- 入れ子の深さの規定は、製品ごとに大きく違う。
  - Braze は、参照を使うセグメントをさらに参照させない。深さは 1 段に限られ、これが循環の防止を兼ねる。
  - Looker は、`extends` の連鎖に上限が無いと明記している。
  - MetricFlow の saved query には、入れ子の手段が無い。
  - Hightouch、Engage、Amplitude、dbt は、記載なし。
- Braze の規則では、チケットの背景にある 6 段の入れ子を表現できない。深さを 1 段に限る案は、実務の使い方と合わない。
- 参照元と参照先の population の違いを明文で扱うのは、Engage だけである。Engage は account 単位と user 単位の間の参照に専用の規則を持つ。
- Hightouch は、参照については記載が無い。ただし、Audience Overlaps と priority list では同じ population（Hightouch の parent model）を必須にしている。参照も同じ制約を持つと推測する。
- 参照先の定義を変えたときの伝わり方を書いているのは、dbt と Looker だけである。
  - dbt の `ref()` は既定で最新版を読み、`v=` で版を固定できる（`ref('m', v=2)`）。
  - Looker の PDT は、依存の上流から順に作り直される。
- CDP 系の 4 製品が書いているのは、データの変化による再評価だけである。参照先の定義を変えると最新の定義が伝わる、と読むのは推測である。
- 代わりに、CDP 系では依存一覧と削除時の保護が広く備わっている。
  - 依存一覧は、Braze の Messaging Use、Engage の Consumers、Amplitude の Used by、Hightouch の Usage（列と trait のみ）である。
  - 削除時の保護は、Braze の Segment Extension と Amplitude のアーカイブ必須である。
- SQL の形は、実体化したテーブルを読むか、CTE で展開するかに分かれる。
  - Braze の Segment Extension は事前計算した結果を読む。
  - dbt の ephemeral は CTE として展開する。
  - Looker の derived table は、CTE、インラインビュー、永続テーブル（PDT）のどれかになる。
  - pickset はコンパイラなので、dbt ephemeral と同じ CTE 展開が最も近い形である（推測）。

### パラメータ（T40 の判断材料）

- CDP 系の 4 製品に、型付きの引数を持つ再利用定義は無い。
- Hightouch の Audience テンプレートは、値を空欄にしておき、使うときに埋めさせる。作成後の Audience はテンプレートから独立する。テンプレートを直しても、作成済みの Audience には伝わらない。
- 空欄には名前も型の宣言も無い。型は空欄にした列から決まると推測する。
- Hightouch の trait テンプレートと sync テンプレートは逆で、作成後もテンプレートと連動する。同じ製品の中でも、複製と連動の 2 方式がある。
- 型で値を制限できる引数を持つのは、Looker の `parameter` だけである。`type`（`string`、`unquoted`、`date_time`、`yesno` など）と `allowed_value` を持つ。
- dbt の macro 引数にも `type` を書ける。ただし、文書と検証の警告にしか使われない。
- MetricFlow の saved query には、名前付きの引数が無い。実行時に替えられるのは `where`、`limit`、`order` などで、`metrics` と `group_by` は固定である。
- Looker では、templated filter や Liquid の parameter を使う derived table は永続化できない。値を引数で受ける定義は、事前計算と両立しにくいと推測する。

### 部品の置き場所

- 部品と完成形を区別する製品は、Hightouch（テンプレート）、Looker（`extension: required`、`hidden`）、dbt（`access`、ephemeral）、MetricFlow（saved query と export）である。
- CDP 系の Audience、segment、cohort は、部品と完成形を兼ねる。同じオブジェクトを他から参照しつつ、配信にも使う。

---

## 比較表

「記載なし」は、公式ドキュメントを確認したが該当する記述が見つからなかったことを表す。「不可」は、できないと明記されていることを表す。

| 観点 | Hightouch | Braze | Twilio Engage | Amplitude | dbt（ref と macro） | Looker | MetricFlow saved query |
|---|---|---|---|---|---|---|---|
| 参照の形 | Audience 名で参照（Audience membership） | 名前で参照（Segment Membership、Segment Extension） | 名前で参照（Part of an audience） | 名前で参照（cohort を条件に追加） | `ref()` は名前で参照。macro はコンパイル時に展開 | `${dt.SQL_TABLE_NAME}` で名前参照 | 名前で呼び出す。saved query 同士の参照は無い |
| 参照の向き | 含める・除外する | 含める・除外する（`doesn't include`） | 含める・除外する | 含める・除外する（`not part`） | 該当なし | 除外の専用構文は無い。SQL で書く | `where` の AND のみ（推測） |
| 循環と深さ | 記載なし | 入れ子を 1 段に制限して循環を防ぐ | 編集時に循環をエラーにする。深さは記載なし | 記載なし | `Found a cycle` で停止。macro の再帰上限は記載なし | 循環検出は記載なし。extends の連鎖は上限なし | 入れ子の手段が無い |
| population の違い | 記載なし。他機能は同じ population を必須とする | 記載なし | account と user の間で専用の規則あり | 記載なし | 該当なし | `bind_filters` は元の explore の列に限る | `group_by` は全 metric に共通の dimension に限る |
| 変更の伝わり方 | 記載なし。データの変化で再評価 | 記載なし。データの変化で更新。Extension は定期更新 | 編集で再計算。版の固定は記載なし | 再計算で反映。版の固定は記載なし | 既定は最新版。`v=` で版を固定できる | PDT は依存の上流から再構築 | 上流の build 後に export を実行 |
| SQL の形 | 記載なし | Extension は事前計算した表を読む | 計算済みの結果を読む（推測） | 記載なし | ephemeral は CTE。他は view か table | CTE、インラインビュー、PDT | export は table か view |
| パラメータ | テンプレートの空欄。型の宣言なし | 不可（`$start_date` のみ） | 記載なし | 記載なし | macro 引数と `var()`。型は文書用 | `parameter` に型と `allowed_value` | 名前付き引数なし。`where` などは実行時に変更可 |
| 部品の置き場所 | テンプレートを Audience と分ける | Extension が別オブジェクト | 区別なし（推測） | 区別なし（推測） | `macros/`、`access`、ephemeral | `extension: required`、`hidden` | export は葉ノードで参照不可 |

---

## 製品ごとの調査結果

### 1. Hightouch（Customer Studio）

出典:
- <https://hightouch.com/docs/customer-studio/audience-filters>
- <https://hightouch.com/docs/customer-studio/usage>
- <https://hightouch.com/docs/customer-studio/templates>
- <https://hightouch.com/docs/customer-studio/traits>
- <https://hightouch.com/docs/customer-studio/insights>
- <https://hightouch.com/docs/customer-studio/priority-lists>
- <https://hightouch.com/docs/customer-studio/audience-snapshots>
- <https://hightouch.com/docs/customer-studio/experiments>
- <https://hightouch.com/docs/customer-studio/subsets>

Hightouch の parent model は、pickset の population に当たる。以下では、引用の外では population と書く。

**参照の形**

Audience は、別の Audience を名前で参照できる。フィルタの種類表に次の行がある（audience-filters）。

> 「Audiences | Membership in another audience | Are included in VIP Members」
> 「Filter by audience or journey membership. Reuse an existing audience or a journey as a condition.」

usage にも「Audiences — Membership in another saved audience.」とある。参照先の定義を複製するという記述は無い。参照は名前による生きた参照だと推測する。

**参照の向き**

含めると除外するの両方がある（audience-filters）。

> 「Audience membership — filter by whether customers Are included in or Are not included in another audience. Use this to build on top of an existing segment or to exclude one.」

**循環と深さ**

Audience 参照の循環検出と深さの上限は、記載なし。深さの上限は、関係と event のフィルタにだけ書かれている（audience-filters）。

> 「Nested filtering supports up to three levels from the parent model.」

この上限は Audience 参照には及ばない。チケットの背景にある環境では入れ子が 6 段あり、上限 3 とは別物であることと整合する（推測）。

**population の違い**

Audience 参照で population が違う場合の扱いは、記載なし。他の機能では、同じ population を必須としている。

> 「Audience Overlaps can only be set up between audiences that use the same parent model.」（insights）
> 「All audiences in a priority list must use the same parent model.」（priority-lists）
> 「Select a template with a matching parent model.」（templates）

Audience 参照にも同じ制約があると推測する。

**変更の伝わり方**

Audience はデータの変化に合わせて再評価される（usage）。

> 「Hightouch reevaluates saved audiences as your source data changes, so customers can enter or leave the audience when they stop meeting its conditions.」

所属を固定したい場合は、Audience snapshots を使うよう案内している。参照先の版を固定する手段は、記載なし。参照されている Audience を削除するときの警告も、記載なし。依存の確認は、列と trait にだけ書かれている。

> 「To see which audiences and syncs reference a column before you delete it, check the column's Usage.」（usage）
> 「Before changing a shared calculation, check the Usage tab to see which workflows depend on it.」（traits）

**SQL の形**

Audience 参照がサブクエリ、CTE、実体化した表のどれになるかは、記載なし。所属の履歴を持つ表 `hightouch_planner.audience_membership` はある（audience-snapshots）。ただし、これを使うと書かれているのは audience membership trait だけである（traits）。

> 「Membership status comes from each audience's most recent snapshot. A snapshot is taken every time an audience syncs」

テンプレートは、生成された SQL を表示できる（templates）。「Select View SQL from the ... menu to inspect the generated query.」

**パラメータ**

Audience テンプレートは、値を空欄にしておき、使うときに埋めさせる（templates）。

> 「Leave fields blank when marketers should provide the value each time they use the template.」
> 「leave the inactivity window blank so marketers choose the right number of days when they apply it.」
> 「Fill in any required blanks, highlighted in blue.」

空欄には名前も型の宣言も無い。型は空欄にした列から決まると推測する。1 つの Audience に複数のテンプレートを適用でき、条件が足し合わされる。

> 「You can apply more than one template to the same audience. Hightouch adds the conditions from each template to the audience builder」

作成した Audience は、テンプレートから独立する（templates）。

> 「Audience and journey templates give a new object its starting configuration. Once the object is created, it's independent of the template.」

sync テンプレートと trait テンプレートは、逆に作成後も連動する。

> 「Syncs created from a sync template stay linked to it. When you change a locked field on the template, Hightouch applies that change to every sync derived from it.」（templates）
> 「Changes to a template update the shared calculation for every trait created from it. Each trait keeps its own filters.」（traits）

trait テンプレートの例は「30-day, 90-day, and 12-month purchase value」である。計算は共有し、期間だけを trait ごとに替える形になっている。ほかに、Audience を複製する「Make a copy」がある（usage）。

> 「This creates a copy you can rename and adjust without affecting the original」

**部品の置き場所**

テンプレートは Audience と区別される（templates）。

> 「A template is a starting point, not a saved audience or a running campaign. When someone uses a template, they create a new audience, sync, or journey from its configuration.」

テンプレートは「Customer Studio > Templates > Audience templates」に置かれ、Audience とは別の画面にある。テンプレートのまま件数を確認できる（「Select Calculate size to see how many members the template resolves to.」）。一方、Audience 参照で使う部品と、配信する完成形の Audience は区別されない。

**関連する機能**

- priority list は Audience の優先順位を決める機能で、再利用の仕組みではない。「Each audience can belong to only one priority list. If you need an audience in a second list, create a duplicate audience.」（priority-lists）
- Experiments（旧 Splits）は、1 つの Audience の所属者をランダムに分ける機能である（experiments）。
- subsets は、ガバナンス設定による行単位の基底フィルタである（subsets）。

---

### 2. Braze

出典:
- <https://www.braze.com/docs/user_guide/audience/segments/segmentation_filters>
- <https://www.braze.com/docs/user_guide/engagement_tools/segments/creating_a_segment/>
- <https://braze.com/docs/user_guide/audience/segments/managing_segments>
- <https://www.braze.com/docs/user_guide/engagement_tools/segments/segment_extension>
- <https://www.braze.com/docs/user_guide/engagement_tools/segments/sql_segments/>
- <https://www.braze.com/docs/user_guide/audience/segments/troubleshooting>

**参照の形**

名前で参照する方法が 2 つある。どちらもフィルタの「Segment or CSV membership」分類に属する。

1. Segment Membership フィルタ。「Allows you to filter based on segment membership anywhere that filters are used」（segmentation_filters）
2. Segment Extension フィルタ。「From the Braze Segment Extension filter list, choose the Segment Extension you wish to include or exclude in this segment.」（segment_extension）

入れ子にしたい場合、Braze は定義の再作成を勧めている（segmentation_filters）。「Instead, recreate the segment you're trying to include using the same filters.」

**参照の向き**

含めると除外するの両方がある。

> 「choose the Segment Extension you wish to include or exclude」（segment_extension）
> 「When referencing your Segment Extension in your segment, select `doesn't include` to invert the result.」（sql_segments）

除外のグループは、常に「AND NOT」で結ばれる（creating_a_segment）。

**循環と深さ**

入れ子を 1 段に制限し、それによって循環を防ぐ（segmentation_filters）。

> 「segments already using this filter cannot be further included or nested into other segments」
> 「this may create a cycle where Segment A includes Segment B, which then tries to include Segment A again.」

managing_segments にも、このフィルタを使うセグメントは「can't be referenced by other segments」とある。Segment Extension には数の上限がある。「There is a default allotment of 50 active Segment Extensions per workspace at a particular time.」（segment_extension）

**population の違い**

workspace をまたぐ参照の規則は、記載なし。

**変更の伝わり方**

通常のセグメントはリアルタイムで更新される。「Segments update in real-time as data changes.」（creating_a_segment）所属の履歴は持たない（「Braze does not store per-user segmentation history」、segmentation_filters）。

Segment Extension は定期的に更新される（segment_extension）。

> 「you can select the frequency at which this segment extension will refresh: hourly, daily, weekly, or monthly.」

依存の一覧と削除時の扱いが書かれている。

- 各セグメントの Messaging Use 欄に、使われている場所が並ぶ。「such as within other segments, campaigns, and Canvases.」（managing_segments）
- セグメントをアーカイブすると、使う側も一緒にアーカイブされる。「Note that this will also archive any campaigns or Canvases that use that segment.」（managing_segments）
- Segment Extension は、使われている間はアーカイブできない。「Before you can archive a Segment Extension, you need to remove it from all active messaging.」（segment_extension）

版の固定は、記載なし。

**SQL の形**

Segment Extension は、事前計算した結果を読む（sql_segments）。

> 「Braze stores daily counts for each user in an internal counts table」
> 「Braze evaluates your segment membership criteria against the entire accumulated counts table.」

通常のセグメントはリアルタイムで評価されると推測する。

**パラメータ**

再利用定義に値を渡す手段は、記載なし。SQL Segment Extension には `$start_date` という時刻の変数がある（「filter with `$start_date` on your time column」、sql_segments）。これはシステムが与える値で、利用者が渡す引数ではない。

**部品の置き場所**

Segment Extension は、セグメントとは別のオブジェクトである。専用の画面と数の上限を持つ。通常のセグメントは、部品と完成形を兼ねる（推測）。

---

### 3. Twilio Engage（Segment）

出典:
- <https://www.twilio.com/docs/segment/engage/audiences>
- <https://www.twilio.com/docs/segment/engage/audiences/account-audiences>
- <https://www.twilio.com/docs/segment/engage/audiences/computed-traits>
- <https://www.twilio.com/docs/segment/unify/product-limits>
- <https://www.twilio.com/docs/segment/engage/faqs>

segment.com/docs は取得できなかった。Segment の公式ドキュメントの移転先である twilio.com/docs/segment を根拠にした。

**参照の形と向き**

Audience は、別の Audience を名前で参照できる。含めると除外するの両方がある（audiences）。

> 「You can include or exclude profiles based on their membership in other audiences」
> 「you use existing audiences as criteria for creating new audiences」

条件の名前は「Part of an audience」である（account-audiences）。computed trait も名前で参照できる（「You can also use computed traits in an audience definition.」、audiences）。

**循環と深さ**

循環は編集時に検出され、エラーになる（audiences の FAQ 節）。

> 「The audience would create a cycle by referencing another audience」
> 「ensure that the audiences do not reference each other in their conditions.」

深さの上限は、記載なし。product-limits にも入れ子の項目は無い。

**population の違い**

account 単位と user 単位の Audience の間に、専用の規則がある（account-audiences）。

> 「account-level audience membership is available in user-level audiences through the "Part of an audience" condition.」
> 「Account-level traits are not available in the user-level audience builder.」

account 単位の Audience で user 単位のデータを使うときは、量化子を選ばせる。

> 「you can specify `None of the users`, `Any users`, or `All users`.」

population が違う参照に、件数の量化子を付けて意味を決める形である。space をまたぐ参照は、記載なし。

**変更の伝わり方**

Audience を編集すると、再計算のタスクが作られる（「editing an audience creates a new backfill task.」、audiences）。依存する Audience は Consumers タブで確認できる。

> 「This tab lists all dependent audiences」（audiences）

計算の周期は 2 種類ある。

> 「By default, Segment creates all audiences as real-time computations.」（audiences）
> 「Segment computes account-level audiences roughly every eight hours」（account-audiences）

参照先を編集・削除したときに参照元がどうなるかは、記載なし。版の固定も、記載なし。

**SQL の形**

Audience は、リアルタイム計算かバッチ計算のどちらかで、作成後に切り替えられない（audiences）。

> 「It's not possible to edit an audience to convert it from real-time to batch, or vice-versa.」

参照先の所属は、計算済みの結果を読むと推測する。

**パラメータ**

再利用定義に値を渡す手段は、記載なし。「Suggested Predictive Audiences」は既製のテンプレートで、引数を持たない（<https://www.twilio.com/docs/segment/unify/traits/predictions/suggested-predictive-audiences>）。

**部品の置き場所**

部品専用の型は、記載なし。Audience と computed trait は、部品と完成形を兼ねる（推測）。

---

### 4. Amplitude

出典:
- <https://amplitude.com/docs/analytics/define-cohort>
- <https://amplitude.com/docs/analytics/behavioral-cohorts>
- <https://amplitude.com/docs/analytics/compare-cohorts>
- <https://amplitude.com/docs/faq/limits>
- <https://amplitude.com/docs/data/sync-cohorts-with-destinations>
- <https://amplitude.com/docs/admin/account-management/portfolio>

**参照の形と向き**

cohort の定義に、別の cohort を条件として足せる。含めると除外するの両方がある（define-cohort）。

> 「When you use **+ Add** to add components to your cohort, you can specify inclusion or exclusion.」
> 「Select did not for events, user properties, and propensities; not part for cohorts」

参照している側の cohort は、Used by タブに並ぶ（「Other cohorts that reference this cohort in their definition.」、compare-cohorts）。

**循環と深さ**

循環検出と深さの上限は、記載なし。書かれている上限は、プランごとの behavioral cohort の数と、期間の 3 年だけである。

**population の違い**

project をまたぐ参照は、記載なし。

**変更の伝わり方**

Used by タブは、変更やアーカイブの影響を避けるためにあると書かれている（compare-cohorts）。

> 「unintended consequences when modifying or archiving cohorts that Amplitude actively uses」
> 「To delete a cohort, archive it first.」

cohort は、チャートの生成時か手動の更新で再計算される（behavioral-cohorts）。

> 「the segmented cohort automatically recomputes whenever the chart generates.」

入れ子にした cohort の変更が参照元にどう伝わるかは、記載なし。版の固定も、記載なし。

**SQL の形**

所属をその場で計算するか、保存するかは、記載なし。

**パラメータ**

再利用定義に値を渡す手段は、記載なし。期間は「a range between two specific dates or a dynamic range」から選ぶ（define-cohort）。これは定義の中の固定値である。

**部品の置き場所**

部品と完成形の区別は、記載なし。同じ cohort が、チャートのフィルタ、他の cohort の条件、配信先への同期のすべてに使われる（推測。Used by タブの一覧から）。

---

### 5. dbt（`ref()` と macro）

出典:
- <https://docs.getdbt.com/reference/dbt-jinja-functions/ref>
- <https://docs.getdbt.com/docs/build/jinja-macros>
- <https://docs.getdbt.com/docs/build/materializations>
- <https://docs.getdbt.com/docs/mesh/govern/model-versions>
- <https://docs.getdbt.com/docs/mesh/govern/model-access>
- <https://docs.getdbt.com/reference/resource-properties/arguments>
- <https://docs.getdbt.com/reference/dbt-jinja-functions/var>
- <https://docs.getdbt.com/docs/build/project-variables>
- <https://raw.githubusercontent.com/dbt-labs/dbt-core/v1.8.0/core/dbt/compilation.py>

**参照の形**

`ref()` は、model を名前で参照し、依存関係を作る（ref）。

> 「Returns a Relation for a model, seed, or snapshot … Creates dependencies between the referenced node and the current model … Compiles to the full object name in the database.」

macro は、コンパイル時に SQL の文字列として展開される。jinja-macros の例では、`cents_to_dollars('amount')` が `(amount / 100)::numeric(16, 2)` にコンパイルされる。展開を明言する文は無く、例からの推測である。

**参照の向き**

含める・除外するの区別は無い。SQL を書く側が決める。

**循環と深さ**

依存グラフに循環があると、コンパイル時に止まる。docs には文言が無く、dbt-core のソース（`compilation.py`、v1.8.0）にある。

```python
raise RuntimeError("Found a cycle: {}".format(cycle))
```

循環は `" --> "` で連結して表示される。同じ関数が saved query もグラフに加えている。macro の再帰の上限は、記載なし。

**変更の伝わり方**

`ref()` は既定で最新版を参照する。`v=` で版を固定できる（ref、model-versions）。

> 「If the `version` argument is not supplied to a `ref` of a versioned model, the latest version is [used]. This has the benefit of automatically incorporating the latest changes of a referenced model, but there is a risk of incorporating breaking changes.」
> 「By default, the `ref` resolves to the latest version (as declared by that model's maintainer), but you can also `ref` a specific version of the model, with a `version` keyword.」

例は `ref('dim_customers', v=2)` である。contract を使うと、列名や型の意図しない変更を検出できる（model-versions）。

> 「If you're making these changes intentionally, you should create a new model version.」

**SQL の形**

materialization で決まる（materializations）。

> 「`ephemeral` models are not directly built into the database. Instead, dbt will interpolate the code from an ephemeral model into its dependent models using a common table expression (CTE).」

ephemeral の CTE 名には `__dbt__cte__` が前に付く。ephemeral には制約がある（「You cannot select directly from this model.」）。view と table は、実行ごとに `create view as` か `create table as` で作り直される。

**パラメータ**

macro は、位置引数とキーワード引数を取り、既定値を書ける（jinja-macros）。例は `{% macro cents_to_dollars(column_name, scale=2) %}` である。引数の `type` は、文書と検証の警告にしか使われない（arguments）。

> 「When set to `false`, `type` is only used for documentation purposes and there are no restrictions on the values you can specify.」

`validate_macro_args`（v1.10 以降）を有効にしても、`type` の書式が違うと警告が出るだけである。実行時の値は型検査されないと推測する。

project 変数は `var()` で読み、`--vars` で上書きできる（var、project-variables）。

> 「The `--vars` argument accepts a YAML dictionary as a string on the command line.」

例に出る値は、リスト、整数、文字列で書いた日付（`start_date: '2016-06-01'`）である。日付型は、記載なし。

**部品の置き場所**

macro は `macros` ディレクトリに置く。model には参照できる範囲を設定できる（model-access）。

> 「private: Referenceable by Same group / protected: Referenceable by Same project (or installed as a package) / public: Referenceable by Any group, package, or project」

範囲を破ると、「which is not allowed because the referenced node is private to the finance group.」というエラーになる。

---

### 6. Looker（LookML）

出典:
- <https://docs.cloud.google.com/looker/docs/derived-tables>
- <https://docs.cloud.google.com/looker/docs/sql-experts-derived-tables>
- <https://docs.cloud.google.com/looker/docs/templated-filters>
- <https://docs.cloud.google.com/looker/docs/filter-expressions>
- <https://docs.cloud.google.com/looker/docs/reference/param-field-parameter>
- <https://docs.cloud.google.com/looker/docs/reference/param-field-filter>
- <https://docs.cloud.google.com/looker/docs/reference/param-explore-sql-always-where>
- <https://docs.cloud.google.com/looker/docs/creating-ndts>
- <https://docs.cloud.google.com/looker/docs/reusing-code-with-extends>
- <https://docs.cloud.google.com/looker/docs/reference/param-explore-extension>
- <https://docs.cloud.google.com/looker/docs/reference/param-field-hidden>

cloud.google.com/looker/docs の URL は、docs.cloud.google.com へ転送される。上は転送先の URL である。Looker には、名前付きの Audience に当たる機能が無い。近いものは、derived table、`filter` と `parameter` のフィールド、`sql_always_where` である（推測）。

**参照の形**

derived table は、別の derived table を名前で参照できる（derived-tables）。

> 「It is possible to reference one derived table in the definition of another, creating a chain of cascading derived tables.」

構文は `${derived_table_or_view_name.SQL_TABLE_NAME}` である。derived table の中に CTE を直接書くことは勧めていない。

> 「Using CTEs with DTs creates nested `WITH` statements that can cause PDTs to fail without warning.」

**参照の向き**

除外の専用構文は無い。templated filter の否定は、開発者が SQL で書く（templated-filters）。例は `NOT ({% condition order_region %} order.region {% endcondition %})` である。利用者が入力するフィルタ式には否定がある（`-FOO`、filter-expressions）。

**循環と深さ**

derived table の循環検出は、記載なし。extends の連鎖に上限は無い（reusing-code-with-extends）。

> 「You can also chain together as many extends as you'd like.」

**population の違い**

native derived table の `bind_filters` は、元の explore の列に限られる（creating-ndts）。

> 「The `to_field` must be a field from the underlying `explore_source`.」

**変更の伝わり方**

依存する永続テーブル（PDT）は、上流から順に作り直される（derived-tables）。

> 「In the case of cascading PDTs, this means rebuilding all the derived tables in the cascade, starting at the top.」
> 「Looker will build any table that is required to answer a query, all the way up the chain of dependencies.」

定義を変えて本番に反映すると、古いテーブルは期限切れになる。次に問い合わせたときに作り直される。

**SQL の形**

derived table は、CTE かインラインビューとして SQL に入る（sql-experts-derived-tables）。

> 「Looker uses this SQL `SELECT` statement in the generated SQL as either a CTE or an inline view.」

PDT は、データベースの作業用スキーマに書き込まれる。templated filter や Liquid の parameter を使う derived table は、永続化できない（templated-filters）。

> 「Persistence is not supported for derived tables that use templated filters or Liquid parameters.」

**パラメータ**

`parameter` は、型と許す値の一覧を持てる（param-field-parameter）。個別に説明される型は `string`、`yesno`、`unquoted`、`date_time` である。

> 「If you want to limit the specific values that a user can choose from, use allowed_value.」

制約もある。1 つの parameter で選べる値は 1 つだけである。`unquoted` は英字、数字、`_`、`.`、`$` に限られる。

parameter と templated filter は、SQL への入り方が違う（templated-filters）。

- `{% parameter %}` は、値をそのまま SQL に入れる。
- `{% condition %}` は、論理式を入れる。「Templated filters insert values as logical statements」

templated filter では、日付の範囲のような柔軟な入力を Looker が SQL に変換する。

**部品の置き場所**

`extension: required` を付けた explore や view は、単独では使えず、利用者にも見えない（reusing-code-with-extends）。`hidden: yes` は、フィールドを選択欄から隠す（param-field-hidden）。ただし、権限の機能ではない。

> 「Hidden fields can still be accessed in the UI if they are manually added to the URL」

---

### 7. MetricFlow の saved query

出典:
- <https://docs.getdbt.com/docs/build/saved-queries>
- <https://docs.getdbt.com/docs/use-dbt-semantic-layer/exports>
- <https://docs.getdbt.com/docs/build/metricflow-commands>
- <https://docs.getdbt.com/docs/build/ref-metrics-in-filters>
- <https://raw.githubusercontent.com/dbt-labs/dbt-semantic-interfaces/main/dbt_semantic_interfaces/protocols/saved_query.py>
- <https://raw.githubusercontent.com/dbt-labs/dbt-semantic-interfaces/main/dbt_semantic_interfaces/validations/saved_query.py>

**参照の形**

saved query は、よく使う問い合わせを名前で保存する（saved-queries）。

> 「Saved queries are a way to save commonly used queries in MetricFlow. … Saved queries are nodes and visible in the dbt DAG.」

呼び出しは `dbt sl query --saved-query <name>` である。

**参照の向きと循環**

`query_params` が持つのは `metrics`、`group_by`、`where`、`order_by`、`limit` だけである（protocols/saved_query.py）。別の saved query を参照する項目は無い。そのため、saved query 同士の入れ子と循環は起こらないと推測する。`where` は文字列のリストで、AND で結ばれると推測する。除外の構文は無い。

export は、`ref()` で参照できない（exports）。

> 「No, you won't be able to reference an export using `ref`. Exports are treated as leaf nodes in your DAG.」

**population の違い**

複数の metric を使うと、`group_by` と `where` は共通の dimension に限られる（saved-queries）。

> 「If you use multiple metrics in a saved query, then you will only be able to reference the common dimensions these metrics share in the `group_by` or `where` clauses.」

**変更の伝わり方**

上流の model を build すると、下流の saved query も実行される（exports）。

> 「When you run a build job, any saved queries downstream of the dbt models in that job will also run.」

版の固定は、記載なし。

**SQL の形**

export は、saved query の結果を table か view に書き出す（saved-queries、exports）。

> 「Options include table or view currently and cache in the near future.」

**パラメータ**

名前付きの引数は、記載なし。実行時に替えられる項目は決まっている（metricflow-commands）。

> 「When querying saved queries, you can use parameters such as `where`, `limit`, `order`, `compile`, and so on. However, keep in mind that you can't access `metric` or `group_by` parameters in this context.」

`where` には、`{{ Dimension('user__ds', 'DAY') }}` や `{{ TimeDimension(...) }}` などの Jinja テンプレートを書ける。

**部品の置き場所**

saved query は再利用する定義で、export はその出力である。1 つの saved query に複数の export を持てる（exports）。export は葉ノードで、他から参照できない。

---

## 分からなかったこと

1. Hightouch で、population が違う Audience を参照できるか。他機能では同じ population を必須としているが、Audience 参照の記述は無い。
2. Hightouch で、Audience 参照が SQL のどの形になるか。所属の snapshot 表は存在するが、参照がそれを読むかは書かれていない。
3. Hightouch で、Audience 参照の循環をどう防ぐか。チケットの背景にある環境では入れ子が 6 段あった。この深さで循環の検査があるかは、公開文書からは確定できない。
4. Hightouch のテンプレートの空欄に、型の制約や値の一覧を付けられるか。
5. Amplitude で、入れ子にした cohort の変更が参照元にいつ反映されるか。
6. Engage と Braze で、参照先を削除したときの参照元の扱い。Braze は通常のセグメントのアーカイブが使う側に波及すると書いているが、使う側が別のセグメントの場合は書いていない。
7. Braze と Amplitude の引用は、取得ツールの制限で長い文の一部を切り出している。仕様の根拠に使う前に、原文で前後を確認する必要がある。Looker の引用のうち、要約が依拠する 3 つ（永続化の制約、CTE かインラインビュー、extends の連鎖）は原文と一致することを確認した。
