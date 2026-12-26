---
id: TASK-53
title: T51 パッケージの版を Git タグで決める
status: Done
assignee: []
created_date: '2026-12-26T18:16:46Z'
updated_date: '2026-12-26T18:42:19Z'
field_updated_at:
  labels: '2026-12-26T18:39:09.369Z'
  content: '2026-12-26T18:42:19.400Z'
labels:
  - wayfinder:grilling
milestone: m-0
dependencies: []
references:
  - テストケースと-golden
decisions:
  - decision-137
  - decision-138
  - decision-139
  - decision-140
  - decision-141
ordinal: 53000
workflow_history:
  - at: '2026-12-26T18:16:46Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`pyproject.toml` に直書きしている版を、Git タグを一次情報にして決める形に替えるか。替えるなら、`__version__` とテストをどうするか。

### 背景

`src/pickset/__init__.py` のレビューで出た論点である。

- 版は `pyproject.toml` の `version = "0.1.0"` に直書きしていた。`__version__` は `importlib.metadata.version("pickset")` で読む。
- Git タグは 1 つも無かった（`git tag --list` の出力が空）。
- 参考にした記事は、版を持つ場所が `pyproject.toml`・`__version__`・Git タグの 3 つあると、手で直す手間とミスが出ると述べている。Git タグを一次情報にして、hatch-vcs で `pyproject.toml` のメタデータに反映する方法を勧めている。記事: <https://zenn.dev/mtkn1/scraps/b18816422f5b3f>

このチケットの版は、Python パッケージの版である。T45 新機能を入れる版を決める（TASK-46） が扱う版は、セグメント仕様の `version`（`"0.0.1"`）で、別のものである。

### 決めること

1. 版の一次情報をどこに置くか。
2. `__version__` の取り方を変えるか。
3. 最初のタグを何にするか。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| hatch-vcs は、Git タグから版を決める | 上の Zenn の記事 | 検査で保証される（Resolution の確認結果で、タグ付きのコピーから版 `0.1.0` の wheel ができることを直接確認した） |
| タグが無く、作業ツリーが汚れていると、開発版の版になる | 作業ツリーでの実測 | 検査で保証される（`pickset --version` が `0.1.dev62+g696c86de8.d20261107` を出した） |
| editable インストールは、新しいコミットのあとで再インストールしないと、版が古いままになる | 上の Zenn の記事の注意点 | 未検査 |
| セグメント仕様の版と、パッケージの版は別である | T45 の背景（仕様の `version` は検査 1 で `"0.0.1"` に固定）。`pyproject.toml` の版は `0.1.0` だった | 未検査 |

---
元ファイル: `docs/wayfinder/tickets/T51-version-from-git-tag.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 パッケージの版の一次情報をどこに置くか決める
- [x] #2 __version__ の取り方を変えるか決める
- [x] #3 最初のタグを何にするか決める
- [x] #4 版を比べるテストをどうするか決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

版は Git タグ（`v0.1.0` の形）を一次情報にする。hatch-vcs が `pyproject.toml` のメタデータに反映する。

- `__version__` は `version("pickset")` のまま変えない。
- 最初のタグは `v0.1.0` とし、人が打つ。Resolution を書いた時点では、コミットもタグも作っていない。
- `test_version` は削除した。同じ値を2回読むだけで、版を決める仕組みを確かめないためである。
- リリース手順の自動化は、このチケットでは決めない。

### Resolution

**版は Git タグ（`v0.1.0` の形）を一次情報にし、hatch-vcs が `pyproject.toml` のメタデータに反映する。** `__version__` の取り方は変えない。

#### 決定1: `pyproject.toml` の構成

```toml
# before
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "pickset"
version = "0.1.0"
```

```toml
# after
[build-system]
requires = ["hatchling", "hatch-vcs"]
build-backend = "hatchling.build"

[project]
name = "pickset"
dynamic = ["version"]

[tool.hatch.version]
source = "vcs"
```

`dynamic` に `version` を入れたので、`[project]` に `version` を書いてはいけない。`uv.lock` は `uv lock` で更新した（`Updated pickset v0.1.0 -> (dynamic)`）。

#### 決定2: `__version__` は変えない

`__version__ = version("pickset")` のままにする。記事の `version(__package__)` と同じ結果になる。インストール済みのメタデータから読むので、版を手で書く場所が無い。

#### 決定3: 最初のタグは `v0.1.0`

版を決めるコミットに `git tag v0.1.0` を付ける。タグを打つのは人が行う。**この Resolution を書いた時点では、コミットもタグも作っていない。**

#### 決定4: `test_version` を削除する

`--version` の出力を `__version__` と比べるだけのテストは、同じ値を 2 回読むだけで、版を決める仕組みを確かめない。削除した。

失うものは 2 つある。`--version` の終了コード 0 と、sqlglot の版の表示を、テストで見なくなる。

#### 決定5: リリース手順の自動化は決めない

記事は、`workflow_dispatch` での版の指定、ドラフトリリース、PyPI 公開、TestPyPI への開発版の公開を挙げている。このチケットでは決めない。

#### 確認結果

- 作業ツリーで `uv run pickset --version` を実行した。`pickset 0.1.dev62+g696c86de8.d20261107 (sqlglot 30.19.0)` が出た。
- リポジトリを別の場所にコピーして、コミットし、`git tag v0.1.0` を付け、`uv build` を実行した。`pickset-0.1.0-py3-none-any.whl` ができ、`METADATA` の `Version` は `0.1.0` だった。
- `test_version` を削除した直後に `uv run pytest` を実行した。219 件すべて通った。

#### 残っていること

| 項目 | 内容 |
| --- | --- |
| コミットとタグ | 人が行う。変更だけを `git add` してコミットし、`git tag v0.1.0` を付ける |
| 再インストール | タグを打ったあと、`uv sync --reinstall-package pickset` で作業ツリーの版を `0.1.0` に戻す |
| リリース手順 | 決定5のとおり、自動化は未決である |
<!-- SECTION:FINAL_SUMMARY:END -->
