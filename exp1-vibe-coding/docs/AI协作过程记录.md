# AI 协作过程记录

> 记录关键对话摘要与代码修改轨迹，体现「分步生成 → 运行验证 → Code Review」的 Vibe Coding 流程。

## 一、总体协作方式

1. **先澄清，再生成**：先把考核文档拆成「目标 / 输入输出 / 边界 / 验收」四项（见 `需求澄清清单.md`），再让 AI 分模块实现。
2. **小步交付**：拆成「样例数据 → Excel 脚本 → 测试 → 记账接口 → 测试」五步，每步产出后立即运行验证。
3. **每步只做一件事**：不让 AI 一次性生成整个工程，避免错误叠加难以定位。
4. **人工审查关键点**：清洗规则、异常边界、SQL 注入、并发写入等节点逐条复核。

## 二、关键对话摘要

| 阶段 | 给 AI 的关键指令（摘要） | 产出与处理 |
|------|--------------------------|------------|
| 需求澄清 | 「先只做需求澄清，不要写代码：把两个考题拆成目标、输入输出、边界、验收标准」 | 产出需求澄清清单，确认清洗顺序与异常场景 |
| 样例数据 | 「写一个固定随机种子的脚本，生成含空值、重复行、负数量、零数量、空白销售员的 `sales_raw.xlsx`」 | `tools/generate_sample_data.py`，可复现样例 |
| 考题一实现 | 「读取 Excel → 校验字段/空文件 → 清洗 → 三项统计 → 写四个工作表；异常抛可读错误」 | `src/excel_report.py` |
| 考题一验证 | 「写 pytest：1 个正常用例 + 缺失字段/空文件/无有效数据 3 个异常用例，并断言原始文件未被修改」 | `tests/test_excel_report.py` |
| 缺陷定位 | 「为什么空白销售员没被过滤？」 | 发现 pandas 3.x 字符串列 dtype 变化导致的兼容缺陷并修复（见下） |
| 考题二实现 | 「FastAPI + SQLite：POST /records 校验、GET /records 筛选分页、GET /summary 汇总；非法参数返回 4xx 结构化错误」 | `src/ledger_api.py` |
| 考题二验证 | 「pytest 覆盖新增、校验失败、筛选分页、汇总与区间非法」 | `tests/test_ledger_api.py` |

## 三、代码修改轨迹（关键 diff）

### 3.1 空白关键字段过滤缺陷（人工审查发现并修复）

现象：样例中销售员为空格字符串 `"  "` 的行没有被过滤，导致「按销售员」出现空名。

```diff
  # 1) 删除关键字段缺失的行（NaN 或纯空白字符串）
  for col in REQUIRED_COLUMNS:
      cleaned = cleaned[cleaned[col].notna()]
-     if cleaned[col].dtype == object:
-         cleaned = cleaned[cleaned[col].astype(str).str.strip() != ""]
+     # pandas 3.x 的字符串列 dtype 为 "str" 而非 object，统一按字符串去空白判断
+     cleaned = cleaned[cleaned[col].astype(str).str.strip() != ""]
```

原因：pandas 3.x 默认字符串类型由 `object` 变为 `str`，`dtype == object` 判断失效。
处理：改为无条件去空白判断；并在测试样例中补充「空白销售员」行，防止回归。

### 3.2 原始文件只读

- 仅使用 `pd.read_excel` 读取，输出始终写入独立的 `output/report.xlsx`；
- 测试中断言「运行前后原始文件字节一致」。

### 3.3 结构化错误统一出口

```python
@app.exception_handler(RequestValidationError)
async def _validation_handler(_request, exc):
    return JSONResponse(status_code=422, content={
        "error": {"code": "VALIDATION_ERROR", "message": "请求参数校验失败",
                  "details": jsonable_encoder(exc.errors())}
    })
```

- Pydantic 校验失败（金额、类型、日期、分类）统一为 422；
- 手写校验（日期格式、区间倒置）返回 400，错误体结构一致。

## 四、验证记录

- `python src/excel_report.py`：有效明细 30 行，总销售额 24024.90 元（详见 `output/run_log.txt`）。
- `python -m pytest -q`：**17 passed**（Excel 4 个用例 + 记账接口 13 个用例/参数化项）。
