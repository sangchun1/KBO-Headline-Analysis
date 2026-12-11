# 2026 KBO News Headline Analysis

A Python project that examines how Naver Sports headline coverage shifted across the 10 KBO teams from January through November 2026. It analyzes 120,665 unique articles using monthly article counts, baseball-shaped word clouds, and team mention rates.

## Run locally

Use Python 3.10 or later and Chrome. On Windows, the visualizations use Malgun Gothic Bold by default. Use `--font` to specify a Korean font on other systems.

```bash
python -m pip install -r requirements.txt
python collect.py
python analyze.py --mask assets/baseball_mask.png --keywords KT 삼성 KIA LG 두산 SSG NC 롯데 한화 키움
```

The collector saves daily CSVs in `data/daily/`. The analysis saves `monthly_keywords.csv` and the figures in `outputs/`. If the monthly CSV already exists, it is reused. To recompute the analysis from daily files, select a new output directory with `--out`.

## Results

- [Monthly article counts](outputs/monthly_article_counts.png)
- [Baseball-shaped word cloud example](outputs/wordcloud_2026-10_baseball_mask.png)
- [Monthly headline mentions by team](outputs/keyword_trends_KT_삼성_KIA_LG_두산_SSG_NC_롯데_한화_키움.png)

Each keyword counts once per headline. Its monthly mention rate is the share of unique articles whose headlines contain that keyword. A headline can mention multiple teams.

Data comes from [Naver Sports KBO News](https://m.sports.naver.com/kbaseball/news). The collector adapts the Selenium approach from an [earlier Naver News crawler](https://github.com/sangchun1/News_Bias_Analysis/tree/main/crawling).
