"""`docs/guide/` の 4 本に載せた例を compile し、DuckDB で実行する（wayfinder T31）。

YAML・データ・結果の表・エラー文は Markdown から直接読む。`tests/` には複製しない。
ガイドに YAML ブロックを足すと `YAML_BLOCK_COUNTS` の確認で落ちる。件数を直し、例の形が新しければ分類も足す。
"""

import copy
import re
from typing import Any

import duckdb
import pytest
from conftest import REPO, segment
from ruamel.yaml import YAML

from pickset import tasks
from pickset.errors import PicksetError

GUIDE_DIR = REPO / "docs/guide"
YAML_BLOCK_COUNTS = {"authoring.md": 28, "modeling.md": 11, "authoring-tutorial.md": 7, "modeling-tutorial.md": 11}


def _read(name: str) -> str:
    return (GUIDE_DIR / name).read_text(encoding="utf-8")


def _blocks(name: str, language: str | None = None) -> list[tuple[str, str]]:
    """フェンス付きコードブロックを (言語, 中身) で、本文の順に返す。"""
    found = re.findall(r"^```(\w*)\n(.*?)^```$", _read(name), re.MULTILINE | re.DOTALL)
    return [(lang, body) for lang, body in found if language is None or lang == language]


def _yaml_blocks(name: str) -> list[str]:
    return [body for _, body in _blocks(name, "yaml")]


def _load(text: str) -> Any:
    return YAML(typ="safe").load(text)


def _find(name: str, marker: str) -> str:
    """`marker` を含む YAML ブロックを 1 つだけ返す。"""
    matched = [body for body in _yaml_blocks(name) if marker in body]
    assert len(matched) == 1, f"{name}: {marker!r} を含む YAML ブロックが {len(matched)} 個ある"
    return matched[0]


def _table(name: str, header_prefix: str) -> list[dict[str, str]]:
    """見出し行が `header_prefix` で始まる表を、行ごとの dict にする。"""
    lines = _read(name).splitlines()
    starts = [i for i, line in enumerate(lines) if line.startswith(header_prefix)]
    assert len(starts) == 1, f"{name}: {header_prefix!r} で始まる表が {len(starts)} 個ある"

    def cells(line: str) -> list[str]:
        return [cell.strip() for cell in line.strip().strip("|").split("|")]

    header = cells(lines[starts[0]])
    rows = []
    for line in lines[starts[0] + 2 :]:
        if not line.startswith("|"):
            break
        rows.append(dict(zip(header, cells(line), strict=True)))
    return rows


def _selected(rows: list[dict[str, str]], column: str) -> set[str]:
    """結果の表の列が「入る」になっている会員の集合。"""
    members = set()
    for row in rows:
        verdict = row[column].strip("*")
        assert verdict.startswith(("入る", "入らない")), verdict
        if verdict.startswith("入る"):
            members.add(row["会員"])
    return members


def _error_blocks(name: str) -> list[str]:
    """`text` ブロックに載せたエラー文。1 ブロックに複数あれば分ける。"""
    errors = []
    for _, body in _blocks(name, "text"):
        for chunk in body.split("\n\n"):
            text = "\n".join(line for line in chunk.splitlines() if not line.startswith("#")).strip()
            if text.startswith(("semantic-model 検査", "segment-spec ")):
                errors.append(text)
    return errors


def _assert_documented_error(name: str, model: dict, segment_doc: dict) -> None:
    with pytest.raises(PicksetError) as raised:
        tasks.compile(model, segment_doc)
    assert str(raised.value) in _error_blocks(name)


def _run(connection: duckdb.DuckDBPyConnection, model: dict, segment_doc: dict) -> set[str]:
    rows = connection.execute(tasks.compile(model, segment_doc)).fetchall()
    members = {row[0] for row in rows}
    assert len(rows) == len(members)
    return members


