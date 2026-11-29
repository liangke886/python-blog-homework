# 本地文档智能审查与摘要 Agent 实验报告

## 一、实验目的

1. 掌握 Python 批量文件读取与文本预处理的方法。
2. 熟练运用 jieba 库完成中文分词、停用词过滤、加载自定义专业词典。
3. 掌握 wordcloud 库参数配置，生成具有业务意义的词云可视化图像。
4. 体验 Vibe Coding 工作流，学会编写结构化 Prompt 引导 AI 完成代码架构设计与实现。

## 二、实验环境

- Python 版本：3.11.9（≥3.8）
- 依赖库：jieba、wordcloud、matplotlib、numpy、pillow
- 开发工具：PyCharm
- 部署平台：GitHub + GitHub Pages

环境安装命令：

```bash
pip install jieba wordcloud matplotlib numpy pillow
```

## 三、实验需求边界（Vibe Coding 准备）

输入：存放多个 txt 文档的文件夹路径、停用词表、自定义专业词典。

处理流程：批量读取文件 → 文本清洗 → 加载自定义词典 → jieba 精确模式分词 → 过滤停用词、空白与单字符词汇 → 统计词频。

输出：Top50 高频词词云 PNG 图片；保存关键词汇总报告 `report.txt`。

**约束：**增加异常处理，捕获文件不存在、编码错误；配置中文字体，解决中文方框乱码。

## 四、结构化 Prompt（Vibe Coding 使用）

将下面 Prompt 交给 AI，用来生成项目基础代码框架：

```text
需求背景：我需要开发一个本地文档分析工具，用于批量处理文件夹中的文本文件，提取高频词并生成词云。
明确约束：
1. 使用 os 遍历指定目录下的所有 .txt 文件。
2. 使用 jieba 进行分词，要求支持加载自定义词典 user_dict.txt 和停用词表 stopwords.txt。
3. 使用 wordcloud 生成词云，需指定中文字体路径 font_path='msyh.ttc'，背景色为白色，尺寸为 1000x800。
4. 代码需包含详细的注释，并处理可能的文件读取异常。
输出要求：请提供完整的 Python 代码，并简要说明如何配置停用词表和自定义词典。
```

## 五、项目文件结构

```text
exp3-doc-agent/
├─ doc_analyze.py          # 主程序
├─ docs/                   # 待分析文本目录
│  └─ test1.txt            # UTF-8 示例文档
├─ stopwords.txt           # 停用词表，一行一个词
├─ user_dict.txt           # jieba 自定义专业词典
├─ report.txt              # 输出：Top50 词频汇总报告
├─ document_wordcloud.png  # 输出：词云可视化图片
├─ index.html              # GitHub Pages 实验报告网页
└─ README.md               # 本实验报告
```

## 六、完整核心代码

完整程序见 [doc_analyze.py](doc_analyze.py)。核心实现如下：

