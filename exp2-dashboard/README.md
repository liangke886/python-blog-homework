# 实验二：电商销售数据看板

基于 Streamlit、Pandas 和 Plotly 实现的交互式销售数据看板。数据为 2025 年上半年模拟电商订单，覆盖 6 个商品品类、5 个销售渠道和 7 个销售区域。

## 功能

- 数据卡片：销售总额、订单总数、平均客单价、销售额环比增长率。
- 维度统计：品类销售额柱状图、渠道销售额环形图。
- 趋势分析：每日销售额折线与 7 日移动平均线。
- 多维分析：区域销售排行、星期与下单时段销售热力图。
- 联动筛选：按订单日期、商品品类、销售渠道、销售区域筛选，全部组件同步更新。
- 明细数据：订单表格排序、字段格式化、当前筛选结果 CSV 下载。
- 数据预处理：重复记录、缺失字段、非法数值、金额不一致及分类异常值处理。

## 运行

在本目录执行：

```powershell
python -m pip install -r requirements.txt
streamlit run app.py
```

浏览器打开 `http://localhost:8501`。

## 项目结构

```text
exp2-dashboard/
├── app.py                       # 看板页面与可视化组件
├── data_pipeline.py             # 数据清洗、筛选与指标计算
├── generate_data.py             # 固定随机种子的模拟数据生成
├── data/
│   ├── sales_raw.csv            # 含待清洗记录的原始数据
│   └── sales_clean.csv          # 看板使用的有效订单数据
├── dashboard.png                # 看板成品截图
├── test_data_pipeline.py        # 数据处理自动化测试
├── test_result.txt              # 验证结果
├── experiment_report.md         # 实验报告
└── requirements.txt             # Python 依赖
```

## 数据说明

原始数据共 1661 条。清洗时先按订单编号去重，再检查关键字段、数值范围与订单金额关系，最后按商品品类使用 3 倍四分位距识别极端销售额。清洗后保留 1628 条有效订单。

| 处理项目 | 数量 |
| --- | ---: |
| 重复记录 | 1 |
| 关键字段缺失或无法解析 | 3 |
| 非法数值或金额不一致 | 6 |
| 分类销售额异常值 | 23 |
| 最终有效记录 | 1628 |

指标口径：

- 销售总额：筛选范围内 `sales_amount` 之和。
- 订单总数：筛选范围内订单编号去重计数。
- 平均客单价：销售总额除以订单总数。
- 销售额环比增长率：最后一个自然月销售额相对前一个自然月销售额的变化率。

## 重新生成与验证

```powershell
python generate_data.py
python data_pipeline.py
python -m pytest -q
```

数据生成使用固定随机种子，重复执行可得到相同数据。完整实验过程、版面草图和结果分析见 [experiment_report.md](experiment_report.md)。
