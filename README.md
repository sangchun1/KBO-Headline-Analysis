# 2026 KBO 뉴스 제목 분석

네이버 스포츠의 KBO 뉴스 제목을 2026년 1~11월 동안 수집해 월별 워드클라우드와 키워드 추이를 만듭니다. 키워드 비율은 해당 단어가 나온 기사 수를 그달 전체 수집 기사 수로 나눈 값입니다. 수집은 [기존 네이버 뉴스 크롤러](https://github.com/sangchun1/News_Bias_Analysis/tree/main/crawling)의 Selenium 방식을 참고했습니다.

## 실행

Python 3.10 이상, Chrome, 한글 폰트 파일이 필요합니다.

```bash
python -m pip install -r requirements.txt
python collect.py
python analyze.py --font "/path/to/NanumGothic.ttf"
```

하루만 시험하려면 `python collect.py --start 2026-11-30 --end 2026-11-30`을 실행하세요. 완료한 날짜의 CSV는 `data/daily/`에 저장되며, 다시 실행하면 이어서 수집합니다. 그래프와 표는 `outputs/`에 저장됩니다.
