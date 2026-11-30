"""考题二测试：新增、筛选分页、汇总，以及非法参数的 4xx 结构化错误。"""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.ledger_api import create_app


@pytest.fixture()
def client(tmp_path):
    app = create_app(str(tmp_path / "test_ledger.db"))
    return TestClient(app)


def _post(client, amount, type_, category, date):
    return client.post(
        "/records",
        json={"amount": amount, "type": type_, "category": category, "date": date},
    )


def test_create_record_ok(client):
    resp = _post(client, 100.5, "收入", "工资", "2026-11-01")
    assert resp.status_code == 201
    body = resp.json()
    assert body["id"] >= 1
    assert body["amount"] == 100.5
    assert body["type"] == "收入"
    assert body["category"] == "工资"
    assert body["date"] == "2026-11-01"


@pytest.mark.parametrize(
    "payload",
    [
        {"amount": 0, "type": "收入", "category": "工资", "date": "2026-11-01"},  # 金额为 0
        {"amount": -5, "type": "支出", "category": "餐饮", "date": "2026-11-01"},  # 金额为负
        {"amount": 10, "type": "转账", "category": "其他", "date": "2026-11-01"},  # 类型非法
        {"amount": 10, "type": "收入", "category": "工资", "date": "2026/11/01"},  # 日期格式错误
        {"amount": 10, "type": "收入", "category": "  ", "date": "2026-11-01"},  # 分类为空
    ],
)
def test_create_record_validation_errors(client, payload):
    resp = client.post("/records", json=payload)
    assert 400 <= resp.status_code < 500
    body = resp.json()
    assert "error" in body
    assert body["error"]["code"] == "VALIDATION_ERROR"


def test_list_filter_and_pagination(client):
    _post(client, 100, "收入", "工资", "2026-11-01")
    _post(client, 50, "支出", "餐饮", "2026-11-02")
    _post(client, 20, "支出", "餐饮", "2026-11-03")

    # 按类型筛选
    resp = client.get("/records", params={"type": "支出"})
    assert resp.status_code == 200
    assert resp.json()["total"] == 2

    # 按分类 + 日期区间筛选
    resp = client.get("/records", params={"category": "餐饮", "start_date": "2026-11-02", "end_date": "2026-11-02"})
    assert resp.status_code == 200
    assert resp.json()["total"] == 1
    assert resp.json()["items"][0]["amount"] == 50

    # 分页
    resp = client.get("/records", params={"page": 1, "page_size": 2})
    body = resp.json()
    assert body["total"] == 3
    assert len(body["items"]) == 2
    assert body["page"] == 1 and body["page_size"] == 2

    resp = client.get("/records", params={"page": 2, "page_size": 2})
    assert len(resp.json()["items"]) == 1


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},  # 页码非法
        {"page_size": 101},  # 每页数量超限
        {"start_date": "2026-13-01"},  # 日期非法
        {"start_date": "2026-11-05", "end_date": "2026-11-01"},  # 区间倒置
    ],
)
def test_list_invalid_params(client, params):
    resp = client.get("/records", params=params)
    assert 400 <= resp.status_code < 500
    assert "error" in resp.json()


def test_summary(client):
    _post(client, 100, "收入", "工资", "2026-11-01")
    _post(client, 30, "支出", "餐饮", "2026-11-02")
    _post(client, 20, "支出", "交通", "2026-11-03")
    _post(client, 999, "收入", "工资", "2026-12-01")  # 区间外，不应计入

    resp = client.get("/summary", params={"start_date": "2026-11-01", "end_date": "2026-11-30"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["income_total"] == 100
    assert body["expense_total"] == 50
    assert body["balance"] == 50


def test_summary_invalid_range(client):
    resp = client.get("/summary", params={"start_date": "2026-11-30", "end_date": "2026-11-01"})
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "INVALID_RANGE"
