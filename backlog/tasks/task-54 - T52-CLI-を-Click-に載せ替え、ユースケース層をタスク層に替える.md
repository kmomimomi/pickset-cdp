---
id: TASK-54
title: T52 CLI を Click に載せ替え、ユースケース層をタスク層に替える
status: Done
assignee: []
created_date: '2026-12-26T18:16:46Z'
updated_date: '2026-12-26T18:42:19Z'
field_updated_at:
  labels: '2026-12-26T18:39:09.769Z'
  content: '2026-12-26T18:42:19.783Z'
labels:
  - wayfinder:grilling
milestone: m-0
dependencies: []
references:
  - cli
  - tasks
  - テストケースと-golden
  - アーキテクチャ文書と用語集
decisions:
  - decision-142
  - decision-143
  - decision-144
  - decision-145
  - decision-146
  - decision-147
ordinal: 54000
workflow_history:
  - at: '2026-12-26T18:16:47Z'
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
### Question

`cli.py` の `run` は、サブコマンドによらず `compile_files` を呼んでいた。CLI を何で組み、サブコマンドと Python API の名前をどう結び、層をどう分けて何と呼ぶか。

### 背景

`__init__.py` のレビューで、`__all__` を廃止し、例外の再エクスポートをやめた。その結果、Python から呼ぶ入口は `compile_segment`（dict を受け取る）だけになった。一方で `usecases.compile_files`（ファイルのパスを受け取る）があり、文書は `usecases.py` を `dbtRunner` に当たると書いていた。入口が 2 系統あり、どちらが Python API か分からなかった。

続く `cli.py` のレビューで、次の 6 点が出た。`run` は次の形だった。

```python
def run(argv: list[str] | None = None) -> int:
    arguments = _build_parser().parse_args(argv)
    try:
        sql = compile_files(arguments.model, arguments.segment)
    except (ValidationError, EscapeHatchSyntaxError, InputFileError) as error:
        print(str(error), file=sys.stderr)
        return 1
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # ty: ignore[call-non-callable]
    print(sql)
    return 0
```

| # | 論点 | 確かめたこと |
| --- | --- | --- |
| 1 | サブコマンドにしている意味が無い | `add_subparsers(dest="command")` の `command` は、`cli.py` のどこでも読まれていない。サブコマンドを足すと、`--model` を持たないコマンドでも `compile_files` を呼んで落ちる |
| 2 | Python API の名前が、サブコマンドの名前と揃っていない | サブコマンドは `compile`、関数は `compile_files` と `compile_segment` |
| 3 | 例外を `print` するだけの設計でよいか | `errors.py` に基底クラス `PicksetError` があり、3 つの例外はすべて継承している。`cli.py` は 3 つを列挙していた |
| 4 | `return` で終了コードを返してよいか | 実行スクリプトは `sys.exit(main())` を呼ぶ |
| 5 | `hasattr(sys.stdout, "reconfigure")` の意図 | 出力が ASCII の環境では、`print('決済')` が `UnicodeEncodeError` で落ちる。`io.StringIO` は `reconfigure` を持たない |
| 6 | `print(sql)` でよいか | 結果を標準出力に書く処理である |

ログの設定（`NullHandler` と `basicConfig`）も、同じレビューで扱った。

層については、`usecases.py` を「ユースケース」と呼んでよいかが問われた。`compile_files` はファイルのパスを受け取る。GUI のサーバーのように dict を持つ呼び出し元は使えない。

### 決めること

1. CLI を何で組み、サブコマンドと関数をどう結ぶか。
2. エラー、終了コード、出力をどこで扱うか。
3. プロセス全体に効く設定（ログ、標準出力の文字コード）をどこに置くか。
4. Python API の入口を何にし、名前をどう付けるか。
5. 層をどう分け、何と呼ぶか。

### 前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| `command` は読まれていない | `cli.py` の旧版。`grep` の結果 | 未検査 |
| ファイルのパスを受け取る関数（`compile_files`）の呼び出し元は `cli.py` だけ | `src` と `tests` の `grep` | 未検査 |
| 3 つの例外は `PicksetError` を継承している | `errors.py` と、`PicksetError.__subclasses__()` の実行結果 | 検査で保証される（実行結果を直接確認した） |
| GUI のサーバーは dict を持っている | `code-structure.md` の「Python から呼ぶ」の旧版 | 未検査 |

