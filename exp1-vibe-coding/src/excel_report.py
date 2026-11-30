"""考题一：销售数据清洗与 Excel 报表生成。

读取原始销售表 sales_raw.xlsx，完成指定清洗规则后统计销售额，
输出包含「明细清洗后 / 按销售员 / 按地区 / 总览」四个工作表的 report.xlsx。

设计约束（对应需求澄清清单）：
- 只读原始文件，绝不修改；
- 缺少必需字段、空文件、无有效数据时抛出可读异常，不静默产出错误报表。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
REQUIRED_COLUMNS = ["日期", "销售员", "产品", "数量", "单价", "地区"]
SHEET_DETAIL = "明细清洗后"
SHEET_BY_SALESPERSON = "按销售员"
SHEET_BY_REGION = "按地区"
SHEET_OVERVIEW = "总览"


class DataValidationError(Exception):
    """输入数据不满足要求时抛出，交由调用方输出可读提示。"""


def load_raw(path: str | Path) -> pd.DataFrame:
    """读取原始 Excel，并校验文件存在、非空、字段完整。"""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"原始数据文件不存在: {file_path}")

    try:
        df = pd.read_excel(file_path)
    except Exception as exc:  # 损坏文件、非 Excel 文件等
        raise DataValidationError(f"无法读取 Excel 文件 {file_path}: {exc}") from exc

    if df.empty:
        raise DataValidationError(f"原始数据为空（没有任何数据行）: {file_path}")

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise DataValidationError(f"缺少必需字段: {', '.join(missing)}")

    return df


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """按需求清洗：去关键字段缺失 → 剔除数量<=0 → 全字段去重，并计算销售额。"""
    cleaned = df[REQUIRED_COLUMNS].copy()

    # 数量、单价转为数值，无法转换的视为缺失（后续统一剔除）
    cleaned["数量"] = pd.to_numeric(cleaned["数量"], errors="coerce")
    cleaned["单价"] = pd.to_numeric(cleaned["单价"], errors="coerce")

    # 1) 删除关键字段缺失的行（NaN 或纯空白字符串）
    #    注意：pandas 3.x 的字符串列 dtype 为 "str" 而非 object，这里统一按字符串去空白判断。
    for col in REQUIRED_COLUMNS:
        cleaned = cleaned[cleaned[col].notna()]
        cleaned = cleaned[cleaned[col].astype(str).str.strip() != ""]

    # 2) 剔除数量 <= 0 的异常行
    cleaned = cleaned[cleaned["数量"] > 0]

    # 3) 按全字段去重
    cleaned = cleaned.drop_duplicates()

    # 去重后再计算销售额（数量 × 单价）
    cleaned["销售额"] = (cleaned["数量"] * cleaned["单价"]).round(2)
    cleaned = cleaned.reset_index(drop=True)
    return cleaned


def build_report(cleaned: pd.DataFrame) -> dict[str, object]:
    """基于清洗后的明细，生成三个统计表。"""
    by_salesperson = (
        cleaned.groupby("销售员", as_index=False)["销售额"]
        .sum()
        .rename(columns={"销售额": "销售额合计"})
        .sort_values("销售额合计", ascending=False)
        .reset_index(drop=True)
    )
    by_region = (
        cleaned.groupby("地区", as_index=False)["销售额"]
        .sum()
        .rename(columns={"销售额": "销售额合计"})
        .sort_values("销售额合计", ascending=False)
        .reset_index(drop=True)
    )

    total_sales = round(float(cleaned["销售额"].sum()), 2)
    overview = pd.DataFrame(
        {
            "指标": ["有效明细行数", "总销售额（元）"],
            "数值": [len(cleaned), total_sales],
        }
    )

    return {
        "detail": cleaned,
        "by_salesperson": by_salesperson,
        "by_region": by_region,
        "overview": overview,
        "total_sales": total_sales,
        "valid_rows": len(cleaned),
    }


def write_report(report: dict[str, object], output_path: str | Path) -> Path:
    """将四个工作表写入 report.xlsx。"""
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        report["detail"].to_excel(writer, sheet_name=SHEET_DETAIL, index=False)
        report["by_salesperson"].to_excel(writer, sheet_name=SHEET_BY_SALESPERSON, index=False)
        report["by_region"].to_excel(writer, sheet_name=SHEET_BY_REGION, index=False)
        report["overview"].to_excel(writer, sheet_name=SHEET_OVERVIEW, index=False)

    return out_path


def run(input_path: str | Path, output_path: str | Path) -> dict[str, object]:
    """完整流程：读取 → 校验 → 清洗 → 统计 → 写出。"""
    raw = load_raw(input_path)
    cleaned = clean_data(raw)
    if cleaned.empty:
        raise DataValidationError("清洗后无有效数据（所有行均被过滤），请检查原始数据质量。")

    report = build_report(cleaned)
    out_path = write_report(report, output_path)
    report["output_path"] = str(out_path)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="销售数据清洗与 Excel 报表生成")
    parser.add_argument(
        "--input",
        default=str(BASE_DIR / "data" / "sales_raw.xlsx"),
        help="原始销售数据路径（默认 data/sales_raw.xlsx）",
    )
    parser.add_argument(
        "--output",
        default=str(BASE_DIR / "output" / "report.xlsx"),
        help="输出报表路径（默认 output/report.xlsx）",
    )
    args = parser.parse_args(argv)

    try:
        report = run(args.input, args.output)
    except (FileNotFoundError, DataValidationError) as exc:
        print(f"[错误] {exc}", file=sys.stderr)
        return 1

    print(f"[完成] 报表已生成: {report['output_path']}")
    print(f"  有效明细: {report['valid_rows']} 行")
    print(f"  总销售额: {report['total_sales']:.2f} 元")
    print("  按销售员:")
    for _, row in report["by_salesperson"].iterrows():
        print(f"    {row['销售员']}: {row['销售额合计']:.2f} 元")
    print("  按地区:")
    for _, row in report["by_region"].iterrows():
        print(f"    {row['地区']}: {row['销售额合计']:.2f} 元")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
