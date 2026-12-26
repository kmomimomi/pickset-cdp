import pytest
from conftest import GOLDEN_DIR, golden_ids, load_golden, load_test_model, normalize

from pickset import tasks

# 未対応の golden。各タスクが自分の担当分をここから消す。strict なので、通ったのに残っていると失敗する
PENDING: set[str] = set()

@pytest.mark.parametrize("gid", [
    pytest.param(g, marks=pytest.mark.xfail(strict=True)) if g in PENDING else g
    for g in golden_ids()
])
def test_golden(gid):
    sql = tasks.compile(load_test_model(), load_golden(gid))
    expected = (GOLDEN_DIR / f"{gid}.sql").read_text(encoding="utf-8").strip()
    assert normalize(sql) == expected

def test_all_golden_files_are_listed():
    assert len(golden_ids()) == 42