def test_every_yaml_block_is_counted():
    assert {name: len(_yaml_blocks(name)) for name in YAML_BLOCK_COUNTS} == YAML_BLOCK_COUNTS


# ------------------------------------------------------------ チュートリアル：本文の手順を順に再生する


def _result_members(body: str) -> set[str] | None:
    """DuckDB の結果の枠のうち、列が MEMBER_ID だけのものを集合にする。ほかの出力は None。"""
    cells = [line.strip("│").strip() for line in body.splitlines() if line.startswith("│")]
    if not cells or cells[0] != "MEMBER_ID":
        return None
    return {cell for cell in cells[2:] if cell != "0 rows"}


def _replace_metrics(model: dict, metrics: list[dict]) -> None:
    by_name = {metric["name"]: metric for metric in metrics}
    body = model["semantic_model"][0]
    body["metrics"] = [by_name.get(metric["name"], metric) for metric in body["metrics"]]


@pytest.mark.parametrize(
    ("name", "results", "errors", "sqls"),
    [("authoring-tutorial.md", 5, 1, 1), ("modeling-tutorial.md", 6, 2, 0)],
)
def test_tutorial_replays(name, results, errors, sqls):
    connection = duckdb.connect(":memory:")
    model: dict = {}
    current: dict = {}
    checked = {"results": 0, "errors": 0, "sqls": 0}

    for language, body in _blocks(name):
        if language == "sql" and body.startswith("CREATE SCHEMA"):
            connection.execute(body)
        elif language == "sql":
            assert tasks.compile(model, current) == body.strip()
            checked["sqls"] += 1
        elif language == "yaml":
            document = _load(body)
            if isinstance(document, list):
                _replace_metrics(model, document)
            elif "semantic_model" in document:
                model = document
            elif "segment" in document:
                current = document
            elif set(document) == {"metrics"}:
                _replace_metrics(model, document["metrics"])
            else:
                assert set(document) == {"dataset"}, f"分類できない YAML ブロック: {body}"
                current["segment"]["set_expression"]["dataset"] = document["dataset"]
        elif language == "text":
            if body.startswith(("semantic-model 検査", "segment-spec ")):
                with pytest.raises(PicksetError) as raised:
                    tasks.compile(model, current)
                assert str(raised.value) == body.strip()
                checked["errors"] += 1
            elif (expected := _result_members(body)) is not None:
                assert _run(connection, model, current) == expected
                checked["results"] += 1

    assert checked == {"results": results, "errors": errors, "sqls": sqls}


def test_tutorials_end_with_the_same_model():
    def last_full_model(name: str) -> str:
        return [body for body in _yaml_blocks(name) if "\nsemantic_model:" in body][-1]

    assert last_full_model("authoring-tutorial.md") == last_full_model("modeling-tutorial.md")


# ------------------------------------------------------------ 参照ガイド：モデルとデータ


def _base_model() -> dict:
    return _load(_find("authoring.md", "\nsemantic_model:"))


def _extend(model: dict, fragment: dict) -> dict:
    """データセットと関係の断片をモデルに足す。同じ id のデータセットには field を足す。"""
    extended = copy.deepcopy(model)
    body = extended["semantic_model"][0]
    datasets = {dataset["id"]: dataset for dataset in body["datasets"]}
    for addition in copy.deepcopy(fragment.get("datasets", [])):
        if addition["id"] in datasets:
            datasets[addition["id"]]["fields"] += addition["fields"]
        else:
            body["datasets"].append(addition)
    body["relationships"] += copy.deepcopy(fragment.get("relationships", []))
    return extended


def _delivery_model() -> dict:
    """「配信してはいけない人を外す」の節で使うモデル。"""
    return _extend(_base_model(), _load(_find("authoring.md", "deliveries_to_member")))


def _field(name: str, datatype: str = "String") -> dict:
    return {"name": name, "expression": name, "datatype": datatype}


