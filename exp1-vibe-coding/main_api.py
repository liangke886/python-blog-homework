"""考题二：FastAPI 简易记账服务（SQLite 存储）。

接口：
- POST /records   新增流水，校验金额>0、类型合法、日期格式、分类非空
- GET  /records   按类型、分类、日期区间筛选并分页返回
- GET  /summary   返回指定日期区间的收入合计、支出合计与结余
"""

import sqlite3
import threading
from contextlib import closing
from datetime import date
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, field_validator

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = str(BASE_DIR / "records.db")
WRITE_LOCK = threading.Lock()

app = FastAPI(title="简易记账服务")


def get_conn():
    """每次请求使用独立连接；WAL + 超时降低并发写锁冲突。"""
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    with closing(get_conn()) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS records(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL,
                rtype TEXT NOT NULL,
                category TEXT NOT NULL,
                rdate TEXT NOT NULL
            )
            """
        )
        conn.commit()


init_db()


def parse_date_param(value: Optional[str], name: str) -> Optional[date]:
    if value is None:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_DATE", "message": f"{name} 必须是 YYYY-MM-DD 格式"},
        )


class RecordCreate(BaseModel):
    amount: float
    rtype: str
    category: str
    rdate: str

    @field_validator("amount")
    def amount_must_gt0(cls, v):
        if v <= 0:
            raise ValueError("金额必须大于0")
        return v

    @field_validator("rtype")
    def type_check(cls, v):
        if v not in ("收入", "支出"):
            raise ValueError("类型只能为【收入】或【支出】")
        return v

    @field_validator("category")
    def category_not_blank(cls, v):
        if not v.strip():
            raise ValueError("分类不能为空")
        return v.strip()

    @field_validator("rdate")
    def date_format(cls, v):
        try:
            date.fromisoformat(v)
        except ValueError:
            raise ValueError("日期格式必须是 YYYY-MM-DD")
        return v


@app.post("/records", status_code=201)
def add_record(rec: RecordCreate):
    with WRITE_LOCK, closing(get_conn()) as conn:
        cur = conn.execute(
            "INSERT INTO records(amount,rtype,category,rdate) VALUES (?,?,?,?)",
            (rec.amount, rec.rtype, rec.category, rec.rdate),
        )
        new_id = cur.lastrowid
        conn.commit()
    return {"id": new_id, **rec.model_dump()}


@app.get("/records")
def get_records(
    rtype: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    date_start: Optional[str] = Query(None),
    date_end: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
):
    if rtype is not None and rtype not in ("收入", "支出"):
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_TYPE", "message": "类型只能为【收入】或【支出】"},
        )
    start = parse_date_param(date_start, "date_start")
    end = parse_date_param(date_end, "date_end")
    if start and end and start > end:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_RANGE", "message": "date_start 不能晚于 date_end"},
        )

    where = " WHERE 1=1 "
    params = []
    if rtype:
        where += " AND rtype=? "
        params.append(rtype)
    if category:
        where += " AND category=? "
        params.append(category)
    if date_start:
        where += " AND rdate >= ? "
        params.append(date_start)
    if date_end:
        where += " AND rdate <= ? "
        params.append(date_end)

    with closing(get_conn()) as conn:
        total = conn.execute("SELECT COUNT(*) FROM records" + where, params).fetchone()[0]
        rows = conn.execute(
            "SELECT id,amount,rtype,category,rdate FROM records"
            + where
            + " ORDER BY id LIMIT ? OFFSET ?",
            params + [page_size, (page - 1) * page_size],
        ).fetchall()

    data = [
        {"id": r[0], "amount": r[1], "rtype": r[2], "category": r[3], "rdate": r[4]}
        for r in rows
    ]
    return {"page": page, "page_size": page_size, "total": total, "data": data}


@app.get("/summary")
def get_summary(date_start: str, date_end: str):
    start = parse_date_param(date_start, "date_start")
    end = parse_date_param(date_end, "date_end")
    if start > end:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_RANGE", "message": "date_start 不能晚于 date_end"},
        )

    with closing(get_conn()) as conn:
        rows = conn.execute(
            """
            SELECT rtype, SUM(amount) FROM records
            WHERE rdate >= ? AND rdate <= ?
            GROUP BY rtype
            """,
            (date_start, date_end),
        ).fetchall()

    income = 0.0
    expense = 0.0
    for rtype, amount in rows:
        if rtype == "收入":
            income = amount
        elif rtype == "支出":
            expense = amount

    return {
        "date_start": date_start,
        "date_end": date_end,
        "income_total": income,
        "expense_total": expense,
        "balance": round(income - expense, 2),
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)

