# 2026 KBO News Headline Analysis

Collect KBO headlines from Naver Sports and explore how coverage changes month by month through word clouds, article counts, and keyword trends. The default collection period is January through November 2026.

## Quick start

Use Python 3.10 or later and Chrome. On Windows, the analysis uses Malgun Gothic Bold by default. Use `--font` to specify another Korean font or to run on a system without Malgun Gothic Bold.

```bash
python -m pip install -r requirements.txt
python collect.py
python analyze.py
```

`collect.py` saves one CSV per day in `data/daily/`. To try collection for one day, run `python collect.py --start 2026-11-30 --end 2026-11-30`.

## Results

Files are saved in `outputs/` by default.

| File | What it shows |
| --- | --- |
| `monthly_keywords.csv` | Monthly article counts and shares for each keyword |
| `monthly_article_counts.png` | Monthly article totals after deduplication by URL |
| `wordcloud_YYYY-MM.png` | Monthly keywords sized by the number of headlines containing them |
| `keyword_trends_FA_부상.png` | Example trend chart generated with `--keywords FA 부상` |

If `monthly_keywords.csv` already exists in the output directory, the script uses it to render the charts. To recalculate after collecting new articles or changing filters, use a fresh directory such as `--out outputs/fresh`.

## Customize the analysis

```bash
python analyze.py --keywords 캠프 WBC PO KS FA --mask assets/baseball_mask.png
```

- `--keywords` sets the terms for the optional trend chart. The selected terms appear in its filename.
- `--mask` shapes the word clouds. White pixels are left empty, and the mask name is added to each filename, as in `wordcloud_2026-01_baseball_mask.png`.
- Edit `assets/wordcloud_colormaps.json` to change the color for any month (`01` through `12`).
- Edit `assets/stopwords.txt` to change the stopword list. Use `--no-use-stopwords` to disable it or `--keep-pronouns` to include pronouns.

## How keywords are counted

Each keyword counts once per headline. Its monthly share is the number of headlines containing it divided by the total number of unique articles collected that month. The analysis removes recognized media tags and numeric expressions such as `4위` and `30G`, preserves terms such as `1군` and `2군`, and converts Korean verbs and adjectives to dictionary form.

The collection script adapts the Selenium approach from an earlier project. [Naver News crawler](https://github.com/sangchun1/News_Bias_Analysis/tree/main/crawling)
