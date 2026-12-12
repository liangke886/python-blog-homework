# -*- coding: utf-8 -*-
"""
实验五 · 进阶挑战：动态渲染页面的爬取方案

很多现代网站（Vue / React 单页应用）的数据由浏览器执行 JS 后异步渲染，
requests 只能拿到初始空壳 HTML，BeautifulSoup 自然解析不到内容。
此时需要用「浏览器自动化」驱动真实内核把页面跑起来，再取渲染后的 DOM。

本模块通过继承 NewsCrawler，仅重写 fetch() 为 Selenium 浏览器抓取，
parse / save 逻辑完全复用，方便与静态方案做代码复杂度与运行效率对比。

依赖（本环境未预装，按需安装）：
    pip install "selenium>=4.10"
Selenium 4.6+ 内置 Selenium Manager，会自动下载匹配的浏览器驱动；
本机需安装 Chrome 或 Edge 浏览器。

运行：
    python dynamic_crawler.py
"""

import os
import sys
import time
import logging

# 让脚本可从任意工作目录运行：把自身目录加入 sys.path 以便导入 crawler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from crawler import NewsCrawler  # noqa: E402

try:
    from selenium import webdriver  # noqa: F401
    from selenium.webdriver.chrome.options import Options as ChromeOptions
    from selenium.webdriver.edge.options import Options as EdgeOptions
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    SELENIUM_OK = True
except ImportError:
    SELENIUM_OK = False

from bs4 import BeautifulSoup  # noqa: E402

HEADLESS_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
WAIT_TIMEOUT = 15  # 等待列表节点渲染的最长秒数


class DynamicNewsCrawler(NewsCrawler):
    """用真实浏览器渲染页面后再抓取，其余逻辑复用父类。"""

    def _build_driver(self):
        """优先 Chrome，其次 Edge；均不可用时抛出明确异常。"""
        if not SELENIUM_OK:
            raise RuntimeError(
                "未安装 selenium，请先执行: pip install selenium>=4.10"
            )
        for factory, options_cls in (
            (webdriver.Chrome, ChromeOptions),
            (webdriver.Edge, EdgeOptions),
        ):
            try:
                opts = options_cls()
                opts.add_argument("--headless=new")
                opts.add_argument("--disable-gpu")
                opts.add_argument("--no-sandbox")
                opts.add_argument(f"--user-agent={HEADLESS_UA}")
                return factory(options=opts)
            except Exception:  # noqa: BLE001 - 当前浏览器不可用，尝试下一个
                continue
        raise RuntimeError("未找到可用的 Chrome / Edge 浏览器，无法启动动态渲染抓取。")

    def fetch(self, url: str):
        """驱动浏览器加载页面，等待列表节点出现后返回渲染后的 HTML。"""
        driver = self._build_driver()
        try:
            driver.get(url)
            # 等待关键列表节点渲染完成，避免拿到未渲染的空壳
            WebDriverWait(driver, WAIT_TIMEOUT).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.news_block"))
            )
            time.sleep(1)  # 再稳 1 秒，等异步字段补齐
            html = driver.page_source
            logging.info("动态渲染抓取成功: %s (DOM 长度=%d)", url, len(html))
            return html
        finally:
            driver.quit()

    # parse / save_csv / crawl 全部继承自 NewsCrawler，无需重写


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )
    base_dir = os.path.dirname(os.path.abspath(__file__))
    output = os.path.join(base_dir, "result_dynamic.csv")
    crawler = DynamicNewsCrawler()
    items = crawler.crawl(max_pages=1, output=output)
    print(f"\n动态渲染方案成功抓取 {len(items)} 条，已保存到: {output}")
    if items:
        print("前 3 条预览：")
        for it in items[:3]:
            print(f"  - {it.title} | {it.publish_time} | {it.author} | {it.link}")


if __name__ == "__main__":
    main()

