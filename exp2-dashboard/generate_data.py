import calendar
import csv
import random
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_PATH = BASE_DIR / "data" / "sales_raw.csv"
RNG = random.Random(202506)

CATEGORY_PRICES = {
    "数码产品": (399, 2499),
    "家居生活": (39, 499),
    "服饰鞋包": (79, 699),
    "美妆个护": (29, 399),
    "食品饮料": (19, 199),
    "图书文具": (15, 159),
}
CATEGORY_WEIGHTS = [0.18, 0.18, 0.20, 0.16, 0.16, 0.12]
CHANNELS = ["天猫", "京东", "抖音", "微信小程序", "线下门店"]
CHANNEL_WEIGHTS = [0.27, 0.24, 0.20, 0.17, 0.12]
REGIONS = ["华东", "华南", "华北", "华中", "西南", "西北", "东北"]
REGION_WEIGHTS = [0.27, 0.20, 0.18, 0.13, 0.11, 0.06, 0.05]
MONTH_COUNTS = [220, 240, 260, 280, 310, 340]


def make_order(sequence, year, month):
    day = RNG.randint(1, calendar.monthrange(year, month)[1])
    category = RNG.choices(list(CATEGORY_PRICES), weights=CATEGORY_WEIGHTS, k=1)[0]
    low, high = CATEGORY_PRICES[category]
    unit_price = RNG.randint(low, high)
    quantity = RNG.choices([1, 2, 3, 4, 5], weights=[0.48, 0.27, 0.13, 0.08, 0.04], k=1)[0]
    discount = RNG.choice([0.75, 0.80, 0.85, 0.90, 0.95, 1.00])
    sales_amount = round(quantity * unit_price * discount, 2)
    order_hour = RNG.choices(
        list(range(8, 24)),
        weights=[2, 3, 4, 5, 6, 7, 7, 6, 6, 8, 10, 12, 11, 9, 6, 3],
        k=1,
    )[0]
    return {
        "order_id": f"SO{year}{sequence:06d}",
        "order_date": f"{year}-{month:02d}-{day:02d}",
        "category": category,
        "channel": RNG.choices(CHANNELS, weights=CHANNEL_WEIGHTS, k=1)[0],
        "region": RNG.choices(REGIONS, weights=REGION_WEIGHTS, k=1)[0],
        "quantity": quantity,
        "unit_price": unit_price,
        "discount": discount,
        "sales_amount": sales_amount,
        "customer_rating": round(min(5.0, max(1.0, RNG.gauss(4.55, 0.40))), 1),
        "order_hour": order_hour,
    }


def build_dataset():
    orders = []
    sequence = 1
    for month, count in enumerate(MONTH_COUNTS, start=1):
        for _ in range(count):
            orders.append(make_order(sequence, 2025, month))
            sequence += 1

    duplicate = dict(orders[10])
    duplicate["channel"] = "重复导入"
    orders.append(duplicate)

    invalid_cases = [
        ("BAD_DATE", {"order_date": "2025-02-30"}),
        ("BLANK_CATEGORY", {"category": ""}),
        ("BAD_QUANTITY", {"quantity": -1}),
        ("BAD_PRICE", {"unit_price": 0}),
        ("BAD_DISCOUNT", {"discount": 1.2}),
        ("BAD_AMOUNT", {"sales_amount": -50}),
        ("BAD_RATING", {"customer_rating": 8}),
        ("BLANK_REGION", {"region": ""}),
        ("BAD_MISMATCH", {"sales_amount": 888.88}),
        (
            "OUTLIER",
            {
                "category": "数码产品",
                "quantity": 1,
                "unit_price": 999999,
                "discount": 1.0,
                "sales_amount": 999999,
            },
        ),
    ]
    template = orders[100]
    for order_id, changes in invalid_cases:
        row = dict(template)
        row["order_id"] = order_id
        row.update(changes)
        orders.append(row)
    return orders


def main():
    orders = build_dataset()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(orders[0]))
        writer.writeheader()
        writer.writerows(orders)
    print(f"已生成 {len(orders)} 条原始记录：{OUTPUT_PATH}")


if __name__ == "__main__":
    main()
