# 2026 KBO News Headline Analysis

A Python project on how KBO headlines changed before, during, and after the 2026 regular season. The study covers 124,631 unique articles from [Naver Sports KBO News](https://m.sports.naver.com/kbaseball/news), from January 1 through December 12. Monthly keyword rankings show how coverage changed across the season. Free agency and the August heat wave serve as case studies, with club-name mentions as a supplementary comparison.

## Reproduce the analysis

Run these commands from the repository root with Python 3.10 or later and Chrome installed. On Windows, the analysis uses Malgun Gothic Bold by default. On other systems, pass `--font path/to/korean-font.ttf` to `analyze.py`.

```bash
python -m pip install -r requirements.txt
python collect.py --start 2026-01-01 --end 2026-12-12
python analyze.py --exclude-club-names --keywords FA 홈런 우승
python analyze.py --exclude-club-names --keywords KT 삼성 KIA LG 두산 SSG NC 롯데 한화 키움
```

- `collect.py` reads the date-filtered Naver Sports listing in headless Chrome and saves one CSV per date in `data/daily/`.
- `analyze.py` deduplicates articles by URL, tokenizes headlines with Kiwi, and counts each keyword at most once per headline. It saves monthly counts and mention shares to `outputs/monthly_keywords.csv`.
- Both analysis commands generate baseball-shaped word clouds and the monthly article-count chart. Each command also plots its selected terms. `--exclude-club-names` filters the word clouds, while the keyword CSV and trend charts retain club counts.

The second analysis command reuses `monthly_keywords.csv`. For a fresh analysis after changing the daily data or stopwords, pass a new directory with `--out` to both analysis commands.

To reproduce the report's seasonal rankings, use January–February, March, April–September, and October–December 12. For each period, sum the monthly counts for a keyword and divide by the sum of the monthly article totals. Exclude the club names and aliases listed in `analyze.py` for the main rankings. December counts cover December 1–12.

## Results

- [Monthly article counts](outputs/monthly_article_counts.png)
- [Monthly word clouds excluding club names](outputs/wordclouds/wordcloud_2026-10_baseball_mask_no_clubs.png)
- [Free agency, home run, and championship trends](outputs/keyword%20trends/keyword_trends_FA_홈런_우승.png)
- [Club-name mention trends](outputs/keyword%20trends/keyword_trends_KT_삼성_KIA_LG_두산_SSG_NC_롯데_한화_키움.png)

The collector adapts the Selenium approach from an [earlier Naver News crawler](https://github.com/sangchun1/News_Bias_Analysis/tree/main/crawling).
