# 实验五：爬虫开发实验报告

> 目标网站：[博客园新闻列表](https://news.cnblogs.com/)（公开新闻列表页，服务端渲染的静态 HTML）
> 提取字段：文章标题（title）、发布时间（publish_time）、作者（author）、链接（link）
> 输出结果：`result.csv`（UTF-8 带 BOM，Excel 可直接打开中文不乱码）

---

## 一、实验目的

1. 掌握 Vibe Coding 的核心工作流（意图定义、任务拆解、验证闭环），改变传统逐行编写代码的习惯。
2. 学会使用结构化 Prompt 驱动 AI 生成 Python 爬虫代码（基于 `requests` 与 `BeautifulSoup`）。
3. 掌握对 AI 生成代码的审查、调试与重构能力，建立反爬合规意识。

## 二、实验环境

- Python 版本：3.11.9（≥3.9）
- 核心依赖：`requests 2.34.2`、`beautifulsoup4 4.15.0`、`pandas 3.1.1`
- 开发工具：AI 编程助手 + 本地 Python 环境
- 部署平台：GitHub + GitHub Pages

环境安装命令：

```bash
pip install -r requirements.txt
```

## 三、实验需求边界（Vibe Coding 准备）

- **输入**：目标网站列表页 URL —— `https://news.cnblogs.com/`
- **处理流程**：发送请求获取 HTML → BeautifulSoup 解析 → 提取标题/时间/作者/链接 → 写入 CSV
- **输出**：`result.csv`（列：`title, publish_time, author, link`），并在终端打印成功抓取条数
- **约束**：
  - 使用 `requests` + `BeautifulSoup`；
  - 必须设置浏览器 `User-Agent` 伪装；
  - 请求间隔不低于 2 秒；
  - 遇到网络超时需重试 3 次；
  - 字段缺失时填空字符串，避免程序崩溃；
  - CSV 编码为 UTF-8（带 BOM 以兼容 Excel 中文）。

## 四、结构化 Prompt（步骤 1：需求澄清）

按照「角色 + 目标 + 约束 + 验收标准」的格式编写初始 Prompt，而不是直接说「帮我写个爬虫」：

```text
你是 Python 后端工程师。我需要编写一个静态网页爬虫。
目标：抓取【https://news.cnblogs.com/】的列表页，提取标题、时间、作者、链接。
约束：使用 requests 和 BeautifulSoup；必须设置 User-Agent 伪装；请求间隔不低于 2 秒；遇到网络超时需重试 3 次。
验收：输出 result.csv 文件，并在终端打印成功抓取条数。
```

## 五、分步生成与最小化验证（步骤 2）

> 核心约束：禁止让 AI 一次性生成所有代码，必须「需求澄清 → 分步生成 → 运行验证 → 报错反馈」迭代。

### 5.1 第一步：仅生成「发送请求并获取 HTML」的代码

```python
import requests

url = "https://news.cnblogs.com/"
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
}
resp = requests.get(url, headers=headers, timeout=15)
resp.encoding = resp.apparent_encoding
print("status:", resp.status_code, "length:", len(resp.text))
```

**运行验证（实际输出）：**

```text
status: 200 length: 69205
```

状态码 200 且返回 69205 字节 HTML，请求跑通，进入下一步。

### 5.2 第二步：生成「解析 HTML 提取字段」的代码，打印前 3 条

先检查页面结构（`div.news_block` 为每条新闻容器），再提取四字段：

```python
from bs4 import BeautifulSoup
from urllib.parse import urljoin

soup = BeautifulSoup(html, "html.parser")
for block in soup.select("div.news_block")[:3]:
    a = block.select_one("h2.news_entry a")
    title = a.get_text(strip=True)
    link = urljoin("https://news.cnblogs.com/", a["href"])
    footer = block.select_one(".entry_footer")
    author = footer.select_one("a.gray").get_text(strip=True)
    publish_time = footer.select_one("span.gray").get_text(strip=True)
    print(title, "|", publish_time, "|", author, "|", link)
```

**运行验证（实际输出）：**

```text
全球AI数学大会战！48小时攻破2400道难题，幕后竟是18岁少年 | 2026-11-29 22:27 | itwriter | https://news.cnblogs.com/n/846931/
OpenAI、Claude撞车VP≠VNP！7.3万行Lean全绿，还不算完 | 2026-11-29 22:22 | itwriter | https://news.cnblogs.com/n/846930/
黎曼猜想证明3天后，数学多米诺骨牌被引爆！已攻破17项百年猜想 | 2026-11-29 21:18 | itwriter | https://news.cnblogs.com/n/846929/
```

四字段解析正确，逻辑验证通过。

## 六、数据持久化与异常处理（步骤 3）

要求 AI 将解析后的数据写入 CSV，并补充异常处理：

- 使用 `pandas.DataFrame.to_csv` 写出，编码 `utf-8-sig`（带 BOM，Excel 打开中文不乱码）；
- 任一字段缺失时填空字符串 `""`，保证列对齐、程序不崩溃；
- 单条记录解析异常时 `try/except` 跳过，不影响其余记录；
- 某一页获取失败时跳过该页并记录日志，不中断整体流程。

**运行后的完整性校验（实际输出）：**

```text
shape: (30, 4)
columns: ['title', 'publish_time', 'author', 'link']
null counts:
title           0
publish_time    0
author          0
link            0
```

30 行 × 4 列，列名正确，无空值，数据对齐。

## 七、代码审查与工程化重构（步骤 4）

将全部代码喂回 AI，输入 Prompt：

> 请审查这段代码，指出潜在的性能瓶颈或安全隐患，并将其重构为面向对象的类结构（如 NewsCrawler 类），保持功能不变。

**审查发现的问题：**

| 问题 | 说明 | 重构措施 |
|------|------|----------|
| 过程式脚本，职责耦合 | 请求、解析、写文件混在顶层 | 封装为 `NewsCrawler` 类，拆分为 `fetch / parse / save_csv / crawl` |
| 每次请求新建连接 | 多页抓取时重复握手开销 | 使用 `requests.Session` 复用连接 |
| 缺少统一编码处理 | 中文站点易乱码 | `resp.encoding = resp.apparent_encoding` 自动识别 |
| 异常粒度粗 | 单条失败可能拖垮整页 | 逐条 `try/except`，单条容错 |
| 路径写死 | 换工作目录即失效 | 基于 `__file__` 定位输出路径 |

**重构后的类结构（核心见 [crawler.py](crawler.py)）：**

```text
NewsItem          # dataclass：title / publish_time / author / link
NewsCrawler
  ├─ fetch(url)        # 请求 + 重试（最多 3 次）+ 编码识别
  ├─ parse(html)       # BeautifulSoup 解析，单条容错
  ├─ save_csv(items)   # pandas 写出 UTF-8-sig CSV
  └─ crawl(max_pages)  # 编排多页抓取，页间间隔 ≥2 秒
```

重构前后核心逻辑（提取字段、重试、间隔）保持不变，可读性与可维护性提升，且通过再次运行确认功能未被破坏。

## 八、项目文件结构

本实验统一放在 `exp5-crawler` 目录，与仓库中的其他实验（`exp3-doc-agent`、`list_tuple_set_lab`）隔离，单独维护：

```text
exp5-crawler/
├─ crawler.py            # 主程序：NewsCrawler 类（静态页面方案，已运行验证）
├─ dynamic_crawler.py    # 进阶挑战：Selenium 动态渲染方案（继承复用，语法已校验）
├─ requirements.txt      # 依赖清单
├─ result.csv            # 输出：30 条新闻数据（UTF-8 BOM）
├─ index.html            # GitHub Pages 实验报告网页
└─ README.md             # 本实验报告
```

## 九、运行方法与实验结果

在本目录执行：

```bash
pip install -r requirements.txt
python crawler.py
```

> 程序使用脚本所在目录定位输出文件，因此也可以从其他工作目录运行。

**实际控制台输出：**

```text
00:35:08 [INFO] 抓取成功: https://news.cnblogs.com/ (status=200, 长度=69205)
[第 1 页] 解析到 30 条记录
00:35:08 [INFO] 已写入 30 条到 .../exp5-crawler/result.csv

成功抓取 30 条新闻，已保存到: .../exp5-crawler/result.csv

前 3 条预览：
  - 全球AI数学大会战！48小时攻破2400道难题，幕后竟是18岁少年 | 2026-11-29 22:27 | itwriter | https://news.cnblogs.com/n/846931/
  - OpenAI、Claude撞车VP≠VNP！7.3万行Lean全绿，还不算完 | 2026-11-29 22:22 | itwriter | https://news.cnblogs.com/n/846930/
  - 黎曼猜想证明3天后，数学多米诺骨牌被引爆！已攻破17项百年猜想 | 2026-11-29 21:18 | itwriter | https://news.cnblogs.com/n/846929/
```

**`result.csv` 前 5 条预览：**

| title | publish_time | author | link |
|-------|--------------|--------|------|
| 全球AI数学大会战！48小时攻破2400道难题，幕后竟是18岁少年 | 2026-11-29 22:27 | itwriter | https://news.cnblogs.com/n/846931/ |
| OpenAI、Claude撞车VP≠VNP！7.3万行Lean全绿，还不算完 | 2026-11-29 22:22 | itwriter | https://news.cnblogs.com/n/846930/ |
| 黎曼猜想证明3天后，数学多米诺骨牌被引爆！已攻破17项百年猜想 | 2026-11-29 21:18 | itwriter | https://news.cnblogs.com/n/846929/ |
| 黎曼猜想压缩成功！MIT全票通过：7.6万行紧凑证明无误 | 2026-11-29 15:06 | itwriter | https://news.cnblogs.com/n/846928/ |
| 人均套现2.8亿美元！Anthropic七位联创被曝：IPO当天套现近20亿美元 | 2026-11-29 15:03 | itwriter | https://news.cnblogs.com/n/846927/ |

验收标准全部满足：生成 `result.csv`，列名正确，UTF-8 编码，数据对齐，终端打印成功抓取条数（30 条）。

## 十、进阶挑战：动态渲染方案对比

**问题**：若目标网站是 Vue / React 单页应用（SPA），数据由浏览器执行 JS 后异步渲染，`requests` 只能拿到初始空壳 HTML，`BeautifulSoup` 解析不到内容。

**方案**：用浏览器自动化（Selenium）驱动真实内核把页面跑起来，等待列表节点渲染完成后再取 `page_source`，解析逻辑完全复用。

`dynamic_crawler.py` 通过继承 `NewsCrawler`，**仅重写 `fetch()`** 为浏览器渲染抓取，`parse / save_csv / crawl` 全部复用，便于做方案对比：

| 对比维度 | 静态方案（requests + BS4） | 动态方案（Selenium） |
|----------|---------------------------|----------------------|
| 代码复杂度 | 低，请求即得 HTML | 中，需启动浏览器、等待渲染、管理驱动 |
| 运行效率 | 高（单页 < 1s） | 低（需启动浏览器，单页数秒） |
| 资源占用 | 极低 | 高（需浏览器内核与驱动） |
| 依赖 | requests / beautifulsoup4 / pandas | + selenium + Chrome/Edge 浏览器 |
| 适用场景 | 服务端渲染的静态页面 | JS 异步渲染的 SPA 页面 |
| 反爬对抗 | 弱（无 JS 执行指纹） | 强（真实浏览器指纹，但也更易被识别为自动化） |

> 说明：当前实验环境未预装 `selenium` 与浏览器，`dynamic_crawler.py` 已通过 `py_compile` 语法校验，需在具备 Chrome/Edge 的环境中执行 `pip install selenium>=4.10` 后运行 `python dynamic_crawler.py`。本实验主方案（`crawler.py`）已在当前环境完整运行并产出 `result.csv`。

## 十一、反爬合规与注意事项

1. **合规意识**：仅抓取公开新闻列表页，遵守目标站点 `robots.txt` 与使用条款，不用于商业用途，不高频请求。
2. **礼貌爬取**：设置浏览器 `User-Agent` 伪装；页间请求间隔 ≥ 2 秒；网络异常最多重试 3 次，避免对站点造成压力。
3. **编码兼容**：CSV 使用 `utf-8-sig`（带 BOM），Excel 双击打开中文不乱码；若用纯文本编辑器查看，BOM 会显示为开头的一个不可见字符，属正常现象。
4. **路径可移植**：输出路径基于 `__file__` 定位，可从任意工作目录运行脚本。
5. **容错设计**：字段缺失填空字符串、单条解析失败跳过、单页获取失败跳过，保证程序健壮不崩溃。
6. **Vibe Coding 技巧**：不要一次性让 AI 写完全部代码，按「请求 → 解析 → 持久化 → 重构」分步生成并逐步验证。

## 十二、实验总结

本次实验完成了一个可运行的静态网页爬虫：选定博客园新闻列表页，用 `requests` + `BeautifulSoup` 提取标题、发布时间、作者、链接四字段，通过 `pandas` 持久化为 UTF-8 CSV，实际抓取 30 条数据且列名、编码、数据对齐均通过校验。

开发过程严格遵循 Vibe Coding 工作流：先用「角色 + 目标 + 约束 + 验收」结构化 Prompt 澄清需求，再分步生成「请求获取 HTML」与「解析提取字段」并分别运行验证，随后补充 CSV 持久化与异常处理，最后将过程式代码审查并重构为 `NewsCrawler` 面向对象结构，确认核心逻辑未被破坏。进阶挑战部分给出了 Selenium 动态渲染方案，并从代码复杂度、运行效率、依赖与适用场景等维度与静态方案做了对比。

