import io
import logging
import sys
from importlib.metadata import version
from typing import Any

import click

from pickset import __version__, tasks
from pickset.errors import PicksetError
from pickset.yaml_loader import load_yaml_file


class _Group(click.Group):
    def invoke(self, ctx: click.Context) -> Any:
        try:
            return super().invoke(ctx)
        except PicksetError as error:
            raise click.ClickException(str(error)) from error


@click.group(cls=_Group)
@click.version_option(
    __version__,
    prog_name="pickset",
    message=f"%(prog)s %(version)s (sqlglot {version('sqlglot')})",
)
def cli() -> None:
    """セマンティックモデルとセグメント仕様から ANSI SQL を作る。"""


@cli.command("compile")
@click.option("--model", required=True, help="セマンティックモデルの YAML ファイル")
@click.option("--segment", required=True, help="セグメント仕様の YAML ファイル")
def compile_command(model: str, segment: str) -> None:
    """セグメント仕様から SQL を作る。"""
    click.echo(tasks.compile(load_yaml_file(model), load_yaml_file(segment)))


def _configure_logging() -> None:
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(levelname)s:%(name)s:%(message)s"))
    logger = logging.getLogger("pickset")
    logger.addHandler(handler)
    logger.setLevel(logging.WARNING)


def _use_utf8_stdout() -> None:
    # OS の既定の文字コードが UTF-8 でなくても、日本語の識別子を含む SQL を書けるようにする。
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")


def main() -> None:
    # プロセス全体に効く設定は、コマンドとして起動したときだけ行う。PythonAPI や CliRunner では呼ばれない。
    _configure_logging()
    _use_utf8_stdout()
    cli()