def _dataset(dataset_id: str, *fields: dict) -> dict:
    return {"id": dataset_id, "name": dataset_id, "source": f"warehouse.{dataset_id}", "fields": list(fields)}


def _many_to_one(name: str, source: str, target: str, column: str) -> dict:
    on = [{"from": column, "op": "eq", "to": column}]
    return {"name": name, "from": source, "to": target, "cardinality": "many_to_one", "on": on}


_SCHEMA = """
CREATE SCHEMA warehouse;
CREATE TABLE warehouse.dim_members (MEMBER_ID VARCHAR, MEMBERSHIP_TIER VARCHAR, EMAIL_OPT_OUT BOOLEAN,
  PREFECTURE_ID VARCHAR, REGION VARCHAR, LIFETIME_AMOUNT INTEGER, LAST_ORDER_DATE DATE, AMOUNT_90D INTEGER);
CREATE TABLE warehouse.fact_orders (ORDER_ID VARCHAR, MEMBER_ID VARCHAR, ORDER_DATE DATE, CHANNEL VARCHAR,
  AMOUNT INTEGER);
CREATE TABLE warehouse.fact_order_lines (LINE_ID VARCHAR, ORDER_ID VARCHAR, PRODUCT_ID VARCHAR, SALES_DATE DATE,
  QTY INTEGER, AMOUNT INTEGER);
CREATE TABLE warehouse.dim_products (PRODUCT_ID VARCHAR, CATEGORY VARCHAR, PRICE INTEGER);
CREATE TABLE warehouse.fact_shipments (SHIPMENT_ID VARCHAR, ORDER_ID VARCHAR, STATUS VARCHAR, SHIPPED_DATE DATE);
CREATE TABLE warehouse.fact_deliveries (DELIVERY_ID VARCHAR, MEMBER_ID VARCHAR, CAMPAIGN_ID VARCHAR, SENT_DATE DATE);
CREATE TABLE warehouse.dim_prefecture (PREFECTURE_ID VARCHAR, REGION VARCHAR);
CREATE TABLE warehouse.fact_returns (ORDER_ID VARCHAR, PRODUCT_ID VARCHAR);
CREATE TABLE warehouse.bridge_member_interests (MEMBER_ID VARCHAR, INTEREST_ID VARCHAR);
CREATE TABLE warehouse.dim_interests (INTEREST_ID VARCHAR, NAME VARCHAR);
CREATE TABLE warehouse.dim_member_tier_history (MEMBER_ID VARCHAR, TIER VARCHAR, VALID_FROM DATE, VALID_TO DATE);
CREATE TABLE warehouse.dim_products_history (PRODUCT_ID VARCHAR, CATEGORY VARCHAR, VALID_FROM DATE, VALID_TO DATE);
"""


def _database(data: str = "") -> duckdb.DuckDBPyConnection:
    connection = duckdb.connect(":memory:")
    connection.execute(_SCHEMA)
    if data:
        connection.execute(data)
    return connection


# 「not で包むときの注意」と「集約の where と intersect」の 2 つの表が使うデータ
_ORDER_DATA = """
INSERT INTO warehouse.dim_members (MEMBER_ID, MEMBERSHIP_TIER) VALUES
  ('M1', 'GOLD'), ('M2', 'GOLD'), ('M3', 'SILVER'), ('M4', 'SILVER'), ('M5', 'GOLD');
INSERT INTO warehouse.fact_orders (ORDER_ID, MEMBER_ID, ORDER_DATE, AMOUNT) VALUES
  ('O1', 'M1', CURRENT_DATE - 10, 20000), ('O2', 'M1', CURRENT_DATE - 10, 5000),
  ('O3', 'M2', CURRENT_DATE - 10, 3000), ('O4', 'M3', CURRENT_DATE - 10, 15000);
"""

