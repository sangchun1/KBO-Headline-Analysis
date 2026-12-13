import argparse
import csv
import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import NamedTemporaryFile


PREDICATES = {"VV", "VA", "VX", "VCP", "VCN", "XSV", "XSA"}
SUFFIXES = {"XSN", "XSV", "XSA", "XSM"}
WORDCLOUD_SEED = 42
CLUB_NAMES = {
    "KT", "삼성", "KIA", "LG", "두산", "SSG", "NC", "롯데", "한화", "키움",
    "기아", "케이티", "엘지", "엔씨", "에스에스지", "라이온즈", "타이거즈",
    "트윈스", "베어스", "랜더스", "다이노스", "자이언츠", "이글스", "히어로즈", "위즈",
}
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
    # Keep roster levels like 1군 together and mark counts like 30G for removal.
    spans = [(match.start(), match.end(), "NNG") for match in SQUAD.finditer(title)]
    spans.extend((match.start(), match.end(), "SN") for match in NUMBER_WITH_UNIT.finditer(title))
    spans.sort()
    parts = []
    previous_end = -1
    # Drop particles, endings, numbers, and tokens with no letters.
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
        # Join an affix to its stem only when the tokens touch in the title.
        if adjacent and parts and (tag in SUFFIXES or tag == "VCP" or parts[-1][1] == "XPN"):
            stem, _ = parts[-1]
            parts[-1] = (stem + token.form, tag)
        elif tag not in SUFFIXES:
            parts.append((token.form, tag))

    # Count each normalized term once per headline.
    terms = {
        stem.upper() + ("다" if tag in PREDICATES else "")
        for stem, tag in parts
        if tag != "XPN"
    }
    return terms - stopwords


def analyze_headlines(args, parser, config_dir):
    paths = sorted(args.data.glob("*.csv"))
    if not paths:
        parser.error("수집된 일별 CSV가 없습니다.")
    stopwords = set()
    if args.use_stopwords:
        # Match the uppercase form used for Latin letters in saved keywords.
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

    file_count = len(paths)
    stopword_status = f"{len(stopwords):,}개 적용" if args.use_stopwords else "미적용"
    print(f"분석 시작 (CSV {file_count:,}개, 불용어 {stopword_status})", flush=True)
    kiwi = Kiwi()
    # Deduplicate URLs across all daily files before counting by month.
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

    return totals, counts


def read_monthly_keywords(path):
    # The CSV repeats the monthly article total on each keyword row.
    totals = Counter()
    counts = defaultdict(Counter)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"month", "keyword", "article_count", "total_articles"} <= set(reader.fieldnames or []):
            raise ValueError("Missing monthly keyword CSV columns.")
        for row in reader:
            month = row["month"]
            total = int(row["total_articles"])
            count = int(row["article_count"])
            if total <= 0 or not 0 <= count <= total or totals.get(month, total) != total:
                raise ValueError(f"Invalid article counts for {month}.")
            totals[month] = total
            if row["keyword"] and count:
                counts[month][row["keyword"]] = count
    if not totals:
        raise ValueError("No monthly article totals found.")
    return totals, counts


def write_monthly_keywords(path, totals, counts, keywords):
    # Write to a temporary file so an interrupted run leaves the old CSV intact.
    with NamedTemporaryFile(
        mode="w", encoding="utf-8-sig", newline="", dir=path.parent, delete=False
    ) as stream:
        temporary = Path(stream.name)
        try:
            writer = csv.writer(stream)
            writer.writerow(["month", "keyword", "article_count", "total_articles", "share"])
            for month in sorted(totals):
                frequencies = counts[month]
                terms = frequencies.keys() | set(keywords)
                for word in sorted(terms, key=lambda word: (-frequencies[word], word)) or [""]:
                    count = frequencies[word]
                    writer.writerow([month, word, count, totals[month], count / totals[month]])
            stream.close()
            temporary.replace(path)
        finally:
            stream.close()
            temporary.unlink(missing_ok=True)


