"""生成样例销售数据 data/sales_raw.xlsx（含空值、重复行、负数量等脏数据）。

用法：python tools/generate_sample_data.py
"""

from __future__ import annotations

import random
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
COLUMNS = ["日期", "销售员", "产品", "数量", "单价", "地区"]


def build_rows() -> list[dict]:
    random.seed(42)
    salespersons = ["张三", "李四", "王五", "赵六"]
    products = ["笔记本", "键盘", "鼠标", "显示器", "耳机"]
    regions = ["华东", "华北", "华南", "西南"]
    prices = [19.9, 49.0, 99.0, 199.0, 399.0]

    rows: list[dict] = []
    for _ in range(30):
        rows.append(
            {
                "日期": f"2026-11-{random.randint(1, 30):02d}",
                "销售员": random.choice(salespersons),
                "产品": random.choice(products),
                "数量": random.randint(1, 10),
                "单价": random.choice(prices),
                "地区": random.choice(regions),
            }
        )

    # 故意的脏数据
    rows.append(dict(rows[0]))  # 重复行
    rows.append(dict(rows[3]))  # 重复行
    rows.append({"日期": "2026-11-10", "销售员": None, "产品": "鼠标", "数量": 2, "单价": 49.0, "地区": "华东"})
    rows.append({"日期": "2026-11-11", "销售员": "张三", "产品": "键盘", "数量": 1, "单价": None, "地区": "华北"})
    rows.append({"日期": "2026-11-12", "销售员": "李四", "产品": "耳机", "数量": -3, "单价": 99.0, "地区": "华南"})
    rows.append({"日期": "2026-11-13", "销售员": "王五", "产品": "显示器", "数量": 0, "单价": 199.0, "地区": "西南"})
    rows.append({"日期": "2026-11-14", "销售员": "  ", "产品": "笔记本", "数量": 2, "单价": 399.0, "地区": "华东"})
    return rows


def main() -> None:
    out = BASE_DIR / "data" / "sales_raw.xlsx"
    out.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(build_rows(), columns=COLUMNS).to_excel(out, index=False)
    print(f"样例数据已生成: {out}")


if __name__ == "__main__":
    main()