# 「結果を比べる」の表が使うデータ
_DELIVERY_DATA = """
INSERT INTO warehouse.dim_members (MEMBER_ID, MEMBERSHIP_TIER, EMAIL_OPT_OUT) VALUES
  ('M1', 'GOLD', false), ('M2', 'GOLD', true), ('M3', 'GOLD', false), ('M4', 'GOLD', false),
  ('M5', 'GOLD', NULL), ('M6', 'SILVER', false), ('M7', 'GOLD', false);
INSERT INTO warehouse.fact_orders (ORDER_ID, MEMBER_ID, ORDER_DATE) VALUES
  ('O1', 'M1', CURRENT_DATE - 10), ('O2', 'M2', CURRENT_DATE - 10), ('O3', 'M3', CURRENT_DATE - 10),
  ('O4', 'M4', CURRENT_DATE - 10), ('O5', 'M5', CURRENT_DATE - 10), ('O6', 'M6', CURRENT_DATE - 10),
  ('O7', 'M7', CURRENT_DATE - 200);
INSERT INTO warehouse.fact_deliveries VALUES
  ('D1', 'M3', 'C100', CURRENT_DATE - 10), ('D2', 'M4', 'C100', CURRENT_DATE - 60),
  ('D3', 'M4', 'C200', CURRENT_DATE - 5);
"""


# ------------------------------------------------------------ authoring.md


def _authoring_nodes(body: str) -> list[dict]:
    """YAML ブロックから、compile する集合式を取り出す。compile しないブロックは空。"""
    if "\nsemantic_model:" in body or "<ここに入る>" in body or "<残す側のノード>" in body:
        return []  # モデル全文、枠、プレースホルダー入りの例（別のテストで確かめる）
    document = _load(body)
    if isinstance(document, list):
        return document
    if "datasets" in document or set(document) == {"where"}:
        return []  # モデルの断片と、検査で落ちる where（別のテストで確かめる）
    assert "kind" in document, f"分類できない YAML ブロック: {body}"
    if document["kind"] == "predicate":
        return [{"kind": "attribute_subsegment", "where": document}]
    return [document]


def test_authoring_examples_run():
    connection = _database(_ORDER_DATA)
    for body in _yaml_blocks("authoring.md"):
        uses_delivery = "EMAIL_OPT_OUT" in body or "fact_deliveries" in body
        model = _delivery_model() if uses_delivery else _base_model()
        for node in _authoring_nodes(body):
            _run(connection, model, segment(node))


@pytest.mark.parametrize(
    ("marker", "column"),
    [("# 1 万円超「でない」注文", "`not` で包んだ形"), ("# 1 万円超の注文が 1 件も無い会員", "`having` で 0 件の形")],
)
def test_authoring_not_and_zero_count_table(marker, column):
    members = _run(_database(_ORDER_DATA), _base_model(), segment(_load(_find("authoring.md", marker))))
    assert members == _selected(_table("authoring.md", "| 会員 | 注文 | `not`"), column)


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("# A. attribute_subsegment から", "# B. aggregate_subsegment で件数"),
        ("# A. 集約の where から", "# B. intersect で会員の条件"),
    ],
)
def test_authoring_equivalent_forms(first, second):
    connection = _database(_ORDER_DATA)
    results = [
        _run(connection, _base_model(), segment(_load(_find("authoring.md", marker)))) for marker in (first, second)
    ]
    assert results[0] == results[1]
    assert results[0]  # 両方が空で一致するのを防ぐ


@pytest.mark.parametrize(("marker", "column"), [("# A. 集約の where から", "A"), ("# B. intersect で会員の条件", "B")])
def test_authoring_zero_count_differs_between_forms(marker, column):
    """本文の「`op: eq, value: 0` で書いた場合」の表。YAML の `gte 1` を `eq 0` に替える。"""
    text = _find("authoring.md", marker)
    assert "op: gte, value: 1" in text
    node = _load(text.replace("op: gte, value: 1", "op: eq, value: 0"))
    members = _run(_database(_ORDER_DATA), _base_model(), segment(node))
    assert members == _selected(_table("authoring.md", "| 会員 | 会員ランク | 注文 | A | B |"), column)


