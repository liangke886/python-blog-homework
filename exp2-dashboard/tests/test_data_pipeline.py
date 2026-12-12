from pathlib import Path

import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from data_pipeline import calculate_metrics, clean_data, filter_sales_data


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_PATH = BASE_DIR / "data" / "sales_raw.csv"
CLEAN_PATH = BASE_DIR / "data" / "sales_clean.csv"
INVALID_IDS = {
    "BAD_DATE",
    "BLANK_CATEGORY",
    "BAD_QUANTITY",
    "BAD_PRICE",
    "BAD_DISCOUNT",
    "BAD_AMOUNT",
    "BAD_RATING",
    "BLANK_REGION",
    "BAD_MISMATCH",
    "OUTLIER",
}


def load_clean_data():
    return pd.read_csv(CLEAN_PATH, encoding="utf-8-sig", parse_dates=["order_date"])


def sample_order(order_id, order_date, category, channel, region, amount):
    return {
        "order_id": order_id,
        "order_date": order_date,
        "category": category,
        "channel": channel,
        "region": region,
        "quantity": 1,
        "unit_price": amount,
        "discount": 1.0,
        "sales_amount": amount,
        "customer_rating": 5.0,
        "order_hour": 12,
    }


def test_raw_data_cleaning_counts():
    raw = pd.read_csv(RAW_PATH, encoding="utf-8-sig")
    clean, stats = clean_data(raw)
    assert stats["raw_rows"] == 1661
    assert stats["duplicate_rows"] == 1
    assert stats["missing_rows"] == 3
    assert stats["invalid_rows"] == 6
    assert stats["outlier_rows"] == 23
    assert stats["clean_rows"] == len(clean) == 1628


def test_intentional_invalid_records_are_removed():
    clean = load_clean_data()
    assert INVALID_IDS.isdisjoint(set(clean["order_id"]))
    assert clean["order_id"].is_unique


def test_clean_dataset_obeys_business_rules():
    clean = load_clean_data()
    assert not clean.isna().any().any()
    assert clean["quantity"].gt(0).all()
    assert clean["unit_price"].gt(0).all()
    assert clean["discount"].gt(0).all()
    assert clean["discount"].le(1).all()
    assert clean["customer_rating"].between(1, 5).all()
    assert clean["order_hour"].between(0, 23).all()
    expected = clean["quantity"] * clean["unit_price"] * clean["discount"]
    assert ((clean["sales_amount"] - expected).abs() <= 0.05).all()


def test_saved_data_matches_reproducible_pipeline():
    raw = pd.read_csv(RAW_PATH, encoding="utf-8-sig")
    regenerated, _ = clean_data(raw)
    saved = load_clean_data()
    assert_frame_equal(regenerated, saved, check_dtype=False)


def test_filter_combines_date_and_dimensions():
    clean = load_clean_data()
    target = clean.iloc[0]
    filtered = filter_sales_data(
        clean,
        target["order_date"],
        target["order_date"],
        categories=[target["category"]],
        channels=[target["channel"]],
        regions=[target["region"]],
    )
    assert not filtered.empty
    assert filtered["order_date"].eq(target["order_date"]).all()
    assert filtered["category"].eq(target["category"]).all()
    assert filtered["channel"].eq(target["channel"]).all()
    assert filtered["region"].eq(target["region"]).all()


def test_filter_can_return_empty_dataset():
    clean = load_clean_data()
    filtered = filter_sales_data(clean, "2024-01-01", "2024-01-31")
    assert filtered.empty


def test_metrics_include_average_and_monthly_growth():
    data = pd.DataFrame(
        [
            sample_order("A1", "2025-01-02", "图书文具", "天猫", "华东", 80),
            sample_order("A2", "2025-01-20", "图书文具", "京东", "华北", 120),
            sample_order("A3", "2025-02-05", "美妆个护", "天猫", "华东", 300),
        ]
    )
    data["order_date"] = pd.to_datetime(data["order_date"])
    metrics = calculate_metrics(data)
    assert metrics["total_sales"] == pytest.approx(500)
    assert metrics["order_count"] == 3
    assert metrics["average_order_value"] == pytest.approx(500 / 3)
    assert metrics["monthly_growth"] == pytest.approx(0.5)


def test_empty_metrics_are_safe():
    data = load_clean_data().iloc[0:0]
    metrics = calculate_metrics(data)
    assert metrics == {
        "total_sales": 0.0,
        "order_count": 0,
        "average_order_value": 0.0,
        "monthly_growth": None,
    }
