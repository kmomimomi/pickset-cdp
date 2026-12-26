---
name: event-storming
description: Break down a business flow or new feature into events (things that happened, named in past tense), then derive the commands, actors, and subdomain boundaries behind them. Use when a requirement is vague about what actually happens, or before designing behavior that crosses Authoring/Delivery/Orchestration/Modeling/Analytics.
---

# Event Storming

業務で起きる出来事をイベント（過去形）として洗い出し、そこからコマンド・アクター・サブドメインの境界を逆算する手法。

## 使う場面

- 新機能や仕様変更の要望が、まだイベント単位に分解されていない
- 「〜したい」という要望から、具体的に何が起きるかを洗い出したい
- Authoring / Delivery / Orchestration / Modeling / Analytics をまたぐ振る舞いを設計する前

## 位置づけ

このスキルはイベントの洗い出しだけを担う。用語を確定して `CONTEXT.md` に書くのは [domain-modeling](../domain-modeling/SKILL.md) の役割である。イベント名や境界の判断が割れたら [grilling](../grilling/SKILL.md) で深掘りする。

洗い出したイベント一覧はゴールではない。domain-modeling と grilling に渡す材料である。

## 手順

1. 起点のイベントを1つ決める
2. 時系列の順にイベントを過去形で列挙する
3. 各イベントに対応するコマンド（それを引き起こす意図）を逆算する
4. コマンドを実行するアクターを決める
5. サブドメインの境界をまたぐ地点に印をつける
6. イベント名や境界の判断が割れたら grilling を呼ぶ
7. 用語が固まったら domain-modeling を呼び、`CONTEXT.md` に反映する

## イベントの命名

イベントは動詞の過去形で表す。出来事が起きた後の状態を名前にする。

コマンドの動詞とイベントの動詞を一致させる。「確定する」というコマンドなら、イベントも「確定」を含む名前にする。動詞が違えば別のイベントとして扱う。

1つのコマンドに対して1つのイベントを既定とする。複数イベントが必要に見えるときは、先にコマンドを分けられないか検討する。

## イベントかリソースかの判定

名詞に「〜する」を付けて意味が通るかで判定する。

| 名詞 | 「〜する」を付けた形 | 判定 |
| --- | --- | --- |
| 配信 | 配信する（意味が通る） | イベント |
| セグメント | セグメントする（意味が通らない） | リソース |
| 分類 | 分類する（意味は通るが記録が残らない） | リソース |

意味だけで判断が付かないときは、タイムスタンプや実行ログが残るかで判定する。残るならイベントとする。

## 既存語との衝突に注意

このリポジトリの「リレーションシップ」（`docs/spec/semantic-model.md` の Relationships）は、データセット間の結合条件を指す語として既に確定している。イベントとリソースの対応を指すときにこの語を使うと意味が二重になる。「対応」「関連」など別の語を使う。

## 出力テンプレート

洗い出した内容は、次の形でまとめてから domain-modeling / grilling に渡す。

```
## Event Storming の下書き

### イベント（時系列順）
- ...

### コマンドとアクター
- <イベント名> ← <コマンド> ← <アクター>

### サブドメインをまたぐ地点
- <イベントA>（サブドメインX）→ <イベントB>（サブドメインY）

### 判断が割れた点
- ...
```

## 次のアクション

- 用語が固まった → domain-modeling を呼び `CONTEXT.md` に反映する
- 境界の決定が後戻りしにくく、複数の代替案を検討した上での選択なら → domain-modeling の ADR 手順（[ADR-FORMAT.md](../domain-modeling/ADR-FORMAT.md)）を確認する
- イベント名や境界の判断がまだ割れている → grilling を呼ぶ