---
元ファイル: `docs/wayfinder/tickets/T52-click-and-task-layer.md`
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 CLI を何で組み、サブコマンドと関数をどう結ぶか決める
- [x] #2 エラー、終了コード、出力をどこで扱うか決める
- [x] #3 プロセス全体に効く設定（ログ、標準出力の文字コード）の置き場所を決める
- [x] #4 Python API の入口と名前の付け方を決める
- [x] #5 層の分け方と呼び名を決める
<!-- AC:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
### 結論

CLI は Click で組む。ユースケース層を廃止し、CLI・タスク・コア・入出力の4層にする。

- Python の入口は dict を受け取る `tasks.compile` だけにし、名前をサブコマンドとそろえる。
- 例外は `_Group.invoke` の1か所で `PicksetError` を捕まえて変換する。
- ログと標準出力の設定は `main()` に集める。
- argparse と `set_defaults` は却下した。出力・エラー・終了コードの扱いを自前で書くためである。
- ファイル版の関数の公開は却下した。入口が2つになり、名前の一致が崩れるためである。

### Resolution

**CLI は Click で組む。ユースケース層を廃止し、CLI・タスク・コア・入出力の 4 層にする。Python から呼ぶ入口は `pickset.tasks` の関数で、名前はサブコマンドと同じにする。**

#### 決定1: Click で組む

サブコマンドは `@cli.command("compile")` で関数に結ぶ。理由は好みである。argparse でも `set_defaults(handler=...)` で結べるので、機能が足りないわけではない。

| 案 | 判断 |
| --- | --- |
| **Click** | 採用。サブコマンドと関数をデコレーターで直接結べる。`CliRunner` でテストできる |
| argparse と `set_defaults` | 却下。出力・エラー・終了コードの扱いを自前で書く |

`click` の下限は `8.2` にした。テストが `CliRunner` の `result.stderr` を読む。

#### 決定2: 例外は 1 か所で変換する

```python
class _Group(click.Group):
    """pickset の例外を、標準エラーへのメッセージと終了コード1に変える。"""

    def invoke(self, ctx: click.Context) -> Any:
        try:
            return super().invoke(ctx)
        except PicksetError as error:
            raise click.ClickException(str(error)) from error
```

- 3 つの例外の列挙をやめ、基底クラス `PicksetError` で捕まえる。例外を足しても `cli.py` を直さなくてよい。
- 標準エラーに `Error: ` を付けてメッセージを書き、終了コード 1 で終わる。引数の誤りは Click が終了コード 2 で終える。想定外の例外は、これまでどおり traceback を出して終了コード 1 で終わる。
- 終了コードを `return` で返す形をやめた。argparse の間は、`return` で正しかった。実行スクリプトが `sys.exit(main())` を呼ぶためである。Click では、Click が終了する。
- 結果の出力は `click.echo` にした。結果は標準出力に、診断はログと標準エラーに分ける。「`print` しない」という規則は、コアとタスク層に向けたもので、`cli.py` は例外である。

#### 決定3: プロセス全体の設定は `main()` に集める

```python
def main() -> None:
    # プロセス全体に効く設定は、コマンドとして起動したときだけ行う。PythonAPI や CliRunner では呼ばれない。
    _configure_logging()
    _use_utf8_stdout()
    cli()
```

- `cli`（Click のグループ）は副作用を持たない。テストは `CliRunner` で `cli` を呼ぶ。`pyproject.toml` のエントリポイントは `pickset.cli:main` のままである。
- **ログ。** `pickset` のロガーにだけ、標準エラー向けのハンドラーを付け、レベルを `WARNING` にする。`__init__.py` の `NullHandler` は残す。ログの追加は確実で、付けないと、ログを設定していない Python API の利用者の標準エラーに警告が出る。
- **標準出力。** `hasattr` をやめ、`isinstance(sys.stdout, io.TextIOWrapper)` で型を絞って `reconfigure(encoding="utf-8")` を呼ぶ。`# ty: ignore` が要らなくなった。

却下した案は次のとおり。

| 案 | 却下の理由 |
| --- | --- |
| `main()` の中でルートロガーに `basicConfig` する | sqlglot など、依存のログにも効く。`main()` を呼ぶたびに、プロセス全体の設定を触る。今のコードでログを出すのは sqlglot だけで、`basicConfig` が足すのは書式だけと見られた（実行では確かめていない） |
| `sqlglot` のロガーにもハンドラーを付ける | 依存ごとに名前を足し続けることになる。`cli.py` が依存のロガー名を知る。sqlglot のレベルを上書きする。得るのは接頭辞だけ |

#### 決定4: Python API は dict を受け取る `tasks.compile` の 1 つ

