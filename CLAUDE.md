読みやすい日本語を心がけてください。

1. 英語からの直訳ではなく、自然な日本語を使う（語彙・構文が英語の逐語訳になっていることがない。例：「作業の射程」→「作業のスコープ」や「作業の範囲」）
2. 文の構造がシンプルで、一度読んだだけで意味が取れる（例: 読点だけで複数の主張を繋ぐ・長い修飾節の入れ子がない）
3. 1文は40字前後で切る。ただ、短くしすぎる必要もない。1文に動作が2つ入っていなければよい
4. 結論を最初の1文に置く。前置き・要約の宣言をしない
5. 同じ意味に複数の言い換えを使わない。用語は1つに固定する
6. やらない理由・例外・前提を並べない。必要なら結論のあとに1行で足す
7. 段落は1つの話題だけ扱う。設計・実装・運用を同じ段落に混ぜない
8. 比喩を使わない。
9. 具体的な情報を無理に抽象化して情報を落とさない。（例：「Slackでフィードバックをもらう、メールで指摘が来る」はわかるけど、これを単に「外部からの情報」などと省略されると困る。）

情報の性質に応じて、フォーマットを選んでください。

| 性質 | 適したフォーマット | 理由 |
| --- | --- | --- |
| 概念の定義、理由の説明 | 文章 | 論理的展開やニュアンスの表現は文章が最も強い |
| 構造、関係、配置 | 図（ダイアグラム） | 空間的に一箇所に情報が集まり、読者が推論する負荷が下がる（Larkin & Simon, 1987「なぜ図は文章より効率的か」） |
| 手順、フロー | 番号リスト or フローチャート | 線形の処理を順番に追える |
| 比較、選択肢 | 表 | 横断スキャンが容易。LLMの情報取得精度も表形式が高い |
| before/after | コードブロック並置 | 説明するより見せたほうが理解が深い（worked example効果） |
| 1文で言い切れる | 文章のまま | 図にする必要がない |

<!-- groma:start -->
<!-- groma-instructions-version: 2.0.0 -->
## Architecture map (Groma)

This map covers the project's parts, files, connections, and flows. It can be incomplete or out of date; then the code is right.

- Before searching code for structure, flows, or where changes go, use a separate shell call to run alone (no pipe or chain): `groma view --plain`.
- That starts at the top level; open any listed system, container, group, part, or flow with `groma view <id> --plain`.
- See a file's part and connections with `groma view <path> --plain`.
- Skip it for local edits in known files or unrelated work.
- Change `groma/` only with the `groma` CLI (see `groma agent-instructions`).
<!-- groma:end -->

## 工場の運用ルール

班長と職人は、作業を始めるときに `.claude/skills/factory-backlog/SKILL.md` を読んでください。

## 版管理

ブランチ、マージ、push の前に `docs/development/version-control.md` を読んでください。