def _except_node() -> dict:
    return _load(_find("authoring.md", "# 残す側:"))


@pytest.mark.parametrize(
    ("column", "replacement"), [("A", None), ("B", "拒否の登録が不明な会員"), ("C", "# 誤り:")]
)
def test_authoring_exclusion_table(column, replacement):
    node = _except_node()
    if replacement is not None:
        node["nodes"][1] = _load(_find("authoring.md", replacement))[0]
    members = _run(_database(_DELIVERY_DATA), _delivery_model(), segment(node))
    assert members == _selected(_table("authoring.md", "| 会員 | 会員ランク | 最後の注文 |"), column)


def test_authoring_union_form_is_the_same_set():
    keep, opted_out, sent = _except_node()["nodes"]
    placeholders = {
        "<残す側のノード>": keep,
        "<メール配信を拒否した会員>": opted_out,
        "<過去 30 日に C100 の案内を送った会員>": sent,
    }
    node = _load(_find("authoring.md", "<残す側のノード>"))
    node["nodes"][0] = placeholders[node["nodes"][0]]
    node["nodes"][1]["nodes"] = [placeholders[item] for item in node["nodes"][1]["nodes"]]
    connection = _database(_DELIVERY_DATA)
    expected = _run(connection, _delivery_model(), segment(_except_node()))
    assert _run(connection, _delivery_model(), segment(node)) == expected


def _aggregate(dataset: str, metric: str, where: dict | None = None) -> dict:
    node = {
        "kind": "aggregate_subsegment",
        "dataset": dataset,
        "having": {"kind": "metric", "name": metric, "op": "gte", "value": 1},
    }
    if where is not None:
        node["where"] = where
    return segment(node)


def test_authoring_documented_errors():
    """本文のエラー文。エラー文に対応する YAML が本文に無いものは、ここで入力を組み立てる。"""
    misspelled = {"kind": "predicate", "field": "dim_product.CATEGORY", "op": "eq", "value": "DVD"}
    cases = [
        _aggregate("fact_orders", "item_count"),
        segment({"kind": "attribute_subsegment", "where": misspelled}),
        _aggregate("fact_orders", "order_count", _load(_find("authoring.md", "# 検査 14 で落ちる"))["where"]),
    ]
    for case in cases:
        _assert_documented_error("authoring.md", _base_model(), case)


# ガイドは位置を `set_expression.where` と書くが、実装は `set_expression.where.field` を返す。
# strict なので、ガイドを直すとこのテストが失敗する。直したら xfail を外す
@pytest.mark.xfail(strict=True, reason="authoring.md の検査15のエラー文が実装と違う")
def test_authoring_documented_error_of_check_15():
    shipped = {"kind": "predicate", "field": "fact_shipments.STATUS", "op": "eq", "value": "delivered"}
    _assert_documented_error("authoring.md", _base_model(), _aggregate("fact_order_lines", "item_count", shipped))


# ------------------------------------------------------------ modeling.md


def _returns_dataset() -> dict:
    return _dataset("fact_returns", _field("ORDER_ID"), _field("PRODUCT_ID"))


def _tier_history_model() -> dict:
    history = _dataset(
        "dim_member_tier_history",
        _field("MEMBER_ID"), _field("TIER"), _field("VALID_FROM", "Date"), _field("VALID_TO", "Date"),
    )
    relationship = _many_to_one("orders_to_tier", "fact_orders", "dim_member_tier_history", "MEMBER_ID")
    relationship["on"] += [
        {"from": "ORDER_DATE", "op": "gte", "to": "VALID_FROM"},
        {"from": "ORDER_DATE", "op": "lt", "to": "VALID_TO"},
    ]
    return _extend(_base_model(), {"datasets": [history], "relationships": [relationship]})