def main():
    config_dir = Path(__file__).resolve().parent / "assets"
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("data/daily"))
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    windows_dir = os.environ.get("WINDIR")
    default_font = Path(windows_dir) / "Fonts" / "malgunbd.ttf" if windows_dir else None
    parser.add_argument("--font", type=Path, default=default_font,
                        help="Path to a Korean font file (defaults to Malgun Gothic Bold on Windows).")
    parser.add_argument(
        "--use-stopwords", action=argparse.BooleanOptionalAction, default=True,
        help="Exclude terms in assets/stopwords.txt (enabled by default).",
    )
    parser.add_argument("--keywords", nargs="+", default=[], help="Keywords to plot in the trend chart.")
    parser.add_argument(
        "--exclude-club-names", action="store_true",
        help="Exclude KBO club names and aliases from word clouds only.",
    )
    parser.add_argument("--keep-pronouns", action="store_true", help="Include pronouns in the analysis.")
    mask_options = parser.add_mutually_exclusive_group()
    mask_options.add_argument(
        "--mask", type=Path, default=config_dir / "baseball_mask.png",
        help="Word cloud mask image (defaults to the baseball mask). White pixels are left empty.",
    )
    mask_options.add_argument("--no-mask", dest="mask", action="store_const", const=None,
                              help="Generate rectangular word clouds without a mask.")
    args = parser.parse_args()
    if args.font is None or not args.font.is_file():
        parser.error("--font에 실제 한글 폰트 경로를 지정하세요.")
    from matplotlib import colormaps, pyplot as plt
    from matplotlib.colors import ListedColormap
    from matplotlib.font_manager import FontProperties
    from wordcloud import WordCloud

    mask = None
    mask_suffix = ""
    if args.mask is not None:
        from numpy import asarray
        from PIL import Image

        try:
            with Image.open(args.mask) as image:
                # WordCloud leaves white pixels empty.
                mask = asarray(image.convert("L"))
        except OSError as error:
            parser.error(f"Unable to read mask from {args.mask} ({error})")
        if (mask == 255).all():
            parser.error(f"Mask {args.mask} has no area available for words.")
        mask_suffix = f"_{args.mask.stem}"

    # The palette file assigns a color scheme to each calendar month.
    colormaps_path = config_dir / "wordcloud_colormaps.json"
    try:
        month_colormaps = json.loads(colormaps_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        parser.error(f"Unable to read colormaps from {colormaps_path} ({error})")
    if not isinstance(month_colormaps, dict):
        parser.error(f"{colormaps_path} must map month numbers to colormap names.")
    for month_number in range(1, 13):
        key = f"{month_number:02d}"
        name = month_colormaps.get(key)
        if not isinstance(name, str) or name not in colormaps:
            parser.error(f"Invalid or missing colormap for month {key} in {colormaps_path}.")

    output_path = args.out / "monthly_keywords.csv"
    keywords = list(dict.fromkeys(word.upper() for word in args.keywords))
    # Reuse the counts when regenerating figures.
    if output_path.exists():
        print(f"기존 CSV 사용, 기사 재분석 건너뜀 → {output_path}", flush=True)
        try:
            totals, counts = read_monthly_keywords(output_path)
        except (OSError, UnicodeError, ValueError, TypeError, csv.Error) as error:
            parser.error(f"Unable to read {output_path} ({error})")
    else:
        totals, counts = analyze_headlines(args, parser, config_dir)
        args.out.mkdir(parents=True, exist_ok=True)
        print(f"CSV 저장 중 ({len(totals):,}개월)", flush=True)
        write_monthly_keywords(output_path, totals, counts, keywords)
        print(f"분석 CSV 저장 완료 (기사 {sum(totals.values()):,}건) → {output_path}", flush=True)

    months = sorted(totals)
    cloud_dir = args.out / "wordclouds"
    if mask is None:
        cloud_dir /= "no mask"
    cloud_dir.mkdir(parents=True, exist_ok=True)
    club_suffix = "_no_clubs" if args.exclude_club_names else ""
    for month in months:
        frequencies = counts[month]
        if args.exclude_club_names:
            # Keep club counts available for trend plots.
            frequencies = {word: count for word, count in frequencies.items() if word not in CLUB_NAMES}
        if frequencies:
            print(f"{month} 워드클라우드 생성 시작 (키워드 {len(frequencies):,}개)", flush=True)
            palette = colormaps[month_colormaps[month[-2:]]]
            # Skip the palest shades to keep words readable on white.
            ink_colors = ListedColormap([palette(0.55 + 0.45 * step / 63) for step in range(64)])
            cloud = WordCloud(font_path=str(args.font), width=1000, height=600,
                              background_color="white", random_state=WORDCLOUD_SEED,
                              colormap=ink_colors, mask=mask)
            cloud.generate_from_frequencies(dict(sorted(frequencies.items())))
            cloud_path = cloud_dir / f"wordcloud_{month}{mask_suffix}{club_suffix}.png"
            cloud.to_file(str(cloud_path))
            print(f"{month} 워드클라우드 저장 완료 → {cloud_path}", flush=True)

    print(f"월별 기사 수 그래프 생성 시작 ({len(months):,}개월)", flush=True)
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.bar(months, [totals[month] for month in months])
    ax.set_ylabel("Collected articles")
    ax.tick_params(axis="x", labelrotation=45)
    fig.tight_layout()
    counts_path = args.out / "monthly_article_counts.png"
    fig.savefig(counts_path, dpi=150)
    plt.close(fig)
    print(f"월별 기사 수 그래프 저장 완료 → {counts_path}", flush=True)

    # The trend chart is generated only when keywords are requested.
    if not keywords:
        return

    print(f"키워드 추이 그래프 생성 시작 (키워드 {len(keywords):,}개)", flush=True)
    fig, ax = plt.subplots(figsize=(10, 4))
    # Divide by each month's article count to compare months of different sizes.
    for word in keywords:
        shares = [100 * counts[month][word] / totals[month] for month in months]
        ax.plot(months, shares, marker="o", label=word)
    ax.set_ylabel("Share of articles (%)")
    ax.tick_params(axis="x", labelrotation=45)
    ax.legend(prop=FontProperties(fname=str(args.font)))
    fig.tight_layout()
    filename_keywords = "_".join(re.sub(r"[^\w-]+", "_", word) for word in keywords)
    trends_dir = args.out / "keyword trends"
    trends_dir.mkdir(exist_ok=True)
    trends_path = trends_dir / f"keyword_trends_{filename_keywords}.png"
    fig.savefig(trends_path, dpi=150)
    plt.close(fig)
    print(f"키워드 추이 그래프 저장 완료 → {trends_path}", flush=True)


if __name__ == "__main__":
    main()