```python
import os
from collections import Counter

import jieba
import matplotlib.pyplot as plt
from wordcloud import WordCloud


BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def analyze_documents(folder_path, font_path, stopwords_file=None, user_dict=None,
                      output_dir=BASE_DIR):
    """批量分析文档，保存 Top50 词频报告和词云图片。"""
    if not os.path.isdir(folder_path):
        print(f"文档目录不存在: {folder_path}")
        return
    if not os.path.isfile(font_path):
        print(f"中文字体文件不存在: {font_path}")
        return

    # 1. 加载自定义词典；文件异常时使用 jieba 默认词典继续处理。
    if user_dict:
        try:
            jieba.load_userdict(user_dict)
        except FileNotFoundError:
            print(f"自定义词典不存在，将使用默认词典: {user_dict}")
        except (OSError, UnicodeError) as exc:
            print(f"自定义词典加载失败，将使用默认词典: {exc}")

    # 默认停用词与自定义停用词合并，避免传入路径失效时失去基础过滤。
    stopwords = {
        "的", "了", "和", "在", "是", "我", "你", "他", "我们", "他们",
        "为", "以", "等", "并", "对", "与",
    }
    if stopwords_file:
        try:
            with open(stopwords_file, "r", encoding="utf-8") as file:
                stopwords.update(line.strip() for line in file if line.strip())
        except FileNotFoundError:
            print(f"停用词表不存在，将使用默认停用词: {stopwords_file}")
        except (OSError, UnicodeError) as exc:
            print(f"停用词表读取失败，将使用默认停用词: {exc}")

    # 2. 批量读取 docs 目录中的 txt 文档，单篇失败不影响其他文档。
    all_words = []
    txt_files = sorted(
        filename for filename in os.listdir(folder_path)
        if filename.lower().endswith(".txt")
    )
    if not txt_files:
        print(f"目录中没有 txt 文档: {folder_path}")
        return

    for filename in txt_files:
        file_path = os.path.join(folder_path, filename)
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                text = file.read()
        except (OSError, UnicodeError) as exc:
            print(f"处理文件 {filename} 时发生错误: {exc}")
            continue

        for word in jieba.lcut(text):
            word = word.strip()
            if len(word) > 1 and word not in stopwords:
                all_words.append(word)
        print(f"成功处理文件: {filename}")

    if not all_words:
        print("未提取到有效词汇，请检查文档内容、停用词表或文件编码。")
        return

    # 3. 统计词频并保存 Top50 报告。
    top_50_words = Counter(all_words).most_common(50)
    print(f"\nTop 50 高频词：\n{top_50_words}")

    os.makedirs(output_dir, exist_ok=True)
    report_path = os.path.join(output_dir, "report.txt")
    with open(report_path, "w", encoding="utf-8") as file:
        file.write("=====文档分析Top50高频词报告=====\n")
        for word, count in top_50_words:
            file.write(f"{word} : {count}\n")
    print(f"\n词频报告已保存至: {report_path}")

    # 4. 生成词云；固定随机状态以保证每次生成的布局一致。
    wordcloud = WordCloud(
        font_path=font_path,
        width=1000,
        height=800,
        background_color="white",
        max_words=50,
        collocations=False,
        random_state=42,
    )
    wordcloud.generate_from_frequencies(dict(top_50_words))

    plt.figure(figsize=(10, 8))
    plt.imshow(wordcloud, interpolation="bilinear")
    plt.axis("off")
    plt.title("本地文档高频词云分析")
    plt.show()
    plt.close()

    output_image = os.path.join(output_dir, "document_wordcloud.png")
    wordcloud.to_file(output_image)
    print(f"词云图片已保存至: {output_image}")


if __name__ == "__main__":
    # 所有路径均相对于脚本定位，可从任意工作目录运行。
    analyze_documents(
        folder_path=os.path.join(BASE_DIR, "docs"),
        font_path=r"C:\Windows\Fonts\msyh.ttc",
        stopwords_file=os.path.join(BASE_DIR, "stopwords.txt"),
        user_dict=os.path.join(BASE_DIR, "user_dict.txt"),
    )
```

## 七、运行方法与实验结果

在本目录执行：

```bash
python doc_analyze.py
```

程序使用脚本所在目录定位输入和输出文件，因此也可以从其他工作目录运行。Windows 环境默认使用微软雅黑字体 `C:\Windows\Fonts\msyh.ttc`。

运行结果：

1. 控制台打印成功处理的文件名和 Top50 高频词列表。
2. 自动生成 [report.txt](report.txt)，当前示例提取到 45 个不同关键词。
3. 自动生成 [document_wordcloud.png](document_wordcloud.png)，尺寸为 1000×800，中文显示正常。
4. 词频最高的三个词为“文档”（3 次）、“AI”（2 次）和“完成”（2 次）。

词云效果图：

![本地文档高频词云](document_wordcloud.png)

## 八、实验注意事项

1. wordcloud 中文乱码方框：必须指定系统中实际存在的中文字体；本实验使用 Windows 微软雅黑 `msyh.ttc`。
2. `docs/test1.txt`、`stopwords.txt`、`user_dict.txt` 均须使用 UTF-8 编码，词典和停用词表每行存放一个词语。
3. 待分析文档须放在 `docs` 目录；程序会按文件名排序处理所有 `.txt` 文件，后缀不区分大小写。
4. Vibe Coding 开发技巧：不要一次性写全部需求，分模块调试：文件读取 → 分词统计 → 词云生成。

## 九、Agent 进阶拓展方向

1. 蒙特卡洛模拟：针对文档不确定性指标编写模拟脚本，做概率分布预测。
2. 对接大模型 API：将 Top50 关键词送入大模型，自动生成文档审查意见与摘要。
3. watchdog 监控文件夹：新增文档自动执行整套分析，实现无人值守智能 Agent。

## 十、实验总结

本次实验完成本地文档智能审查 Agent 原型，实现了批量读取文本、jieba 分词、停用词过滤、词频统计和词云可视化。通过结构化 Prompt 辅助 AI 编码，并补充了目录检查、文件异常处理、脚本相对路径和可复现的词云布局。实验报告通过 GitHub Pages 发布，用于在线展示与作业提交。
