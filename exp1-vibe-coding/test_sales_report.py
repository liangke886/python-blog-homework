"""考题一测试：清洗规则、统计结果与异常输入。"""

import pandas as pd
import pytest

from sales_report import KEY_COLS, build_report, clean_data, load_raw

SAMPLE_ROWS = [
    {"日期": "2026-11-01", "销售员": "张三", "产品": "笔记本", "数量": 2, "单价": 10.0, "地区": "华东"},
    {"日期": "2026-11-02", "销售员": "李四", "产品": "键盘", "数量": 3, "单价": 5.0, "地区": "华北"},
    {"日期": "2026-11-01", "销售员": "张三", "产品": "笔记本", "数量": 2, "单价": 10.0, "地区": "华东"},  # 重复行
    {"日期": "2026-11-03", "销售员": "张三", "产品": "鼠标", "数量": -1, "单价": 10.0, "地区": "华东"},  # 负数量
    {"日期": "2026-11-04", "销售员": None, "产品": "耳机", "数量": 1, "单价": 9.0, "地区": "华东"},  # 缺失销售员
    {"日期": "2026-11-05", "销售员": "王五", "产品": "显示器", "数量": 0, "单价": 8.0, "地区": "华南"},  # 数量为 0
    {"日期": "2026-11-06", "销售员": "  ", "产品": "耳机", "数量": 1, "单价": 9.0, "地区": "华北"},  # 空白销售员
    {"日期": "2026-11-07", "销售员": "王五", "产品": "显示器", "数量": 1, "单价": 8.0, "地区": "华南"},
]


def test_clean_rules_and_report_values():
    df = pd.DataFrame(SAMPLE_ROWS, columns=KEY_COLS)
    cleaned = clean_data(df)

    # 重复行、负数量、零数量、缺失与空白销售员均被剔除
    assert len(cleaned) == 3
    assert cleaned["销售额"].sum() == 43.0
    # 原始 DataFrame 不被修改
    assert len(df) == len(SAMPLE_ROWS)

    by_saler, by_area, overview, total = build_report(cleaned)
    assert total == 43.0

    saler_map = dict(zip(by_saler["销售员"], by_saler["销售额合计"]))
    assert saler_map == {"张三": 20.0, "李四": 15.0, "王五": 8.0}

    area_map = dict(zip(by_area["地区"], by_area["销售额合计"]))
    assert area_map == {"华东": 20.0, "华北": 15.0, "华南": 8.0}

    overview_map = dict(zip(overview["指标"], overview["数值"]))
    assert overview_map["有效明细行数"] == 3
    assert overview_map["月度总销售额（元）"] == 43.0


def test_load_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_raw(tmp_path / "not_exists.xlsx")


def test_load_empty_file(tmp_path):
    empty = tmp_path / "empty.xlsx"
    pd.DataFrame(columns=KEY_COLS).to_excel(empty, index=False)
    with pytest.raises(ValueError, match="为空"):
        load_raw(empty)

