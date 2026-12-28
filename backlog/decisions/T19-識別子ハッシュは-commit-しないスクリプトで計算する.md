---
updated_date: '2026-12-26T18:38:11Z'
id: decision-94
title: T19 識別子ハッシュは commit しないスクリプトで計算する
date: '2026-12-26T18:36:45Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
元チケット: TASK-17（T19）

T7の命名は sha256 を使うため手計算できない。実装コードはマップの範囲外である。
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
使い捨ての naming.py / build.py でSQLを組み立てる。入力は <ID>.yaml、期待SQLは <ID>.sql に置く。
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
key_ とメトリック列のハッシュ入力はT16に追記した。a_ と s_ の入力は未規範で、将来の実装が同じ正規化を使わないと byte 一致しない。

### 決定の関係

- この決定は decision-88（T15 期待SQLはケースIDごとの別ファイルに置く）を前提にする。期待SQLの配置を使い、入力YAMLを同じ場所に置いた
- この決定は decision-91（T16 SQL生成の仕様を sql-generation.md 1本のリファレンスにする）を一部を更新する。sql-generation.md の識別子節にハッシュ入力を追記させた
- この決定は decision-124（T27 `a_` と `s_` のハッシュ入力を Canonical JSON にする）に一部を更新された。T19 が使い捨てスクリプトで使った正規化を置き換えた
- この決定は decision-122（T27 key・メトリック・flag の列名からハッシュを外す）に一部を更新された。T19 が使った `<hash6>` 付きの列名は、この決定で変わった。
<!-- SECTION:CONSEQUENCES:END -->