- Python から呼ぶ入口は、dict を受け取る関数だけにする。ファイルを受け取る関数は公開しない。
- 公開するのは、`pickset.tasks` の関数、`pickset.errors` の例外クラス、`pickset.__version__` である。`__init__.py` に再エクスポートは置かない。`__all__` も置かない。
- 関数の名前は、サブコマンドと同じにする（`pickset compile` と `tasks.compile`）。「公開する関数は動詞と目的語の名前にする」という規則（`code-structure.md` の「名前の決まり」1）は取り下げた。CLI と Python で呼び方をそろえるほうが大事だと判断した。
- `compile_task` のように `_task` を付ける案は採らない。目的語はモジュール名 `tasks` が補う。
- 名前が組み込みの `compile` と重なるので、`from pickset import tasks` で読み込み、`tasks.compile(...)` と呼ぶ。

#### 決定5: 層は CLI・タスク・コア・入出力の 4 層

```
before
  cli.py          Click のコマンド → usecases.compile(パス)
  usecases.py     compile(パス): ファイルを読む → compile_segment(dict)
  compiler.py     compile_segment(dict): 段階を順に呼ぶ
  (各段階)        parse / resolve / plan / render
  yaml_loader.py  ファイルを読む
```

```
after
  cli.py          Click のコマンド: ファイルを読む → tasks.compile(dict) → 出力
  tasks.py        compile(dict): 段階を順に呼ぶ   ← Python API
  (各段階)        parse / resolve / plan / render（変更なし）
  yaml_loader.py  ファイルを読む（cli.py から呼ぶ）
```

呼び分けの基準は、「入口を替えても、そのまま呼べるか」である。

| 関数 | 受け取るもの | GUI のサーバーから呼べるか | 種類 |
| --- | --- | --- | --- |
| `usecases.compile_files(model_path, segment_path)`（旧） | ファイルのパス | 呼べない | CLI 向けの部品（コントローラー）。ユースケースではない |
| `compile_segment(model_doc, segment_doc)`（旧）、現在の `tasks.compile` | dict | 呼べる | タスク（ユースケース） |

用語は「タスク」に固定した。文書の「ユースケース」「アプリケーション層」は、すべて直した。「サービス」は範囲が広すぎて役割が決まらないので使わない。「ランナー」は dbt で 2 つの意味を持つので使わない。

dbt-core との対応は次のとおり。

| dbt-core 1.10.latest | 役割 | pickset |
| --- | --- | --- |
| `cli/main.py` の `compile` 関数 | 読み込み済みのオブジェクトから Task を作り、`run()` を呼ぶだけ | `cli.py` の `compile_command` |
| `cli/requires.py` のデコレーター | 設定やマニフェストを読む。`postflight` が例外を終了コードに変える | `compile_command` の中のファイル読み込み、`_Group.invoke` |
| `task/compile.py` の `CompileTask` | 読み込み済みのオブジェクトを受け取り、`run()` で処理する | `tasks.compile` |
| `dbtRunner` | 引数のリストを受け取り、CLI をプログラムから呼ぶ | 対応するものは無い。`CliRunner` で `cli` を呼ぶのが近い |

`why-this-structure.md` は「`usecases.py` は `dbtRunner` に当たる」と書いていた。`dbtRunner.invoke` は引数のリストを受け取るので、この対応づけは誤りだった。直した。

却下した案は次のとおり。

| 案 | 却下の理由 |
| --- | --- |
| `usecases.py` だけを `cli.py` に溶かし、`compile_segment` はそのまま | 名前が `compile` と `compile_segment` で不一致のまま |
| `tasks.compile` に加えて、ファイル版も公開する | 公開が 2 つになり、名前の一致が崩れる |
| 以前の `usecases.py`（パスを受け取る層）を残す | GUI のサーバーから使えない。入口が 2 つになる |

`compiler.py` は `tasks.py` に統合した。`compile_segment` の中身（段階を順に呼ぶ処理）が、そのままタスクだからである。

#### 決定6: import-linter の契約

| 契約 | 変更 |
| --- | --- |
| コアと入出力層は、上の層を import しない | 禁止先を `pickset.cli` と `pickset.usecases` から、`pickset.cli` と `pickset.tasks` に変えた |
| コアは入出力をしない | 対象に `pickset.tasks` を加えた（`compiler` は消えた） |
| CLI はアプリケーション層だけを呼ぶ | 「CLI は tasks と yaml_loader だけを呼ぶ」に改名した。禁止先から `yaml_loader` と `compiler` を外した |
| sqlglot を import するのは sql_expressions と renderer だけ | 対象の `usecases` と `compiler` を、`tasks` に替えた |

