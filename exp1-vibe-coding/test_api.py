"""考题二测试：新增校验、筛选分页、汇总统计与非法参数。"""

import pytest
from fastapi.testclient import TestClient

import main_api


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """每个用例使用独立的临时数据库，避免用例之间互相污染。"""
    monkeypatch.setattr(main_api, "DB_PATH", str(tmp_path / "test_records.db"))
    main_api.init_db()
    return TestClient(main_api.app)


def post_record(client, amount=100, rtype="收入", category="工资", rdate="2026-11-01"):
    return client.post(
        "/records",
        json={"amount": amount, "rtype": rtype, "category": category, "rdate": rdate},
    )


def test_create_record_ok(client):
    resp = post_record(client, 100.5)
    assert resp.status_code == 201
    body = resp.json()
    assert body["id"] >= 1
    assert body["amount"] == 100.5
    assert body["rtype"] == "收入"
    assert body["category"] == "工资"
    assert body["rdate"] == "2026-11-01"


@pytest.mark.parametrize(
    "payload",
    [
        {"amount": 0, "rtype": "收入", "category": "工资", "rdate": "2026-11-01"},
        {"amount": -5, "rtype": "支出", "category": "餐饮", "rdate": "2026-11-01"},
        {"amount": 10, "rtype": "转账", "category": "其他", "rdate": "2026-11-01"},
        {"amount": 10, "rtype": "收入", "category": "工资", "rdate": "2026/11/01"},
        {"amount": 10, "rtype": "收入", "category": "  ", "rdate": "2026-11-01"},
    ],
)
def test_create_record_validation_errors(client, payload):
    resp = client.post("/records", json=payload)
    assert resp.status_code == 422
    assert "detail" in resp.json()


def test_filter_and_pagination(client):
    post_record(client, 100, "收入", "工资", "2026-11-01")
    post_record(client, 50, "支出", "餐饮", "2026-11-02")
    post_record(client, 20, "支出", "餐饮", "2026-11-03")

    resp = client.get("/records", params={"rtype": "支出"})
    assert resp.status_code == 200
    assert resp.json()["total"] == 2

    resp = client.get(
        "/records",
        params={"category": "餐饮", "date_start": "2026-11-02", "date_end": "2026-11-02"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 1
    assert body["data"][0]["amount"] == 50

    resp = client.get("/records", params={"page": 1, "page_size": 2})
    body = resp.json()
    assert body["total"] == 3
    assert len(body["data"]) == 2
    assert body["page"] == 1 and body["page_size"] == 2

    resp = client.get("/records", params={"page": 2, "page_size": 2})
    assert len(resp.json()["data"]) == 1


def test_summary(client):
    post_record(client, 100, "收入", "工资", "2026-11-01")
    post_record(client, 30, "支出", "餐饮", "2026-11-02")
    post_record(client, 20, "支出", "交通", "2026-11-03")
    post_record(client, 999, "收入", "工资", "2026-12-01")  # 区间外，不计入

    resp = client.get(
        "/summary", params={"date_start": "2026-11-01", "date_end": "2026-11-30"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["income_total"] == 100
    assert body["expense_total"] == 50
    assert body["balance"] == 50


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page_size": 101},
        {"date_start": "2026-13-01"},
        {"date_start": "2026-11-05", "date_end": "2026-11-01"},
    ],
)
def test_list_invalid_params(client, params):
    resp = client.get("/records", params=params)
    assert 400 <= resp.status_code < 500


def test_summary_invalid_range(client):
    resp = client.get(
        "/summary", params={"date_start": "2026-11-30", "date_end": "2026-11-01"}
    )
    assert resp.status_code == 400
    assert resp.json()["detail"]["code"] == "INVALID_RANGE"

