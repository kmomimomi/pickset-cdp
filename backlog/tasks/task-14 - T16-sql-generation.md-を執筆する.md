---
id: TASK-14
title: T16 sql-generation.md を執筆する
status: Done
assignee: []
created_date: '2026-12-26T18:16:19Z'
updated_date: '2026-12-26T18:42:06Z'
field_updated_at:
  labels: '2026-12-26T18:38:55.625Z'
  content: '2026-12-26T18:42:06.042Z'
labels:
  - wayfinder:task`（HITL）
milestone: m-3
dependencies:
  - TASK-7
  - TASK-18
  - TASK-29
  - TASK-40
  - TASK-51
  - TASK-61
  - TASK-62
  - TASK-63
  - TASK-64
  - TASK-8
  - TASK-9
  - TASK-10
  - TASK-11
  - TASK-12
references:
  - 仕様書
decisions:
  - decision-91
ordinal: 14000
workflow_history:
  - at: '2026-12-26T18:16:20Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

決定チケットの結論を `docs/spec/sql-generation.md` 1 文書にまとめる。書式は既存の `segment-spec.md` / `semantic-model.md` に揃える（Table of Contents を先頭に置き、節ごとに Schema / Important Notes / Examples を並べる）。

想定する目次:

1. コンパイル方針（不変条件: すべてのノードは `population_key` の重複なし集合を表す）
2. 3 層構造
3. 識別子
4. 属性サブセグメント
5. 集約サブセグメント
6. 到達グラフと JOIN 導出
7. 述語と op の対応表
8. 時点式と絶対日付
9. 集合式
10. エスケープハッチの挿入位置
11. 最適化の許容範囲
12. Complete Example（`segment-spec.md` の Complete Example と同じ入力に対する生成 SQL）

あわせて `segment-spec.md` / `semantic-model.md` / `CONTEXT.md` の改修を反映する。各決定チケットで文言が決まっているはずである。`output-contract.md` は Out of scope なので触らない。

---
元ファイル: `docs/wayfinder/tickets/T16-write-sql-generation.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 決定チケットの結論を docs/spec/sql-generation.md にまとめる
- [x] #2 書式を segment-spec.md / semantic-model.md に揃える
- [x] #3 segment-spec.md / semantic-model.md / CONTEXT.md の改修を反映する
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

docs/spec/sql-generation.md を全12節で執筆した。タイトルは「SQL生成の正規形」にした。

- 仕様だけを書くリファレンスにする。決定の理由やチケット番号は書かない。
- segment-spec.md の Complete Example の反映漏れ2件を直した。
- 716行なのでファイルは分割しない。
- Addendumで key_ 列とメトリック列のハッシュ入力を追記した。a_ と s_ の入力は、この時点では決まらなかった。

### Resolution

`docs/spec/sql-generation.md` を全12節で執筆した。想定目次はそのまま採用し、タイトルは範囲の広さに合わせて「SQL生成の正規形」に変更した（旧スタブは「生成SQLの形と識別子」）。節ごとの構成（Schema / Important Notes / Examples）は `segment-spec.md` の慣習に倣い、必要な節にだけ付けた。

執筆前に次の方針をユーザーと確認した。

- 仕様書はDiátaxisのReferenceに徹する。決定の背景・理由・決定チケット番号・用語集への論拠引用・前提の保証強度は書かず、確定した仕様だけを断定的に書く
- 執筆中に見つかった反映漏れはT16の作業内で直す

この方針に基づき、`segment-spec.md` のComplete Exampleに2件の反映漏れを見つけて修正した。`relationships` への `cardinality` 欠落と、`rental_count` メトリックの `default_value` 欠落である。後者は、2つ目のサブセグメント（直近30日のレンタル0回）が未修正のままだと構造的に空集合になる実質的な不具合だった。

Opusモデルのsubagentによる査読を実施した。6節のSQL例がT7の命名規則に従っていなかった点、5節の例が明細の本数ぶん注文金額を二重計上していた点、内容決定的なハッシュを異なる中身の例で使い回していた点など、複数の指摘を受けて修正した。

ファイル分割はしていない。716行で、既存の `segment-spec.md`（529行）の1.35倍程度の分量に収まっている。

#### Addendum（T19（TASK-17）作業中に見つかった欠けを補った）

`sql-generation.md`の「識別子」節は、`key_<物理列名>_<hash6>`等の**対象と形**は示していたが、ハッシュに何の文字列を入れるかという**入力の正規化**を示していなかった。節末尾の「ハッシュ値は説明用の仮の値であり、実装が計算する値とは一致しない」という注記は、この欠落を認識した上での回避線だったと考えられる。

T19がGolden caseの期待SQLを作る過程で、`key_MEMBER_ID_281814`（本文の例）が実際に`sha256("MEMBER_ID")`の先頭6桁と一致することを確認し、同様に`count_RENTAL_ID_616e21`が`sha256("COUNT(RENTAL_ID)")`の先頭6桁と一致することを確認した。つまり本文の主要な例は、実は仮の値ではなく、この2つについては具体的な正規化から計算された値だった。この2つを「識別子」節に正典として書き足した。

`a_<hash8>`（事前集約サブクエリ）と`s_<attr|agg>_<hash8>`（サブセグメントのCTE）は、対応する具体的な正規化が本文のどこにも無く、今回も規範化できなかった。T19はこのセッション限りの正規化（各ノードの内容を表す文字列のハッシュ）でgolden fileを作ったが、将来の実装がこれと byte 一致させるには、実装時に同じ正規化を採用する必要がある。この欠けは残る。

判断の全文は T19 の Resolution（TASK-17） にある。
<!-- SECTION:FINAL_SUMMARY:END -->
