# 2026 KBO News Headline Analysis

This project collects KBO news headlines from Naver Sports for January through November 2026 and produces monthly word clouds, article counts, and optional keyword trends. A keyword's monthly share is the number of collected articles whose headlines contain it divided by the total number of articles collected that month. The collection script adapts the Selenium approach used in an [earlier Naver News crawler](https://github.com/sangchun1/News_Bias_Analysis/tree/main/crawling).

## Usage

Requires Python 3.10 or later, Chrome, and a font file that supports Korean.

```bash
python -m pip install -r requirements.txt
python collect.py
python analyze.py
```

On Windows, analysis uses Malgun Gothic Bold by default. To use another font or run on a system without Malgun Gothic Bold, pass `--font "/path/to/NanumGothic.ttf"`.

To test collection for a single day, run `python collect.py --start 2026-11-30 --end 2026-11-30`. Daily CSV files are saved in `data/daily/`. Charts and tables are saved in `outputs/`.

`monthly_article_counts.png` shows the number of collected articles per month after deduplication by URL. To generate `keyword_trends.png`, pass terms such as `--keywords FA 부상` to `analyze.py`.

If `monthly_keywords.csv` already exists in the output directory, the analysis reuses it to generate the charts. Use a different `--out` directory to recalculate from daily CSVs with new data or filtering options.

Edit `data/wordcloud_colormaps.json` to set the Matplotlib colormap for each calendar month (`01` through `12`).

The analysis removes recognized trailing media labels, standalone numbers, and numeric expressions such as `4위`, `5회`, and `30G`. It keeps team-level terms such as `1군` and `2군`. Korean verbs and adjectives are counted in dictionary form, and attached derivational affixes are combined with their stems. Pronouns are skipped by default. Pass `--keep-pronouns` to include them or `--no-use-stopwords` to analyze without `data/stopwords.txt`.
