"""考题二：FastAPI 简易记账 HTTP 服务。

存储使用 SQLite（文件路径可通过环境变量 LEDGER_DB 覆盖，默认 data/ledger.db）。
接口：
- POST /records  新增流水（校验金额>0、类型合法、日期格式）
- GET  /records  按类型/分类/日期区间筛选并分页
- GET  /summary  返回指定日期区间的收入合计、支出合计与结余
- 非法参数统一返回 4xx + 结构化错误体 {"error": {"code", "message", "details"?}}
"""

from __future__ import annotations

import os
import sqlite3
import threading
from datetime import date as date_type
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

RecordType = Literal["收入", "支出"]
BASE_DIR = Path(__file__).resolve().parents[1]

SCHEMA = """
CREATE TABLE IF NOT EXISTS records (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    amount   REAL    NOT NULL,
    type     TEXT    NOT NULL CHECK (type IN ('收入', '支出')),
    category TEXT    NOT NULL,
    date     TEXT    NOT NULL
);
"""


def _parse_date(value: str, field_name: str) -> str:
    """校验 YYYY-MM-DD 格式，失败抛 400 结构化错误。"""
    try:
        date_type.fromisoformat(value)
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_DATE",
                "message": f"{field_name} 必须为 YYYY-MM-DD 格式，实际为 {value!r}",
            },
        )
    return value


class RecordIn(BaseModel):
    amount: float = Field(gt=0, description="金额，必须大于 0")
    type: RecordType = Field(description="类型，只能是 收入 或 支出")
    category: str = Field(min_length=1, max_length=50, description="分类")
    date: str = Field(description="日期，格式 YYYY-MM-DD")

    @field_validator("date")
    @classmethod
    def _check_date(cls, value: str) -> str:
        try:
            date_type.fromisoformat(value)
        except (ValueError, TypeError):
            raise ValueError("日期格式必须为 YYYY-MM-DD")
        return value

    @field_validator("category")
    @classmethod
    def _strip_category(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("分类不能为空")
        return value


class LedgerStore:
    """SQLite 存储。写操作使用进程内锁串行化，避免并发写入互相覆盖。"""

    def __init__(self, db_path: str) -> None:
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._write_lock = threading.Lock()
        conn = self._connect()
        try:
            conn.executescript(SCHEMA)
            conn.commit()
        finally:
            conn.close()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def add(self, record: RecordIn) -> dict:
        with self._write_lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    "INSERT INTO records (amount, type, category, date) VALUES (?, ?, ?, ?)",
                    (record.amount, record.type, record.category, record.date),
                )
                conn.commit()
                record_id = cur.lastrowid
            finally:
                conn.close()
        return self.get(record_id)

    def get(self, record_id: int) -> dict:
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM records WHERE id = ?", (record_id,)).fetchone()
        finally:
            conn.close()
        return dict(row) if row else {}

    def list(
        self,
        record_type: Optional[str] = None,
        category: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[int, list[dict]]:
        clauses: list[str] = []
        params: list[object] = []
        if record_type:
            clauses.append("type = ?")
            params.append(record_type)
        if category:
            clauses.append("category = ?")
            params.append(category)
        if start_date:
            clauses.append("date >= ?")
            params.append(start_date)
        if end_date:
            clauses.append("date <= ?")
            params.append(end_date)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""

        conn = self._connect()
        try:
            total = conn.execute(f"SELECT COUNT(*) AS c FROM records{where}", params).fetchone()["c"]
            rows = conn.execute(
                f"SELECT * FROM records{where} ORDER BY id DESC LIMIT ? OFFSET ?",
                params + [page_size, (page - 1) * page_size],
            ).fetchall()
        finally:
            conn.close()
        return total, [dict(r) for r in rows]

    def summary(self, start_date: str, end_date: str) -> dict:
        conn = self._connect()
        try:
            row = conn.execute(
                """
                SELECT
                    COALESCE(SUM(CASE WHEN type = '收入' THEN amount ELSE 0 END), 0) AS income_total,
                    COALESCE(SUM(CASE WHEN type = '支出' THEN amount ELSE 0 END), 0) AS expense_total
                FROM records
                WHERE date >= ? AND date <= ?
                """,
                (start_date, end_date),
            ).fetchone()
        finally:
            conn.close()

        income = round(float(row["income_total"]), 2)
        expense = round(float(row["expense_total"]), 2)
        return {
            "start_date": start_date,
            "end_date": end_date,
            "income_total": income,
            "expense_total": expense,
            "balance": round(income - expense, 2),
        }


def create_app(db_path: str | None = None) -> FastAPI:
    """应用工厂：测试时可传入独立的临时数据库路径。"""
    if db_path is None:
        db_path = os.environ.get("LEDGER_DB", str(BASE_DIR / "data" / "ledger.db"))

    store = LedgerStore(db_path)
    app = FastAPI(title="简易记账 API", version="1.0.0")

    @app.exception_handler(RequestValidationError)
    async def _validation_handler(_request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "请求参数校验失败",
                    "details": jsonable_encoder(exc.errors()),
                }
            },
        )

    @app.exception_handler(HTTPException)
    async def _http_handler(_request, exc: HTTPException):
        detail = exc.detail
        if isinstance(detail, dict) and "code" in detail:
            body = {"error": detail}
        else:
            body = {"error": {"code": f"HTTP_{exc.status_code}", "message": str(detail)}}
        return JSONResponse(status_code=exc.status_code, content=body)

    @app.post("/records", status_code=201)
    def create_record(record: RecordIn) -> dict:
        return store.add(record)

    @app.get("/records")
    def list_records(
        record_type: Optional[RecordType] = Query(None, alias="type"),
        category: Optional[str] = Query(None),
        start_date: Optional[str] = Query(None),
        end_date: Optional[str] = Query(None),
        page: int = Query(1, ge=1),
        page_size: int = Query(20, ge=1, le=100),
    ) -> dict:
        if start_date:
            _parse_date(start_date, "start_date")
        if end_date:
            _parse_date(end_date, "end_date")
        if start_date and end_date and start_date > end_date:
            raise HTTPException(
                status_code=400,
                detail={"code": "INVALID_RANGE", "message": "start_date 不能晚于 end_date"},
            )

        total, items = store.list(record_type, category, start_date, end_date, page, page_size)
        return {"items": items, "total": total, "page": page, "page_size": page_size}

    @app.get("/summary")
    def get_summary(
        start_date: str = Query(..., description="起始日期 YYYY-MM-DD"),
        end_date: str = Query(..., description="结束日期 YYYY-MM-DD"),
    ) -> dict:
        _parse_date(start_date, "start_date")
        _parse_date(end_date, "end_date")
        if start_date > end_date:
            raise HTTPException(
                status_code=400,
                detail={"code": "INVALID_RANGE", "message": "start_date 不能晚于 end_date"},
            )
        return store.summary(start_date, end_date)

    return app


app = create_app()
