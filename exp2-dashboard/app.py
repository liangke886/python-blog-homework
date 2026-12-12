from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from data_pipeline import calculate_metrics, filter_sales_data


BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "sales_clean.csv"
CHART_CONFIG = {"displayModeBar": False, "responsive": True}
CHANNEL_ORDER = ["天猫", "京东", "抖音", "微信小程序", "线下门店"]
COLORS = ["#4C8DFF", "#7BDFF2", "#7C6FF0", "#F4B860", "#55D6A9", "#F27D98", "#9AA9BC"]

st.set_page_config(page_title="电商销售数据看板", layout="wide")

st.markdown(
    """
    <style>
    .stApp {
        background:
            radial-gradient(circle at 85% 0%, rgba(42, 91, 160, 0.18), transparent 32%),
            linear-gradient(180deg, #0B1220 0%, #0D1525 100%);
    }
    .block-container {
        max-width: 1600px;
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
    }
    [data-testid="stHeader"] { background: rgba(11, 18, 32, 0.7); }
    [data-testid="stSidebar"] { background: #101A2B; }
    .dashboard-header {
        padding: 0.25rem 0 1.1rem;
        border-bottom: 1px solid rgba(123, 223, 242, 0.13);
        margin-bottom: 1.15rem;
    }
    .dashboard-kicker {
        color: #7BDFF2;
        font-size: 0.76rem;
        font-weight: 700;
        letter-spacing: 0.18em;
        margin-bottom: 0.35rem;
    }
    .dashboard-title {
        color: #F4F7FB;
        font-size: clamp(1.7rem, 2.5vw, 2.55rem);
        font-weight: 750;
        letter-spacing: 0.02em;
        line-height: 1.25;
    }
    .dashboard-subtitle {
        color: #91A2B9;
        font-size: 0.92rem;
        margin-top: 0.45rem;
    }
    .section-heading {
        color: #E8EEF8;
        font-size: 1.08rem;
        font-weight: 700;
        border-left: 3px solid #4C8DFF;
        padding-left: 0.65rem;
        margin: 1.05rem 0 0.15rem;
    }
    .section-caption {
        color: #7F91A9;
        font-size: 0.78rem;
        padding-left: 0.95rem;
        margin-bottom: 0.65rem;
    }
    [data-testid="stMetric"] {
        min-height: 124px;
        padding: 18px 20px;
        border: 1px solid rgba(114, 150, 199, 0.22);
        border-radius: 14px;
        background: linear-gradient(145deg, rgba(23, 37, 60, 0.98), rgba(16, 27, 46, 0.98));
        box-shadow: 0 12px 30px rgba(0, 0, 0, 0.15);
    }
    [data-testid="stMetricLabel"] { color: #91A2B9; font-size: 0.86rem; }
    [data-testid="stMetricValue"] { color: #F4F7FB; font-size: 1.75rem; font-weight: 700; }
    .scope-note {
        color: #9FB0C6;
        background: rgba(27, 43, 68, 0.58);
        border: 1px solid rgba(114, 150, 199, 0.14);
        border-radius: 9px;
        padding: 0.7rem 0.85rem;
        font-size: 0.82rem;
        line-height: 1.6;
    }
    .dashboard-footer {
        color: #71849C;
        text-align: center;
        font-size: 0.78rem;
        padding-top: 1.2rem;
    }
    div[data-testid="stDownloadButton"] button { border-radius: 8px; }
    @media (max-width: 768px) {
        .block-container { padding-left: 1rem; padding-right: 1rem; }
        [data-testid="stMetric"] { min-height: 105px; padding: 14px; }
        [data-testid="stMetricValue"] { font-size: 1.35rem; }
    }
    </style>
    <div class="dashboard-header">
        <div class="dashboard-kicker">E-COMMERCE OPERATIONS</div>
        <div class="dashboard-title">电商销售数据看板</div>
        <div class="dashboard-subtitle">2025 年上半年 · 订单、渠道、品类与区域经营分析</div>
    </div>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data():
    return pd.read_csv(DATA_PATH, encoding="utf-8-sig", parse_dates=["order_date"])


def section(title, caption):
    st.markdown(
        f'<div class="section-heading">{title}</div><div class="section-caption">{caption}</div>',
        unsafe_allow_html=True,
    )


def style_figure(figure, height=350):
    figure.update_layout(
        height=height,
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Microsoft YaHei, sans-serif", "color": "#B9C6D9"},
        margin={"l": 22, "r": 22, "t": 34, "b": 24},
        hoverlabel={"bgcolor": "#17253C", "font": {"color": "#F4F7FB"}},
    )
    figure.update_xaxes(gridcolor="rgba(145,162,185,0.10)", zeroline=False)
    figure.update_yaxes(gridcolor="rgba(145,162,185,0.12)", zeroline=False)
    return figure


data = load_data()
minimum_date = data["order_date"].min().date()
maximum_date = data["order_date"].max().date()

with st.sidebar:
    st.markdown("### 数据筛选")
    st.caption("筛选条件将同步作用于全部图表和明细数据")
    selected_dates = st.date_input(
        "订单日期",
        value=(minimum_date, maximum_date),
        min_value=minimum_date,
        max_value=maximum_date,
    )
    selected_categories = st.multiselect(
        "商品品类",
        options=sorted(data["category"].unique()),
        placeholder="全部品类",
    )
    selected_channels = st.multiselect(
        "销售渠道",
        options=sorted(data["channel"].unique()),
        placeholder="全部渠道",
    )
    selected_regions = st.multiselect(
        "销售区域",
        options=sorted(data["region"].unique()),
        placeholder="全部区域",
    )
    st.markdown(
        f'<div class="scope-note">完整数据范围<br>{minimum_date} 至 {maximum_date}<br>有效订单 {len(data):,} 条</div>',
        unsafe_allow_html=True,
    )

if not isinstance(selected_dates, tuple) or len(selected_dates) != 2:
    st.info("请选择完整的开始日期和结束日期。")
    st.stop()

filtered = filter_sales_data(
    data,
    selected_dates[0],
    selected_dates[1],
    categories=selected_categories,
    channels=selected_channels,
    regions=selected_regions,
)
if filtered.empty:
    st.warning("当前筛选条件下没有订单，请调整筛选条件。")
    st.stop()

metrics = calculate_metrics(filtered)
section("数据概览", f"当前筛选范围共 {metrics['order_count']:,} 笔订单 · {selected_dates[0]} 至 {selected_dates[1]}")
card1, card2, card3, card4 = st.columns(4)
card1.metric("销售总额", f"¥{metrics['total_sales']:,.2f}")
card2.metric("订单总数", f"{metrics['order_count']:,}")
card3.metric("平均客单价", f"¥{metrics['average_order_value']:,.2f}")
growth = metrics["monthly_growth"]
card4.metric("销售额环比增长", f"{growth:+.2%}" if growth is not None else "暂无环比")

section("维度统计", "品类销售对比与渠道订单结构")
category_column, channel_column = st.columns([1.65, 1])
with category_column:
    category_sales = (
        filtered.groupby("category", as_index=False)
        .agg(sales_amount=("sales_amount", "sum"), order_count=("order_id", "nunique"))
        .sort_values("sales_amount", ascending=False)
    )
    category_figure = px.bar(
        category_sales,
        x="category",
        y="sales_amount",
        text="sales_amount",
        color="sales_amount",
        color_continuous_scale=["#27486F", "#4C8DFF", "#7BDFF2"],
        labels={"category": "", "sales_amount": "销售额（元）"},
        title="各品类销售额",
    )
    category_figure.update_traces(
        texttemplate="¥%{text:,.0f}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate="%{x}<br>销售额：¥%{y:,.2f}<extra></extra>",
    )
    category_figure.update_coloraxes(showscale=False)
    st.plotly_chart(style_figure(category_figure), width="stretch", config=CHART_CONFIG)

with channel_column:
    channel_sales = filtered.groupby("channel", as_index=False)["sales_amount"].sum()
    channel_figure = px.pie(
        channel_sales,
        names="channel",
        values="sales_amount",
        hole=0.62,
        color="channel",
        color_discrete_map={name: COLORS[index] for index, name in enumerate(CHANNEL_ORDER)},
        title="销售渠道占比",
    )
    channel_figure.update_traces(
        textinfo="percent",
        textfont={"size": 12},
        hovertemplate="%{label}<br>销售额：¥%{value:,.2f}<br>占比：%{percent}<extra></extra>",
    )
    channel_figure.update_layout(
        showlegend=True,
        legend={"orientation": "h", "y": -0.16, "x": 0.5, "xanchor": "center", "font": {"size": 11}},
        annotations=[{"text": "渠道结构", "x": 0.5, "y": 0.5, "showarrow": False, "font": {"size": 16}}],
    )
    st.plotly_chart(style_figure(channel_figure, 390), width="stretch", config=CHART_CONFIG)

section("趋势分析", "每日销售额及 7 日移动平均，平滑短期波动")
daily_sales = filtered.set_index("order_date")["sales_amount"].resample("D").sum()
moving_average = daily_sales.rolling(window=7, min_periods=1).mean()
trend_figure = go.Figure()
trend_figure.add_trace(
    go.Scatter(
        x=daily_sales.index,
        y=daily_sales.values,
        mode="lines",
        name="每日销售额",
        line={"color": "#4C8DFF", "width": 2},
        fill="tozeroy",
        fillcolor="rgba(76,141,255,0.10)",
        hovertemplate="%{x|%Y-%m-%d}<br>销售额：¥%{y:,.2f}<extra></extra>",
    )
)
trend_figure.add_trace(
    go.Scatter(
        x=moving_average.index,
        y=moving_average.values,
        mode="lines",
        name="7 日移动平均",
        line={"color": "#F4B860", "width": 2.4, "dash": "dash"},
        hovertemplate="%{x|%Y-%m-%d}<br>7 日均值：¥%{y:,.2f}<extra></extra>",
    )
)
trend_figure.update_layout(
    xaxis_title="",
    yaxis_title="销售额（元）",
    legend={"orientation": "h", "y": 1.10, "x": 1, "xanchor": "right"},
    hovermode="x unified",
)
st.plotly_chart(style_figure(trend_figure, 360), width="stretch", config=CHART_CONFIG)

section("多维分析", "区域销售排行与订单时段分布")
region_column, heatmap_column = st.columns([1, 1.55])
with region_column:
    region_sales = (
        filtered.groupby("region", as_index=False)["sales_amount"]
        .sum()
        .sort_values("sales_amount", ascending=True)
    )
    region_figure = px.bar(
        region_sales,
        x="sales_amount",
        y="region",
        orientation="h",
        text="sales_amount",
        color="sales_amount",
        color_continuous_scale=["#27486F", "#55D6A9"],
        labels={"sales_amount": "销售额（元）", "region": ""},
        title="区域销售排行",
    )
    region_figure.update_traces(
        texttemplate="¥%{text:,.0f}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate="%{y}<br>销售额：¥%{x:,.2f}<extra></extra>",
    )
    region_figure.update_coloraxes(showscale=False)
    st.plotly_chart(style_figure(region_figure, 390), width="stretch", config=CHART_CONFIG)

with heatmap_column:
    weekday_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    period_names = ["早间 8–9", "午间 10–12", "下午 13–17", "晚间 18–21", "夜间 22–23"]
    heatmap_data = filtered.copy()
    heatmap_data["weekday"] = heatmap_data["order_date"].dt.day_of_week.map(dict(enumerate(weekday_names)))
    heatmap_data["period"] = pd.cut(
        heatmap_data["order_hour"],
        bins=[7, 9, 12, 17, 21, 23],
        labels=period_names,
    )
    sales_heatmap = heatmap_data.pivot_table(
        index="weekday",
        columns="period",
        values="sales_amount",
        aggfunc="sum",
        observed=False,
    ).reindex(index=weekday_names, columns=period_names).fillna(0)
    heatmap_figure = px.imshow(
        sales_heatmap,
        text_auto=".2s",
        aspect="auto",
        color_continuous_scale=["#101A2B", "#244C75", "#4C8DFF", "#7BDFF2"],
        labels={"x": "下单时段", "y": "", "color": "销售额"},
        title="星期与下单时段销售热力图",
    )
    heatmap_figure.update_coloraxes(showscale=False)
    heatmap_figure.update_traces(hovertemplate="%{y} · %{x}<br>销售额：¥%{z:,.2f}<extra></extra>")
    st.plotly_chart(style_figure(heatmap_figure, 390), width="stretch", config=CHART_CONFIG)

section("明细数据", "按订单日期倒序排列，可排序并下载当前筛选结果")
display_columns = {
    "order_id": "订单编号",
    "order_date": "订单日期",
    "category": "商品品类",
    "channel": "销售渠道",
    "region": "销售区域",
    "quantity": "购买数量",
    "unit_price": "商品单价",
    "discount": "成交折扣",
    "sales_amount": "销售额",
    "customer_rating": "顾客评分",
    "order_hour": "下单小时",
}
detail_data = filtered.sort_values(["order_date", "order_id"], ascending=[False, False])[
    list(display_columns)
].rename(columns=display_columns)
st.dataframe(
    detail_data,
    width="stretch",
    hide_index=True,
    height=390,
    column_config={
        "订单日期": st.column_config.DateColumn(format="YYYY-MM-DD"),
        "商品单价": st.column_config.NumberColumn(format="¥ %.2f"),
        "销售额": st.column_config.NumberColumn(format="¥ %.2f"),
        "成交折扣": st.column_config.NumberColumn(format="%.2f"),
        "顾客评分": st.column_config.NumberColumn(format="%.1f"),
    },
)
st.download_button(
    "下载筛选数据 CSV",
    data=filtered.to_csv(index=False).encode("utf-8-sig"),
    file_name="filtered_sales.csv",
    mime="text/csv",
)
st.markdown(
    '<div class="dashboard-footer">数据来源：模拟电商订单 · 已完成去重、缺失值、非法值与异常值处理</div>',
    unsafe_allow_html=True,
)
