---
id: TASK-16
title: T18 観点軸と Golden / Negative ケースを追加する
status: Done
assignee: []
created_date: '2026-12-26T18:16:20Z'
updated_date: '2026-12-26T18:42:06Z'
field_updated_at:
  labels: '2026-12-26T18:38:56.407Z'
  content: '2026-12-26T18:42:06.812Z'
labels:
  - wayfinder:grilling
milestone: m-3
dependencies:
  - TASK-51
  - TASK-15
references:
  - テストケースと-golden
decisions:
  - decision-93
ordinal: 16000
workflow_history:
  - at: '2026-12-26T18:16:21Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`test-cases.md` の「2. 観点（テスト軸）」「3. Golden cases」「4. Negative cases」を、到達を許した仕様に合わせて拡張する。

やること:

- 軸を足す

  | 追加する軸 | 値域 |
  | --- | --- |
  | 到達の段数 | なし / 1 ホップ / 多段 |
  | 時点解決 | あり / なし |
  | 到達列の参照位置 | 述語の左辺 / 述語の右辺 / メトリック式 |

- Golden ケースを足す（到達列で絞る集約サブセグメント、SCD 時点解決、多段キー解決、`id` と `name` が異なるデータセットのメトリック式）
- Negative ケースを足す。T5 到達に伴う検査の追加と番号体系を決める（TASK-51） で追加した検査に 1:1 で対応させる
- 「5. 空けたままにするセル」を更新する。経路の複数性は検査が付くので削る。新たに空けるセルがあれば足す
- 軸 H の説明文を、確定した既定値規則に合わせて書き直す

T22 経路の形 5 パターンをテストケースに追加する（TASK-21） と同じ節を編集する。T22 は「経路の形」の軸を足すので、上の「到達の段数」と重なる。軸を 1 本にまとめるか 2 本に分けるかは、先に着手した側が決めて相手のチケットに書き戻す。

---
元ファイル: `docs/wayfinder/tickets/T18-add-axes-and-cases.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 到達の段数、時点解決、到達列の参照位置の観点軸を足す
- [x] #2 到達を使う Golden ケースを足す
- [x] #3 T5で追加した検査に1:1で対応する Negative ケースを足す
- [x] #4 「5. 空けたままにするセル」を更新する
- [x] #5 軸Hの説明文を確定した既定値規則に合わせて書き直す
- [x] #6 「到達の段数」と「経路の形」の軸を1本にするか2本にするかを決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

観点軸K、L、Mと、Golden ケース G25〜G33 を追加した。

- 「到達の段数」と「経路の形」は2本に分ける。段数だけでは経路の向きや形を表せないためである。
- メトリックを3本追加した。
- Negative ケースは新しいIDを作らず、N24〜N26を実際のデータセット名で書き直した。
- 「空けたままにするセル」は更新不要だった。

### Resolution

**モデルの穴を1つ見つけた。** T11 属性サブセグメントの正規形を決める（TASK-9）がT18に申し送った「population起点の一側への到達のみ」のGoldenケースを書くには、`dim_members`から一側へ辿って到達できるデータセットが要るが、T17が追加した5データセットには無かった。T17（TASK-15）を一時的にreopenし、`dim_prefecture`（`PREFECTURE_ID`, `PREFECTURE_NAME`, `REGION`）と`dim_members.PREFECTURE_ID`をAddendumで追加してから、再度closeした。

**軸「到達の段数」と「経路の形」は2本のまま分ける。** T18が先に着手したので、この場で決めてT22（TASK-21）に書き戻した。「到達の段数」（なし／1ホップ／多段）は粗い分類、「経路の形」（`(N:1)*`等）はその「多段」を向き・形で細分する軸である。多段の中でも「ずっと一側へ」と「多側へ辿ってから一側へ辿る」で形が違い、段数だけでは表せない。

**軸を3本足した。** `test-cases.md`の「2. 観点（テスト軸）」に軸K（到達の段数）・L（時点解決）・M（到達列の参照位置）を追加した。

**軸Hの説明文を書き直した。** 「`sql-generation.md`が確定次第反映」という保留の文言を削り、C2（TASK-2）で確定した規則（`default_value`宣言の有無だけで0行キーの残留が決まる）を直接書いた。参照が`G14/G15`になっていた誤りも`G6/G7`に修正した。

**新規メトリックを3本追加した。** `rental_line_count`（`fact_rental_lines`）、`rental_line_price_total`（`fact_rental_lines`、`dim_titles_history`への到達列参照）、`payment_count`（`fact_payments`）。いずれも新設データセットを使うGolden caseのためにT17（TASK-15）がT18に送っていたもの。

**Golden ケースを9行足した（G25〜G33）。** 対応表は次のとおり。

| ID | 満たす申し送り |
| --- | --- |
| G25 | T2（TASK-18）案B: 修飾あり・起点自身を明示 |
| G26 | T11（TASK-9）: population起点の一側への到達のみ |
| G27 | T2（TASK-18）案D: population起点の多側への到達 |
| G28 | T11（TASK-9）: 一側への到達と多側への到達の混在 |
| G29 | 多段キー解決（単独。他の軸と混ぜない最小例） |
| G30 | T2（TASK-18）案C: 右辺が到達列／SCD時点解決 |
| G31 | T2（TASK-18）案E: 集約サブセグメントからpopulationへの一側への到達 |
| G32 | `id`/`name`分離のメトリック式 |
| G33 | 軸M「到達列の参照位置:メトリック式」 |

**Negative ケースの概要を3行具体化した（新規IDは無し）。** N24・N25・N26を、本セクションのテスト用semantic modelの実際のデータセット名（`fact_rental_line_events`, `fact_rental_lines`, `fact_rental_progress`, `fact_payments`）で書き直した。N15はT22（TASK-21）が担当するため触れていない。

**「5. 空けたままにするセル」の更新は不要だった。** 「経路の複数性」の行はT5（TASK-51）が既に削除済み。新しい追加も見当たらなかった。

#### 前提（Resolution）

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| `dim_members`から一側へ辿って到達できるデータセットがT17の追加分には無い | `test-cases.md`（T17時点の内容）とT17 Resolutionの一覧を直接確認した | 検査で保証される（本文を直接確認した） |
| T2案E（一側への到達を集約述語に含める）とB（`intersect`で分ける）はどちらも正規化されず、両方許容される | T14（TASK-12）「T1・T2からの申し送り」表 | 検査で保証される（本文を直接確認した） |
| メトリック式が参照できる経路は一側へのホップ（N:1）のみ | T4（TASK-40）決定5 | 未検査。対応する検査（semantic-model検査12）の実装は無い |
| 「空けたままにするセル」から「経路の複数性」の行は既に削除済みである | T5（TASK-51） Resolution | 検査で保証される（本文を直接確認した） |
<!-- SECTION:FINAL_SUMMARY:END -->
