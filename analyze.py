import argparse
import csv
# import json
import re
from collections import Counter, defaultdict
from pathlib import Path


PREDICATES = {"VV", "VA", "VX", "VCP", "VCN", "XSV", "XSA"}
SUFFIXES = {"XSN", "XSV", "XSA", "XSM"}
MEDIA_SUFFIX = re.compile(
    r"(?:\s*\[(?:오!\s*쎈[^\[\]]*|(?:MD|SS|MK|SC)(?:\s*[가-힣][^\[\]]*)?|"
    r"스경\s*[xX]\s*현장|(?:잠실|대전|인천|광주|부산|대구|고척|수원|창원|울산|사직|문학)\s+현장)\])+\s*$"
)
NUMBER_WITH_UNIT = re.compile(r"(?<![a-z0-9.,])\d+(?:[.,]\d+)*\s*(?:위|회|G)(?![a-z])", re.IGNORECASE)
SQUAD = re.compile(r"(?<![\d.,])([12])\s*군(?!단|데)")


def get_terms(title, kiwi, stopwords, *, keep_pronouns=False):
    # Remove leading bracketed datelines such as [잠실=...].
    title = re.sub(r"^\s*(\[[^\]]+\]\s*)+", "", title)
    title = MEDIA_SUFFIX.sub("", title)
    title = SQUAD.sub(r"\1군", title)
    spans = [(match.start(), match.end(), "NNG") for match in SQUAD.finditer(title)]
    spans.extend((match.start(), match.end(), "SN") for match in NUMBER_WITH_UNIT.finditer(title))
    spans.sort()
    parts = []
    previous_end = -1
    for token in kiwi.tokenize(title, pretokenized=spans):
        tag = token.tag.split("-", 1)[0]
        adjacent = token.start == previous_end
        previous_end = token.end
        if tag.startswith(("J", "E")) or tag in {"SN", "NR"} or not any(
            character.isalpha() for character in token.form
        ):
            previous_end = -1
            continue
        if tag == "NP" and not keep_pronouns:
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
    parser.add_argument("--keep-pronouns", action="store_true", help="Include pronouns in the analysis.")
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

    file_count = len(paths)
    stopword_status = f"{len(stopwords):,}개 적용" if args.use_stopwords else "미적용"
    print(f"분석 시작 (CSV {file_count:,}개, 불용어 {stopword_status})", flush=True)
    kiwi = Kiwi()
    seen = set()
    totals = Counter()
    counts = defaultdict(Counter)
    for index, path in enumerate(paths, start=1):
        with path.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["url"] in seen:
                    continue
                seen.add(row["url"])
                month = row["date"][:7]
                totals[month] += 1
                counts[month].update(get_terms(row["title"], kiwi, stopwords, keep_pronouns=args.keep_pronouns))
        if index == 1 or index % 25 == 0 or index == file_count:
            print(f"[{index:,}/{file_count:,}] {path.name} 처리 완료 (누적 기사 {len(seen):,}건)", flush=True)
    if not totals:
        parser.error("분석할 기사가 없습니다.")

    args.out.mkdir(parents=True, exist_ok=True)
    months = sorted(totals)
    keywords = list(dict.fromkeys(word.upper() for word in args.keywords))
    output_path = args.out / "monthly_keywords.csv"
    print(f"CSV 저장 중 ({len(months):,}개월)", flush=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["month", "keyword", "article_count", "total_articles", "share"])
        for month in months:
            frequencies = counts[month]
            terms = frequencies.keys() | set(keywords)
            for word in sorted(terms, key=lambda word: (-frequencies[word], word)):
                writer.writerow([month, word, frequencies[word], totals[month],
                                 frequencies[word] / totals[month]])
            # if frequencies:
                # print(f"{month} 워드클라우드 생성 시작 (키워드 {len(frequencies):,}개)", flush=True)
                # palette = colormaps[month_colormaps[month[-2:]]]
                # # Skip the palest shades to keep words readable on white.
                # ink_colors = ListedColormap([palette(0.45 + 0.55 * step / 63) for step in range(64)])
                # cloud = WordCloud(font_path=str(args.font), width=1000, height=600,
                                  # background_color="white", random_state=42, colormap=ink_colors)
                # cloud.generate_from_frequencies(dict(sorted(frequencies.items())))
                # cloud_path = args.out / f"wordcloud_{month}.png"
                # cloud.to_file(str(cloud_path))
                # print(f"{month} 워드클라우드 저장 완료 → {cloud_path}", flush=True)

    print(f"분석 CSV 저장 완료 (기사 {len(seen):,}건) → {output_path}", flush=True)

    # print(f"월별 기사 수 그래프 생성 시작 ({len(months):,}개월)", flush=True)
    # fig, ax = plt.subplots(figsize=(10, 4))
    # ax.bar(months, [totals[month] for month in months])
    # ax.set_ylabel("Collected articles")
    # ax.tick_params(axis="x", labelrotation=45)
    # fig.tight_layout()
    # counts_path = args.out / "monthly_article_counts.png"
    # fig.savefig(counts_path, dpi=150)
    # plt.close(fig)
    # print(f"월별 기사 수 그래프 저장 완료 → {counts_path}", flush=True)

    # if not keywords:
        # return

    # print(f"키워드 추이 그래프 생성 시작 (키워드 {len(keywords):,}개)", flush=True)
    # fig, ax = plt.subplots(figsize=(10, 4))
    # for word in keywords:
        # shares = [100 * counts[month][word] / totals[month] for month in months]
        # ax.plot(months, shares, marker="o", label=word)
    # ax.set_ylabel("Share of articles (%)")
    # ax.tick_params(axis="x", labelrotation=45)
    # ax.legend(prop=FontProperties(fname=str(args.font)))
    # fig.tight_layout()
    # trends_path = args.out / "keyword_trends.png"
    # fig.savefig(trends_path, dpi=150)
    # plt.close(fig)
    # print(f"키워드 추이 그래프 저장 완료 → {trends_path}", flush=True)


if __name__ == "__main__":
    main()
