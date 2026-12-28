---
id: doc-1
title: Definition of Done 共通項目の下書き
created_date: '2026-12-28T06:22:29Z'
---
状態: 下書き・発注者チェック待ち。承認されるまで backlog/config.yml の definition_of_done には設定しない。

## 共通項目の案

1. 受け入れ条件をすべて確認した
2. uv run pytest、uv run ruff check、uv run lint-imports、uv run ty check、backlog doctor が成功する
3. 決定を伴う場合は、決定と理由を Final Summary か backlog decision に記録した（チケット本文の「Resolution」は Final Summary に書く）
4. Final Summary に、変更点、理由、実行した確認と結果、申し送りを書いた
5. 未回答の質問が無い
6. 残った問題を新しいチケットにした
7. 工場長が受入試験のケースを消化し、受入OKにした

main へのマージ、push、CI の成功は含めない。マージの条件が DoD の全チェックを求めるためである。

## 承認後の反映

- definition_of_done に設定すると、新しく起票するチケットに入る。
- 既存のオープンなチケットには、`--dod` で追加する。
