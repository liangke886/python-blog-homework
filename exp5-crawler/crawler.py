# -*- coding: utf-8 -*-
"""
实验五：爬虫开发实验 —— 博客园新闻列表爬虫

目标网站：https://news.cnblogs.com/ （公开新闻列表页，服务端渲染的静态 HTML）
提取字段：文章标题(title)、发布时间(publish_time)、作者(author)、链接(link)
输出结果：result.csv（UTF-8 带 BOM，Excel 可直接打开中文不乱码）

设计要点（对应实验步骤 4 的代码审查与工程化重构）：
1. 面向对象：封装 NewsCrawler 类，职责分离为 fetch / parse / save / crawl。
2. 反爬合规：设置浏览器 User-Agent；请求间隔 >= 2 秒；网络异常最多重试 3 次。
3. 健壮性：字段缺失时填空字符串，单条解析失败不影响整体；页面获取失败跳过该页。
4. 可复现：所有路径相对脚本所在目录，可从任意工作目录运行。
"""

import os
import time
import logging
from dataclasses import dataclass, asdict
from typing import List, Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
import pandas as pd

# ----------------------------- 配置区 -----------------------------
BASE_URL = "https://news.cnblogs.com/"
# 浏览器 User-Agent 伪装，避免被站点当作默认 requests 客户端拦截
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}
REQUEST_INTERVAL = 2.0   # 请求间隔（秒），不低于实验要求的 2 秒
MAX_RETRIES = 3          # 网络超时/异常重试次数
TIMEOUT = 15             # 单次请求超时（秒）
# ------------------------------------------------------------------


@dataclass
class NewsItem:
    """一条新闻的结构化数据。"""
    title: str = ""
    publish_time: str = ""
    author: str = ""
    link: str = ""


class NewsCrawler:
    """新闻列表爬虫：请求 -> 解析 -> 持久化。"""

    def __init__(self, base_url: str = BASE_URL, headers: Optional[dict] = None,
                 interval: float = REQUEST_INTERVAL, max_retries: int = MAX_RETRIES,
                 timeout: int = TIMEOUT):
        self.base_url = base_url.rstrip("/") + "/"
        self.interval = interval
        self.max_retries = max_retries
        self.timeout = timeout
        # 使用 Session 复用连接，提升多页抓取效率
        self.session = requests.Session()
        self.session.headers.update(headers or HEADERS)

    # ---------- 步骤 2：发送请求并获取 HTML ----------
    def fetch(self, url: str) -> Optional[str]:
        """请求指定 URL，返回 HTML 文本；失败重试 max_retries 次，仍失败返回 None。"""
        for attempt in range(1, self.max_retries + 1):
            try:
                resp = self.session.get(url, timeout=self.timeout)
                resp.raise_for_status()
                resp.encoding = resp.apparent_encoding  # 自动识别编码，避免中文乱码
                logging.info("抓取成功: %s (status=%s, 长度=%d)",
                             url, resp.status_code, len(resp.text))
                return resp.text
            except requests.RequestException as exc:
                logging.warning("第 %d/%d 次请求失败 %s -> %s: %s",
                                attempt, self.max_retries, url, type(exc).__name__, exc)
                if attempt < self.max_retries:
                    time.sleep(self.interval)
        logging.error("重试 %d 次后仍失败，放弃: %s", self.max_retries, url)
        return None

    # ---------- 步骤 2/3：解析 HTML 提取字段 ----------
    def parse(self, html: str) -> List[NewsItem]:
        """解析列表页 HTML，返回 NewsItem 列表；单条异常跳过，不中断整体。"""
        soup = BeautifulSoup(html, "html.parser")
        items: List[NewsItem] = []
        for block in soup.select("div.news_block"):
            try:
                a = block.select_one("h2.news_entry a")
                # 字段缺失时填空字符串，保证列对齐、程序不崩溃
                title = a.get_text(strip=True) if a else ""
                link = urljoin(self.base_url, a["href"]) if a and a.has_attr("href") else ""

                footer = block.select_one(".entry_footer")
                author = ""
                publish_time = ""
                if footer is not None:
                    author_node = footer.select_one("a.gray")
                    author = author_node.get_text(strip=True) if author_node else ""
                    time_node = footer.select_one("span.gray")
                    publish_time = time_node.get_text(strip=True) if time_node else ""

                items.append(NewsItem(title=title, publish_time=publish_time,
                                      author=author, link=link))
            except Exception as exc:  # noqa: BLE001 - 单条容错
                logging.warning("解析单条记录失败，已跳过: %s", exc)
                continue
        return items

    # ---------- 步骤 3：数据持久化 ----------
    def save_csv(self, items: List[NewsItem], output_path: str) -> None:
        """将结果写入 CSV（utf-8-sig 带 BOM，Excel 打开中文不乱码）。"""
        df = pd.DataFrame([asdict(it) for it in items],
                          columns=["title", "publish_time", "author", "link"])
        df.to_csv(output_path, index=False, encoding="utf-8-sig")
        logging.info("已写入 %d 条到 %s", len(df), output_path)

    # ---------- 编排：抓取（可多页） ----------
    def crawl(self, max_pages: int = 1, output: str = "result.csv") -> List[NewsItem]:
        """抓取 max_pages 页列表并保存到 output，返回全部记录。"""
        all_items: List[NewsItem] = []
        for page in range(1, max_pages + 1):
            url = self.base_url if page == 1 else f"{self.base_url}?page={page}"
            html = self.fetch(url)
            if html is None:
                logging.error("第 %d 页获取失败，跳过", page)
                continue
            page_items = self.parse(html)
            all_items.extend(page_items)
            print(f"[第 {page} 页] 解析到 {len(page_items)} 条记录")
            if page < max_pages:
                time.sleep(self.interval)  # 页间礼貌等待

        self.save_csv(all_items, output)
        # 终端打印成功抓取条数（验收标准）
        print(f"\n成功抓取 {len(all_items)} 条新闻，已保存到: {output}")
        return all_items


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )
    base_dir = os.path.dirname(os.path.abspath(__file__))
    output_path = os.path.join(base_dir, "result.csv")

    crawler = NewsCrawler()
    items = crawler.crawl(max_pages=1, output=output_path)

    # 打印前 3 条做直观校验（对应步骤 2 的最小化验证）
    if items:
        print("\n前 3 条预览：")
        for it in items[:3]:
            print(f"  - {it.title} | {it.publish_time} | {it.author} | {it.link}")


if __name__ == "__main__":
    main()

