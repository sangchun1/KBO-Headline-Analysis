import argparse
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path


def get_terms(title, kiwi):
    # Remove leading bracketed datelines such as [잠실=...] and normalize English terms to uppercase.
    title = re.sub(r"^\s*(\[[^\]]+\]\s*)+", "", title)
    stopwords = {"KBO", "리그", "프로야구", "야구", "기자", "사진", "영상"}
    return {
        token.form.upper() for token in kiwi.tokenize(title)
        if token.tag in {"NNG", "NNP", "SL"}
        and len(token.form) > 1 and token.form.upper() not in stopwords
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("data/daily"))
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    parser.add_argument("--font", type=Path, required=True)
    parser.add_argument("--keywords", nargs="+", default=["FA", "트레이드", "부상", "관중"])
    args = parser.parse_args()
    if not args.font.is_file():
        parser.error("--font에 실제 한글 폰트 경로를 지정하세요.")
    paths = sorted(args.data.glob("*.csv"))
    if not paths:
        parser.error("수집된 일별 CSV가 없습니다.")
    from kiwipiepy import Kiwi
    from matplotlib import pyplot as plt
    from matplotlib.font_manager import FontProperties
    from wordcloud import WordCloud

    kiwi = Kiwi()
    seen = set()
    totals = Counter()
    counts = defaultdict(Counter)
    for path in paths:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["url"] in seen:
                    continue
                seen.add(row["url"])
                month = row["date"][:7]
                totals[month] += 1
                counts[month].update(get_terms(row["title"], kiwi))
    if not totals:
        parser.error("분석할 기사가 없습니다.")

    args.out.mkdir(parents=True, exist_ok=True)
    months = sorted(totals)
    keywords = list(dict.fromkeys(word.upper() for word in args.keywords))
    cloud = WordCloud(font_path=str(args.font), width=1000, height=600,
                      background_color="white", random_state=42)
    with (args.out / "monthly_keywords.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["month", "keyword", "article_count", "total_articles", "share"])
        for month in months:
            frequencies = counts[month]
            terms = frequencies.keys() | set(keywords)
            for word in sorted(terms, key=lambda word: (-frequencies[word], word)):
                writer.writerow([month, word, frequencies[word], totals[month],
                                 frequencies[word] / totals[month]])
            if frequencies:
                cloud.generate_from_frequencies(dict(sorted(frequencies.items())))
                cloud.to_file(str(args.out / f"wordcloud_{month}.png"))

    fig, ax = plt.subplots(figsize=(10, 4))
    for word in keywords:
        shares = [100 * counts[month][word] / totals[month] for month in months]
        ax.plot(months, shares, marker="o", label=word)
    ax.set_ylabel("Share of articles (%)")
    ax.tick_params(axis="x", labelrotation=45)
    ax.legend(prop=FontProperties(fname=str(args.font)))
    fig.tight_layout()
    fig.savefig(args.out / "keyword_trends.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
