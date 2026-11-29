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