#### 文書とデモの更新

| 対象 | 内容 |
| --- | --- |
| `docs/architecture/code-structure.md` | 層の表、依存の図、入口、モジュール、名前の決まり |
| `docs/architecture/why-this-structure.md` | 「層をどう分けるか」「CLI を何で組むか」「名前をどう付けるか」 |
| `docs/architecture/test-structure.md`、`why-this-test-structure.md` | `cli.run` と `compile_segment` を、`cli.cli` と `tasks.compile` に変えた |
| `tests/` | `test_cli.py` を `CliRunner` に書き換えた。`test_golden.py`・`test_duckdb.py`・`test_renderer.py` は `tasks.compile` を呼ぶ |
| `demo/server.py`、`demo/README.md` | `tasks.compile` と `pickset.errors` の例外クラスを使うように直した |

`why-this-structure.md` の「層をどう分けるか」は、以前に却下した案（dbt に倣い、CLI が読み込みを行う）を採用する形に逆転した。以前の `usecases.py` は、却下した案として残した。

**副作用の記録。** `demo/server.py` は、`__init__.py` から例外の再エクスポートを消した時点で、`ImportError` で壊れていた。この作業の中で気づいて直した。`demo/` は未コミットで、`src`・`tests`・`docs` を調べる範囲に入っていなかった。

#### 確認結果

- `uv run pytest` は 220 件通った。
- `ruff check`、`ty check src` は通った。`lint-imports` は 5 契約すべて維持された。
- `pickset --version`、`--help`、`compile`（成功）を実行した。存在しないファイルは終了コード 1 で、`Error: nope.yaml: ファイルを読めない: ...` が出た。`--segment` を忘れると終了コード 2 になり、サブコマンド無しも終了コード 2 だった。
- `LC_ALL=C PYTHONCOERCECLOCALE=0 PYTHONUTF8=0` の環境で、日本語（`40代`）を含む SQL を出力できた。
- `demo/server.py` が import できた。

#### この Resolution の前提

| 主張 | 出典 | 保証の強度 |
| --- | --- | --- |
| dbt の `compile` コマンドの関数は、読み込み済みのオブジェクトから Task を作り、`run()` を呼ぶ。読み込みはデコレーターが行う | dbt-core 1.10.latest の `cli/main.py` と `cli/requires.py`（2026-11-08 に読んだ） | 未検査。dbt-core の変更で崩れうる |
| `dbtRunner.invoke` は引数のリストを受け取る | 同 `cli/main.py` | 未検査 |
| argparse は `set_defaults` で、サブコマンドごとの関数を結べる | Python 公式の argparse の `add_subparsers` の節 | 未検査 |
| Click 8.1 では `CliRunner` の `result.stderr` が読めず、8.2 以上では読める | Click 単体で実行して確認した（8.1.8 は `ValueError: stderr not separately captured`、8.2.0 は値が返った） | 検査で保証される（2 つの版で直接確認した） |
| ASCII の標準出力では、日本語の `print` が `UnicodeEncodeError` で落ちる | この環境での実行結果 | 検査で保証される（1 件の実行）。Windows は未確認 |
| `main()` を経由すると、ASCII の環境でも日本語の SQL を出力できる | 上の確認結果 | 検査で保証される（1 件の実行）。自動テストは無い |
| コントローラーとユースケースの一般的な意味 | Clean Architecture などの用語。原典は取得していない | 未検査 |

#### 変更後の挙動の差

- エラーの先頭に `Error: ` が付く。Click の標準である。使い方の誤りの表示と形がそろう。
- `--help` の一部（`Show this message and exit.` など）は、Click の英語の文言である。

#### 残っていること

| 項目 | 内容 |
| --- | --- |
| import-linter の契約 | 「Click を import するのは `cli.py` だけ」と「`tasks.py` は `cli.py` を import しない」は、まだ契約にしていない |
| 名前の一致 | `pickset compile` と `tasks.compile` が同じ名前であることを確かめる検査は無い |
| サブコマンドが増えたとき | ファイルの読み込みを各コマンドに書く。共通化（デコレーターなど）は、増えた時点で決める |
| Windows | 標準出力の文字コードの挙動は、確認していない |
| `--version` のテスト | T51（TASK-53） で `test_version` を削除したので、表示を確かめるテストは無い |
| 過去の記録 | `docs/wayfinder` と `docs/superpowers` の古い記述（`compile_segment` や `usecases`）は、記録なので直していない |
<!-- SECTION:FINAL_SUMMARY:END -->
