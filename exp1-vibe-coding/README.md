# 实验一：Python Vibe Coding 实操

本实验按课程考核要求完成两个考题：

1. **考题一（必做）**：Excel 销售数据清洗与报表生成；
2. **考题二**：FastAPI 简易记账接口。

整个过程遵循「先写需求澄清清单 → 拆分任务交给 AI → 每步运行验证 → 人工审查」的 Vibe Coding 流程。

## 一、运行环境

- Python >= 3.10（本机验证版本 3.11.9）
- 安装依赖：

```bash
pip install -r requirements.txt
```

也可以直接安装：

```bash
pip install pandas openpyxl fastapi uvicorn pytest httpx -i https://pypi.tuna.tsinghua.edu.cn/simple
```

## 二、目录说明

```text
实验一目录/
├─ sales_raw.xlsx           # 样例原始数据（只读，含空值、重复行、负数量）
├─ sales_report.py          # 考题一：清洗 + 统计 + 生成 report.xlsx
├─ main_api.py              # 考题二：FastAPI 记账服务（SQLite）
├─ test_sales_report.py     # 考题一测试：清洗规则与异常输入
├─ test_api.py              # 考题二测试：新增、筛选分页、汇总、非法参数
├─ report.xlsx              # 考题一运行产物（4 个工作表）
├─ test_result.txt          # pytest 实际运行结果
├─ requirement_clear.md     # 需求澄清清单
├─ ai_process.md            # AI 协作过程记录
├─ experiment_review.md     # 开发复盘
├─ requirements.txt
└─ README.md
```

## 三、考题一：Excel 报表生成脚本

### 3.1 清洗规则

1. 删除关键字段（日期、销售员、产品、数量、单价、地区）缺失的行，包含空值与纯空白字符串；
2. 剔除数量 <= 0 的异常行；
3. 按全字段去重；
4. 计算销售额 = 数量 × 单价。

> 原始文件只读，结果只写入同目录下的 `report.xlsx`，不会修改 `sales_raw.xlsx`。

### 3.2 输出工作表

| 工作表 | 内容 |
|--------|------|
| 明细清洗后 | 清洗后的全部明细，附「销售额」列 |
| 按销售员 | 销售员、销售额合计（降序） |
| 按地区 | 地区、销售额合计（降序） |
| 总览 | 有效明细行数、月度总销售额 |

### 3.3 运行

在实验一目录下执行：

```bash
python sales_report.py
```

样例数据共 14 行，其中 2 行重复、2 行关键字段缺失、1 行销售员为空白、1 行负数量、1 行零数量；清洗后保留 **7 行**有效明细：

```text
[完成]报表已生成：.../report.xlsx
  有效明细：7 行
  月度总销售额：829.00 元
  按销售员：
    张三: 414.00 元
    李四: 200.00 元
    赵六: 140.00 元
    王五: 75.00 元
  按地区：
    桂林: 414.00 元
    南宁: 215.00 元
    梧州: 200.00 元
```

人工核对：按销售员合计 414 + 200 + 140 + 75 = 829.00；按地区合计 414 + 215 + 200 = 829.00，与总览月度总额一致。

文件不存在、缺少必需字段、空文件、清洗后无有效数据时，脚本会输出中文提示并停止，不会生成错误报表。

## 四、考题二：FastAPI 记账接口

### 4.1 启动服务

```bash
python main_api.py
```

启动后打开交互式接口文档：`http://127.0.0.1:8000/docs`

数据库为同目录下的 `records.db`（SQLite）。

### 4.2 接口说明

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/records` | 新增流水：金额 > 0、类型为收入/支出、日期为 YYYY-MM-DD、分类非空 |
| GET | `/records` | 按类型、分类、日期区间筛选，支持 `page` / `page_size` 分页，返回 `total` |
| GET | `/summary` | 返回区间内收入合计、支出合计与结余 |

### 4.3 调用示例

```bash
# 新增
curl -X POST http://127.0.0.1:8000/records -H "Content-Type: application/json" -d "{\"amount\":100,\"rtype\":\"收入\",\"category\":\"工资\",\"rdate\":\"2026-11-01\"}"

# 查询（类型 + 分页）
curl "http://127.0.0.1:8000/records?rtype=%E6%94%AF%E5%87%BA&page=1&page_size=10"

# 汇总
curl "http://127.0.0.1:8000/summary?date_start=2026-11-01&date_end=2026-11-30"
```

### 4.4 错误处理

- 请求体字段非法（金额 <= 0、类型非法、日期格式错误、分类为空）：返回 422，响应体包含结构化 `detail`；
- 查询参数非法（页码 < 1、`page_size` 超出 1~100、日期格式错误、日期区间倒置）：返回 4xx，响应体包含 `code` / `message`。

### 4.5 并发写入说明

每次请求使用独立的 SQLite 连接，开启 WAL 模式并设置 10 秒 busy timeout；进程内写操作额外使用 `threading.Lock` 串行化。单进程并发写入不会错乱，跨进程场景由 SQLite 文件锁与超时机制提供基本保证。

## 五、测试

在实验一目录下执行：

```bash
python -m pytest -v
```

实际结果：**16 passed**，完整输出见 `test_result.txt`。

覆盖内容：

- 考题一：清洗规则（缺失值、空白值、负数量、零数量、重复行）、统计数值、文件不存在、空文件；
- 考题二：新增成功、金额/类型/日期/分类校验失败、按类型/分类/日期筛选、分页、汇总统计、非法分页参数、日期区间倒置。

## 六、交付物对照

| 考核要求 | 位置 |
|----------|------|
| 需求澄清清单 | `requirement_clear.md` |
| 可运行源代码 + README | `sales_report.py`、`main_api.py`、本文件 |
| 测试用例与运行结果 | `test_sales_report.py`、`test_api.py`、`test_result.txt` |
| AI 协作过程记录 | `ai_process.md` |
| 文字复盘 | `experiment_review.md` |
