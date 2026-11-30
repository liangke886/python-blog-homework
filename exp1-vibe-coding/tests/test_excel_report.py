"""考题一测试：正常流程 + 缺失字段 / 空文件 / 无有效数据 边界用例。"""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.excel_report import DataValidationError, REQUIRED_COLUMNS, run

SAMPLE_ROWS = [
    {"日期": "2026-11-01", "销售员": "张三", "产品": "笔记本", "数量": 2, "单价": 10.0, "地区": "华东"},
    {"日期": "2026-11-02", "销售员": "李四", "产品": "键盘", "数量": 3, "单价": 5.0, "地区": "华北"},
    {"日期": "2026-11-01", "销售员": "张三", "产品": "笔记本", "数量": 2, "单价": 10.0, "地区": "华东"},  # 重复行
    {"日期": "2026-11-03", "销售员": "张三", "产品": "鼠标", "数量": -1, "单价": 10.0, "地区": "华东"},  # 负数量
    {"日期": "2026-11-04", "销售员": None, "产品": "耳机", "数量": 1, "单价": 9.0, "地区": "华东"},  # 缺失销售员
    {"日期": "2026-11-05", "销售员": "王五", "产品": "显示器", "数量": 0, "单价": 8.0, "地区": "华南"},  # 数量为 0
    {"日期": "2026-11-06", "销售员": "  ", "产品": "耳机", "数量": 1, "单价": 9.0, "地区": "华北"},  # 空白销售员
]


def _write(path: Path, rows: list[dict]) -> None:
    pd.DataFrame(rows, columns=REQUIRED_COLUMNS).to_excel(path, index=False)


def test_normal_cleaning_and_report(tmp_path):
    raw = tmp_path / "sales_raw.xlsx"
    _write(raw, SAMPLE_ROWS)
    original_bytes = raw.read_bytes()

    out = tmp_path / "report.xlsx"
    result = run(raw, out)

    assert out.exists()
    # 原始文件未被修改
    assert raw.read_bytes() == original_bytes

    sheets = pd.read_excel(out, sheet_name=None)
    assert set(sheets) == {"明细清洗后", "按销售员", "按地区", "总览"}

    detail = sheets["明细清洗后"]
    assert len(detail) == 2  # 只剩两条有效且不重复的记录
    assert result["valid_rows"] == 2
    assert result["total_sales"] == 35.0

    by_salesperson = sheets["按销售员"].set_index("销售员")["销售额合计"]
    assert by_salesperson["张三"] == 20.0
    assert by_salesperson["李四"] == 15.0

    by_region = sheets["按地区"].set_index("地区")["销售额合计"]
    assert by_region["华东"] == 20.0
    assert by_region["华北"] == 15.0

    overview = sheets["总览"].set_index("指标")["数值"]
    assert overview["有效明细行数"] == 2
    assert overview["总销售额（元）"] == 35.0


def test_missing_required_column_raises(tmp_path):
    raw = tmp_path / "bad.xlsx"
    pd.DataFrame(
        [{"日期": "2026-11-01", "销售员": "张三", "产品": "笔记本", "数量": 1}]
    ).to_excel(raw, index=False)

    with pytest.raises(DataValidationError, match="缺少必需字段"):
        run(raw, tmp_path / "report.xlsx")


def test_empty_file_raises(tmp_path):
    raw = tmp_path / "empty.xlsx"
    pd.DataFrame(columns=REQUIRED_COLUMNS).to_excel(raw, index=False)

    with pytest.raises(DataValidationError, match="原始数据为空"):
        run(raw, tmp_path / "report.xlsx")


def test_no_valid_data_raises(tmp_path):
    raw = tmp_path / "dirty_only.xlsx"
    rows = [
        {"日期": "2026-11-01", "销售员": None, "产品": "笔记本", "数量": 1, "单价": 10.0, "地区": "华东"},
        {"日期": "2026-11-02", "销售员": "李四", "产品": "键盘", "数量": -2, "单价": 5.0, "地区": "华北"},
    ]
    _write(raw, rows)

    with pytest.raises(DataValidationError, match="无有效数据"):
        run(raw, tmp_path / "report.xlsx")
