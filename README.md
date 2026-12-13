# 2026 KBO News Headline Analysis

A Python project that traces how the main themes in KBO news headlines changed before, during, and after the regular season. It analyzes 124,631 unique Naver Sports articles from January 1 to December 12, 2026, using monthly keyword frequencies, baseball-shaped word clouds, and article counts.

## Run locally

Use Python 3.10 or later and Chrome. On Windows, the visualizations use Malgun Gothic Bold by default. Use `--font` to specify a Korean font on other systems.

Word clouds use the baseball mask by default. Use `--no-mask` for a rectangular layout.

```bash
python -m pip install -r requirements.txt
python collect.py --start 2026-01-01 --end 2026-12-12
python analyze.py --keywords FA 홈런 우승
```

The collector saves daily CSVs in `data/daily/`. The analysis saves `monthly_keywords.csv` and the figures in `outputs/`. If the monthly CSV already exists, it is reused. To recompute the analysis from daily files, select a new output directory with `--out`.

## Results

- [Monthly article counts](outputs/monthly_article_counts.png)
- [Baseball-shaped word cloud example](outputs/wordclouds/wordcloud_2026-10_baseball_mask.png)
- [Monthly keyword trends](outputs/keyword%20trends/keyword_trends_FA_홈런_우승.png)

Each keyword counts once per headline. Its monthly mention rate is the share of unique articles whose headlines contain that keyword. A headline can mention multiple teams.

The December results cover December 1–12 only.

Data comes from [Naver Sports KBO News](https://m.sports.naver.com/kbaseball/news). The collector adapts the Selenium approach from an [earlier Naver News crawler](https://github.com/sangchun1/News_Bias_Analysis/tree/main/crawling).
