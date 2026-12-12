from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
RAW_DATA_PATH = BASE_DIR / "data" / "sales_raw.csv"
CLEAN_DATA_PATH = BASE_DIR / "data" / "sales_clean.csv"
TEXT_COLUMNS = ["order_id", "category", "channel", "region"]
NUMERIC_COLUMNS = [
    "quantity",
    "unit_price",
    "discount",
    "sales_amount",
    "customer_rating",
    "order_hour",
]
REQUIRED_COLUMNS = ["order_id", "order_date", *TEXT_COLUMNS[1:], *NUMERIC_COLUMNS]


def clean_data(raw_data):
    """清洗销售订单并返回清洗后的数据和各项处理数量。"""
    data = raw_data.copy()
    data.columns = data.columns.str.strip()
    raw_rows = len(data)

    for column in TEXT_COLUMNS:
        data[column] = data[column].astype("string").str.strip()
        data[column] = data[column].replace("", pd.NA)

    before = len(data)
    data = data.drop_duplicates(subset="order_id", keep="first")
    duplicate_rows = before - len(data)

    data["order_date"] = pd.to_datetime(data["order_date"], errors="coerce", format="mixed")
    for column in NUMERIC_COLUMNS:
        data[column] = pd.to_numeric(data[column], errors="coerce")

    before = len(data)
    data = data.dropna(subset=REQUIRED_COLUMNS)
    missing_rows = before - len(data)

    expected_amount = data["quantity"] * data["unit_price"] * data["discount"]
    valid_mask = (
        (data["quantity"] > 0)
        & (data["quantity"] % 1 == 0)
        & (data["unit_price"] > 0)
        & (data["sales_amount"] > 0)
        & data["discount"].between(0, 1, inclusive="right")
        & data["customer_rating"].between(1, 5)
        & data["order_hour"].between(0, 23)
        & (data["order_hour"] % 1 == 0)
        & ((data["sales_amount"] - expected_amount).abs() <= 0.05)
    )
    before = len(data)
    data = data.loc[valid_mask].copy()
    invalid_rows = before - len(data)

    grouped_amount = data.groupby("category")["sales_amount"]
    q1 = grouped_amount.transform(lambda values: values.quantile(0.25))
    q3 = grouped_amount.transform(lambda values: values.quantile(0.75))
    iqr = q3 - q1
    lower_bound = (q1 - 3 * iqr).clip(lower=0)
    upper_bound = q3 + 3 * iqr
    outlier_mask = (data["sales_amount"] < lower_bound) | (data["sales_amount"] > upper_bound)
    outlier_rows = int(outlier_mask.sum())
    data = data.loc[~outlier_mask].copy()

    data["quantity"] = data["quantity"].astype(int)
    data["order_hour"] = data["order_hour"].astype(int)
    data["sales_amount"] = data["sales_amount"].round(2)
    data["unit_price"] = data["unit_price"].round(2)
    data["discount"] = data["discount"].round(2)
    data["customer_rating"] = data["customer_rating"].round(1)
    data = data.sort_values(["order_date", "order_id"]).reset_index(drop=True)

    stats = {
        "raw_rows": raw_rows,
        "duplicate_rows": duplicate_rows,
        "missing_rows": missing_rows,
        "invalid_rows": invalid_rows,
        "outlier_rows": outlier_rows,
        "clean_rows": len(data),
    }
    return data, stats


def run_preprocessing(input_path=RAW_DATA_PATH, output_path=CLEAN_DATA_PATH):
    raw_data = pd.read_csv(input_path, encoding="utf-8-sig")
    clean, stats = clean_data(raw_data)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(output_path, index=False, encoding="utf-8-sig", date_format="%Y-%m-%d")
    return clean, stats


def filter_sales_data(data, start_date, end_date, categories=None, channels=None, regions=None):
    mask = data["order_date"].between(pd.Timestamp(start_date), pd.Timestamp(end_date))
    if categories:
        mask &= data["category"].isin(categories)
    if channels:
        mask &= data["channel"].isin(channels)
    if regions:
        mask &= data["region"].isin(regions)
    return data.loc[mask].copy()


def calculate_metrics(data):
    if data.empty:
        return {
            "total_sales": 0.0,
            "order_count": 0,
            "average_order_value": 0.0,
            "monthly_growth": None,
        }

    monthly_sales = data.groupby(data["order_date"].dt.to_period("M"))["sales_amount"].sum()
    monthly_growth = None
    if len(monthly_sales) >= 2 and monthly_sales.iloc[-2] != 0:
        monthly_growth = (monthly_sales.iloc[-1] - monthly_sales.iloc[-2]) / monthly_sales.iloc[-2]

    return {
        "total_sales": float(data["sales_amount"].sum()),
        "order_count": int(data["order_id"].nunique()),
        "average_order_value": float(data["sales_amount"].sum() / data["order_id"].nunique()),
        "monthly_growth": float(monthly_growth) if monthly_growth is not None else None,
    }


if __name__ == "__main__":
    _, summary = run_preprocessing()
    for name, value in summary.items():
        print(f"{name}: {value}")