def _product_history_model() -> dict:
    history = _dataset(
        "dim_products_history",
        _field("PRODUCT_ID"), _field("CATEGORY"), _field("VALID_FROM", "Date"), _field("VALID_TO", "Date"),
    )
    relationships = _load(_find("modeling.md", "lines_to_product_version"))
    return _extend(_base_model(), {"datasets": [history], "relationships": relationships})


def test_modeling_declarations_match_the_model():
    body = _base_model()["semantic_model"][0]
    metrics = {metric["name"]: metric for metric in body["metrics"]}
    assert _load(_find("modeling.md", "population_key: MEMBER_ID"))[0] == body["datasets"][0]
    assert _load(_find("modeling.md", "name: orders_to_member"))[0] == body["relationships"][0]
    assert _load(_find("modeling.md", "SUM(fact_order_lines.QTY)"))[0] == metrics["item_count"]
    assert _load(_find("modeling.md", "list_price_total"))[0] == metrics["list_price_total"]


def test_modeling_fragments_compile():
    gold = segment({"kind": "attribute_subsegment", "where": {
        "kind": "predicate", "field": "MEMBERSHIP_TIER", "op": "eq", "value": "GOLD"}})
    connection = _database(_ORDER_DATA)

    # ブリッジ表
    bridge = _load(_find("modeling.md", "bridge_member_interests"))
    bridge["datasets"].append(_dataset("dim_interests", _field("INTEREST_ID"), _field("NAME")))
    inline = re.findall(r'`(\{kind: predicate, field: "dim_interests\.NAME".*?\})`', _read("modeling.md"))
    assert len(inline) == 1
    node = {"kind": "attribute_subsegment", "where": _load(inline[0])}
    _run(connection, _extend(_base_model(), bridge), segment(node))

    # 返品した商品を別のデータセットにする
    returns = _load(_find("modeling.md", "id: dim_products_returned"))
    returns["datasets"].append(_returns_dataset())
    _run(connection, _extend(_base_model(), returns), gold)

    # 明細を起点に注文を数えるメトリック
    model = _base_model()
    added = _load(_find("modeling.md", "order_count_by_lines"))
    model["semantic_model"][0]["metrics"] += added
    _run(connection, model, _aggregate("fact_order_lines", added[0]["name"]))

    # 履歴を持つテーブル
    _run(connection, _product_history_model(), gold)
    _run(connection, _tier_history_model(), segment(_load(_find("modeling.md", "dim_member_tier_history.TIER"))))
    _run(connection, _base_model(), segment(_load(_find("modeling.md", "value: web"))))


def test_modeling_inline_segments_compile():
    """「population に列を寄せるか決める」の表に書いた YAML。"""
    inline = re.findall(r"^\| 寄せ(?:る前|た後) \| `(\{.*\})` \|$", _read("modeling.md"), re.MULTILINE)
    assert len(inline) == 8
    model = _extend(_base_model(), {
        "datasets": [
            {"id": "dim_members", "fields": [
                _field("PREFECTURE_ID"), _field("REGION"), _field("LIFETIME_AMOUNT", "Integer"),
                _field("LAST_ORDER_DATE", "Date"), _field("AMOUNT_90D", "Integer"),
            ]},
            _dataset("dim_prefecture", _field("PREFECTURE_ID"), _field("REGION")),
        ],
        "relationships": [_many_to_one("members_to_prefecture", "dim_members", "dim_prefecture", "PREFECTURE_ID")],
    })
    model["semantic_model"][0]["metrics"].append({
        "name": "last_order_date", "dataset": "fact_orders", "datatype": "Date",
        "expression": "MAX(fact_orders.ORDER_DATE)",
    })
    connection = _database(_ORDER_DATA)
    for text in inline:
        _run(connection, model, segment(_load(text)))


