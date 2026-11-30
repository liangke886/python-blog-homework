# 实验一：Python Vibe Coding 实操

> 本实验按课程考核要求完成两个考题：
> 1. **Excel 报表生成脚本**（必做）—— 数据清洗 + 多维统计 + 多工作表输出；
> 2. **FastAPI 记账接口** —— 增删查改中的新增/查询/汇总 + 参数校验 + 测试。
>
> 全流程遵循「先澄清需求、再分步生成、每步运行验证、最后人工审查」的 Vibe Coding 工作流。

---

## 一、项目结构

```text
exp1-vibe-coding/
├─ src/
│  ├─ excel_report.py        # 考题一：清洗 + 统计 + 生成 report.xlsx
│  └─ ledger_api.py          # 考题二：FastAPI 记账服务（SQLite）
├─ tests/
│  ├─ conftest.py
│  ├─ test_excel_report.py   # 正常 + 3 个异常用例
│  └─ test_ledger_api.py     # 新增/校验/筛选分页/汇总
├─ tools/
│  └─ generate_sample_data.py# 生成含脏数据的样例 sales_raw.xlsx
├─ data/
│  └─ sales_raw.xlsx         # 样例原始数据（只读）
├─ output/
│  ├─ report.xlsx            # 运行产物：四工作表报表
│  └─ run_log.txt            # 运行与测试结果记录
├─ docs/
│  ├─ 需求澄清清单.md
│  ├─ AI协作过程记录.md
│  └─ 复盘.md
├─ requirements.txt
├─ index.html                # GitHub Pages 实验报告
└─ README.md
```

## 二、环境与安装

- Python 3.10+（本项目在 3.11.9 验证）
- 依赖：pandas、openpyxl、fastapi、uvicorn、pytest、httpx

```bash
cd exp1-vibe-coding
pip install -r requirements.txt
```

## 三、考题一：Excel 报表生成脚本

### 3.1 清洗规则

1. 删除关键字段（日期、销售员、产品、数量、单价、地区）缺失的行（含空值与纯空白字符串）；
2. 剔除数量 ≤ 0 的异常行；
3. 按全字段去重；
4. 计算销售额 = 数量 × 单价（保留 2 位小数）。

> 原始文件只读，所有结果写入 `output/report.xlsx`。

### 3.2 输出工作表

| 工作表 | 内容 |
|--------|------|
| 明细清洗后 | 清洗后的全部明细，附「销售额」列 |
| 按销售员 | 销售员、销售额合计（降序） |
| 按地区 | 地区、销售额合计（降序） |
| 总览 | 有效明细行数、总销售额 |

### 3.3 运行

```bash
python tools/generate_sample_data.py   # 可选：重新生成样例数据
python src/excel_report.py             # 默认读 data/sales_raw.xlsx，写 output/report.xlsx
```

也支持自定义路径：

```bash
python src/excel_report.py --input data/sales_raw.xlsx --output output/report.xlsx
```

### 3.4 实际运行结果

```text
[完成] 报表已生成: output/report.xlsx
  有效明细: 30 行
  总销售额: 24024.90 元
  按销售员:
    张三: 8330.10 元
    王五: 7255.50 元
    李四: 5856.30 元
    赵六: 2583.00 元
  按地区:
    西南: 9817.90 元
    华北: 7797.00 元
    华南: 5257.60 元
    华东: 1152.40 元
```

样例数据共 37 行，其中 2 行重复、1 行销售员缺失、1 行单价缺失、1 行销售员为空白、1 行负数量、1 行零数量，清洗后保留 **30 行有效明细**。

### 3.5 异常输入处理

文件不存在、缺少必需字段、空文件、清洗后无有效数据时，脚本会输出中文可读错误并以非零码退出。例如：

```text
[错误] 缺少必需字段: 单价, 地区
```

## 四、考题二：FastAPI 记账接口

### 4.1 启动服务

```bash
uvicorn src.ledger_api:app --reload
```

启动后访问 `http://127.0.0.1:8000/docs` 查看交互式接口文档。
数据库默认写入 `data/ledger.db`，可用环境变量 `LEDGER_DB` 覆盖。

### 4.2 接口说明

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/records` | 新增流水：`amount>0`、`type∈{收入,支出}`、`date=YYYY-MM-DD`、`category` 非空 |
| GET | `/records` | 按 `type`、`category`、`start_date`、`end_date` 筛选，`page`/`page_size` 分页 |
| GET | `/summary` | 返回区间内 `income_total`、`expense_total`、`balance` |

### 4.3 调用示例

```bash
# 新增
curl -X POST http://127.0.0.1:8000/records \
  -H "Content-Type: application/json" \
  -d '{"amount":100,"type":"收入","category":"工资","date":"2026-11-01"}'

# 查询（类型 + 分页）
curl "http://127.0.0.1:8000/records?type=%E6%94%AF%E5%87%BA&page=1&page_size=10"

# 汇总
curl "http://127.0.0.1:8000/summary?start_date=2026-11-01&end_date=2026-11-30"
```

### 4.4 结构化错误

非法参数统一返回 4xx，结构如下：

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "请求参数校验失败",
    "details": [
      {"type": "value_error", "loc": ["body", "amount"], "msg": "Input should be greater than 0"}
    ]
  }
}
```

- 字段校验失败：422 `VALIDATION_ERROR`
- 日期格式错误：400 `INVALID_DATE`
- 日期区间倒置：400 `INVALID_RANGE`

### 4.5 并发写入说明

每次读写使用独立 SQLite 连接，并开启 WAL 模式与 30s busy timeout；进程内写操作额外用 `threading.Lock` 串行化，避免同一进程多线程并发写导致的竞争。
跨进程场景依赖 SQLite WAL + 超时重试保证基本一致；更高并发可替换为 PostgreSQL。

## 五、测试

```bash
python -m pytest -q
```

结果：

```text
.................                                                        [100%]
17 passed, 1 warning in 2.36s
```

覆盖内容：

- **考题一**：正常清洗与报表数值、缺失字段、空文件、无有效数据、原始文件未被修改；
- **考题二**：新增成功、金额/类型/日期/分类校验失败、按类型/分类/日期筛选、分页、区间倒置、汇总结余。

## 六、交付物对照

| 考核要求 | 位置 |
|----------|------|
| 需求澄清清单 | `docs/需求澄清清单.md` |
| 可运行源代码 + README | `src/`、本文件 |
| 测试用例与运行结果 | `tests/`、`output/run_log.txt` |
| AI 协作过程记录 | `docs/AI协作过程记录.md` |
| 文字复盘 | `docs/复盘.md` |

## 七、备注

- 本目录为实验一独立目录，与仓库内其他实验（`exp3-doc-agent`、`exp5-crawler`、`list_tuple_set_lab`）互不影响。
- 报告网页见 [`index.html`](index.html)。
