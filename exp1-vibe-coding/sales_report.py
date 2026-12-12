"""考题一：销售数据清洗与 Excel 报表生成。

读取 sales_raw.xlsx，按需求完成清洗与统计，输出包含
「明细清洗后 / 按销售员 / 按地区 / 总览」四个工作表的 report.xlsx。
原始文件只读，所有结果只写入 report.xlsx。
"""

from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "sales_raw.xlsx"
OUTPUT_FILE = BASE_DIR / "report.xlsx"
KEY_COLS = ["日期", "销售员", "产品", "数量", "单价", "地区"]


def load_raw(path=INPUT_FILE):
    """读取原始 Excel，校验文件存在、非空、字段完整。"""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"输入文件 {path.name} 不存在")

    try:
        df = pd.read_excel(path)
    except Exception as exc:
        raise ValueError(f"读取 {path.name} 失败：{exc}") from exc

    if df.empty:
        raise ValueError(f"输入文件 {path.name} 为空，无数据可处理")

    missing = [col for col in KEY_COLS if col not in df.columns]
    if missing:
        raise ValueError(f"缺少必需字段：{', '.join(missing)}")

    return df[KEY_COLS].copy()


def clean_data(df):
    """删除关键字段缺失行、剔除数量<=0、全字段去重，并计算销售额。"""
    df = df.copy()
    df["数量"] = pd.to_numeric(df["数量"], errors="coerce")
    df["单价"] = pd.to_numeric(df["单价"], errors="coerce")

    for col in KEY_COLS:
        df = df[df[col].notna()]
        df = df[df[col].astype(str).str.strip() != ""]

    df = df[df["数量"] > 0]
    df = df.drop_duplicates()
    df["销售额"] = (df["数量"] * df["单价"]).round(2)
    return df.reset_index(drop=True)


def build_report(df_clean):
    """生成按销售员、按地区、总览三个统计表，并返回月度总额。"""
    by_saler = (
        df_clean.groupby("销售员", as_index=False)["销售额"]
        .sum()
        .rename(columns={"销售额": "销售额合计"})
        .sort_values("销售额合计", ascending=False)
        .reset_index(drop=True)
    )
    by_area = (
        df_clean.groupby("地区", as_index=False)["销售额"]
        .sum()
        .rename(columns={"销售额": "销售额合计"})
        .sort_values("销售额合计", ascending=False)
        .reset_index(drop=True)
    )

    total_month = round(float(df_clean["销售额"].sum()), 2)
    overview = pd.DataFrame(
        {
            "指标": ["有效明细行数", "月度总销售额（元）"],
            "数值": [len(df_clean), total_month],
        }
    )
    return by_saler, by_area, overview, total_month


def run_sales_report():
    try:
        raw = load_raw()
    except (FileNotFoundError, ValueError) as exc:
        print(f"[错误]{exc}")
        return 1

    df_clean = clean_data(raw)
    if df_clean.empty:
        print("[提示]清洗后无有效数据，停止生成报表")
        return 1

    by_saler, by_area, overview, total_month = build_report(df_clean)

    with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:
        df_clean.to_excel(writer, sheet_name="明细清洗后", index=False)
        by_saler.to_excel(writer, sheet_name="按销售员", index=False)
        by_area.to_excel(writer, sheet_name="按地区", index=False)
        overview.to_excel(writer, sheet_name="总览", index=False)

    print(f"[完成]报表已生成：{OUTPUT_FILE}")
    print(f"  有效明细：{len(df_clean)} 行")
    print(f"  月度总销售额：{total_month:.2f} 元")
    print("  按销售员：")
    for _, row in by_saler.iterrows():
        print(f"    {row['销售员']}: {row['销售额合计']:.2f} 元")
    print("  按地区：")
    for _, row in by_area.iterrows():
        print(f"    {row['地区']}: {row['销售额合计']:.2f} 元")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_sales_report())