def test_modeling_documented_errors():
    """本文の 5 ブロックのエラー文（6 件）を、位置のパスまで一致させる。"""
    gold = segment({"kind": "attribute_subsegment", "where": {
        "kind": "predicate", "field": "MEMBERSHIP_TIER", "op": "eq", "value": "GOLD"}})

    def mutated(change) -> dict:
        model = _base_model()
        change(model["semantic_model"][0])
        return model

    returns = _extend(_base_model(), {
        "datasets": [_returns_dataset()],
        "relationships": _load(_find("modeling.md", "# 検査 8 で落ちる")),
    })

    def item_count_on_orders(body: dict) -> None:
        item_count = next(m for m in body["metrics"] if m["name"] == "item_count")
        body["metrics"] = [{**item_count, "dataset": "fact_orders"}]

    models = [
        mutated(lambda b: b["relationships"][0].update(cardinality="one_to_many")),
        mutated(lambda b: b["relationships"][2].update(cardinality="many_to_many")),
        returns,
        mutated(item_count_on_orders),
        mutated(lambda b: b["datasets"][3].update(id="dim.products")),
        mutated(lambda b: b["datasets"][3]["fields"][1].update(name="PRODUCT.CATEGORY")),
    ]
    assert len(_error_blocks("modeling.md")) == len(models)
    for model in models:
        _assert_documented_error("modeling.md", model, gold)


@pytest.mark.parametrize(("row", "history_rows"), [
    (0, "('P1', 'DVD', CURRENT_DATE - 365, CURRENT_DATE - 60)"),
    (1, "('P1', 'DVD', CURRENT_DATE - 365, DATE '9999-12-31')"),
])
def test_modeling_overlapping_history_table(row, history_rows):
    data = f"""
    INSERT INTO warehouse.dim_members (MEMBER_ID) VALUES ('M1');
    INSERT INTO warehouse.fact_orders (ORDER_ID, MEMBER_ID) VALUES ('O1', 'M1');
    INSERT INTO warehouse.fact_order_lines (ORDER_ID, PRODUCT_ID, SALES_DATE, QTY)
      VALUES ('O1', 'P1', CURRENT_DATE - 10, 3);
    INSERT INTO warehouse.dim_products_history VALUES
      {history_rows}, ('P1', 'BLURAY', CURRENT_DATE - 60, DATE '9999-12-31');
    """
    categories = [
        {"kind": "predicate", "field": "dim_products_history.CATEGORY", "op": "eq", "value": value}
        for value in ("DVD", "BLURAY")
    ]
    node = {
        "kind": "aggregate_subsegment",
        "dataset": "fact_order_lines",
        "where": {"kind": "or", "nodes": categories},
        "having": {"kind": "metric", "name": "item_count", "op": "gte", "value": 5},
    }
    verdict = _table("modeling.md", "| P1 の履歴 |")[row]["会員 M1"].strip("*")
    expected = {"入る": {"M1"}, "入らない": set()}[verdict]
    assert _run(_database(data), _product_history_model(), segment(node)) == expected


@pytest.mark.parametrize("row", [0, 1])
def test_modeling_default_value_table(row):
    declared = _table("modeling.md", "| `order_count` の宣言 |")[row]
    model = _base_model()
    if "なし" in declared["`order_count` の宣言"]:
        del model["semantic_model"][0]["metrics"][0]["default_value"]
    node = _aggregate("fact_orders", "order_count")
    node["segment"]["set_expression"]["having"].update(op="eq", value=0)
    # M4 だけに注文が無い
    data = """
    INSERT INTO warehouse.dim_members (MEMBER_ID) VALUES ('M1'), ('M4');
    INSERT INTO warehouse.fact_orders (ORDER_ID, MEMBER_ID) VALUES ('O1', 'M1');
    """
    expected = set() if declared["選ばれた会員"] == "なし" else {declared["選ばれた会員"]}
    assert _run(_database(data), model, node) == expected
