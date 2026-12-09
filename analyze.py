import argparse
import csv
# import json
import re
from collections import Counter, defaultdict
from pathlib import Path


PREDICATES = {"VV", "VA", "VX", "VCP", "VCN", "XSV", "XSA"}
SUFFIXES = {"XSN", "XSV", "XSA", "XSM"}


def get_terms(title, kiwi, stopwords):
    # Remove leading bracketed datelines such as [잠실=...].
    title = re.sub(r"^\s*(\[[^\]]+\]\s*)+", "", title)
    parts = []
    previous_end = -1
    for token in kiwi.tokenize(title):
        tag = token.tag.split("-", 1)[0]
        adjacent = token.start == previous_end
        previous_end = token.end
        if tag.startswith(("J", "E")) or tag in {"SN", "NR"} or not any(
            character.isalpha() for character in token.form
        ):
            previous_end = -1
            continue
        if token.start == token.end:
            continue
        if adjacent and parts and (tag in SUFFIXES or tag == "VCP" or parts[-1][1] == "XPN"):
            stem, _ = parts[-1]
            parts[-1] = (stem + token.form, tag)
        elif tag not in SUFFIXES:
            parts.append((token.form, tag))

    terms = {
        stem.upper() + ("다" if tag in PREDICATES else "")
        for stem, tag in parts
        if tag != "XPN"
    }
    return terms - stopwords


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("data/daily"))
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    # parser.add_argument("--font", type=Path, required=True)
    parser.add_argument(
        "--use-stopwords", action=argparse.BooleanOptionalAction, default=True,
        help="Exclude terms in data/stopwords.txt (enabled by default).",
    )
    parser.add_argument("--keywords", nargs="+", default=[], help="Keywords to plot in the trend chart.")
    args = parser.parse_args()
    # if not args.font.is_file():
        # parser.error("--font에 실제 한글 폰트 경로를 지정하세요.")
    paths = sorted(args.data.glob("*.csv"))
    if not paths:
        parser.error("수집된 일별 CSV가 없습니다.")
    config_dir = Path(__file__).resolve().parent / "data"
    stopwords = set()
    if args.use_stopwords:
        stopwords_path = config_dir / "stopwords.txt"
        try:
            stopwords = {
                line.strip().upper()
                for line in stopwords_path.read_text(encoding="utf-8-sig").splitlines()
                if line.strip()
            }
        except (OSError, UnicodeError) as error:
            parser.error(f"Unable to read stopwords from {stopwords_path} ({error})")
    from kiwipiepy import Kiwi
    # from matplotlib import colormaps, pyplot as plt
    # from matplotlib.colors import ListedColormap
    # from matplotlib.font_manager import FontProperties
    # from wordcloud import WordCloud

    # colormaps_path = config_dir / "wordcloud_colormaps.json"
    # try:
        # month_colormaps = json.loads(colormaps_path.read_text(encoding="utf-8-sig"))
    # except (OSError, UnicodeError, json.JSONDecodeError) as error:
        # parser.error(f"Unable to read colormaps from {colormaps_path} ({error})")
    # if not isinstance(month_colormaps, dict):
        # parser.error(f"{colormaps_path} must map month numbers to colormap names.")
    # for month_number in range(1, 13):
        # key = f"{month_number:02d}"
        # name = month_colormaps.get(key)
        # if not isinstance(name, str) or name not in colormaps:
            # parser.error(f"Invalid or missing colormap for month {key} in {colormaps_path}.")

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
                counts[month].update(get_terms(row["title"], kiwi, stopwords))
    if not totals:
        parser.error("분석할 기사가 없습니다.")

    args.out.mkdir(parents=True, exist_ok=True)
    months = sorted(totals)
    keywords = list(dict.fromkeys(word.upper() for word in args.keywords))
    with (args.out / "monthly_keywords.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["month", "keyword", "article_count", "total_articles", "share"])
        for month in months:
            frequencies = counts[month]
            terms = frequencies.keys() | set(keywords)
            for word in sorted(terms, key=lambda word: (-frequencies[word], word)):
                writer.writerow([month, word, frequencies[word], totals[month],
                                 frequencies[word] / totals[month]])
            # if frequencies:
                # palette = colormaps[month_colormaps[month[-2:]]]
                # # Skip the palest shades to keep words readable on white.
                # ink_colors = ListedColormap([palette(0.45 + 0.55 * step / 63) for step in range(64)])
                # cloud = WordCloud(font_path=str(args.font), width=1000, height=600,
                                  # background_color="white", random_state=42, colormap=ink_colors)
                # cloud.generate_from_frequencies(dict(sorted(frequencies.items())))
                # cloud.to_file(str(args.out / f"wordcloud_{month}.png"))

    # fig, ax = plt.subplots(figsize=(10, 4))
    # ax.bar(months, [totals[month] for month in months])
    # ax.set_ylabel("Collected articles")
    # ax.tick_params(axis="x", labelrotation=45)
    # fig.tight_layout()
    # fig.savefig(args.out / "monthly_article_counts.png", dpi=150)
    # plt.close(fig)

    # if not keywords:
        # return

    # fig, ax = plt.subplots(figsize=(10, 4))
    # for word in keywords:
        # shares = [100 * counts[month][word] / totals[month] for month in months]
        # ax.plot(months, shares, marker="o", label=word)
    # ax.set_ylabel("Share of articles (%)")
    # ax.tick_params(axis="x", labelrotation=45)
    # ax.legend(prop=FontProperties(fname=str(args.font)))
    # fig.tight_layout()
    # fig.savefig(args.out / "keyword_trends.png", dpi=150)
    # plt.close(fig)


if __name__ == "__main__":
    main()
