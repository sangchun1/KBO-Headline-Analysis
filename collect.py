import argparse
import csv
import time
from datetime import date, timedelta
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

NEWS = "https://m.sports.naver.com/kbaseball/news"
CARD = 'a[class*="NewsItem_link_news__"][href*="/article/"]'
MORE = 'button[class*="NewsList_button_more__"]'
FIELDS = ("date", "title", "press", "url")


def collect_day(driver, day):
    driver.get(f"{NEWS}?sectionId=kbo&sort=latest&date={day:%Y%m%d}&isPhoto=N")
    wait = WebDriverWait(driver, 20, ignored_exceptions=(StaleElementReferenceException,))
    cards = wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, CARD))
    while True:
        button = next((item for item in driver.find_elements(By.CSS_SELECTOR, MORE)
                       if item.is_displayed()), None)
        if button is None:
            break
        wait.until(lambda _: button.is_enabled())
        time.sleep(1)
        button.click()
        previous_count = len(cards)
        wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR, CARD)) > previous_count)
        cards = driver.find_elements(By.CSS_SELECTOR, CARD)

    rows = {}
    for card in cards:
        url = card.get_attribute("href").split("?")[0]
        title = card.find_element(By.CSS_SELECTOR, '[class*="NewsItem_title__"]').text.strip()
        press = card.find_element(By.CSS_SELECTOR, '[class*="NewsItem_press__"]').text.strip()
        if not title or not press:
            raise ValueError(f"제목 또는 언론사가 비어 있습니다. {url}")
        rows[url] = dict(date=day.isoformat(), title=title, press=press, url=url)
    return rows.values()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=date.fromisoformat, default=date(2026, 1, 1))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2026, 11, 30))
    parser.add_argument("--out", type=Path, default=Path("data/daily"))
    args = parser.parse_args()
    if args.end < args.start:
        parser.error("--end는 --start와 같거나 이후여야 합니다.")
    args.out.mkdir(parents=True, exist_ok=True)
    with webdriver.Chrome() as driver:
        driver.set_page_load_timeout(45)
        day_count = (args.end - args.start).days + 1
        for offset in range(day_count):
            day = args.start + timedelta(days=offset)
            path = args.out / f"{day}.csv"
            if path.exists():
                continue
            try:
                rows = list(collect_day(driver, day))
            except Exception as error:
                raise RuntimeError(f"{day} 목록을 확인할 수 없어 중단했습니다.") from error
            temporary = path.with_suffix(".tmp")
            with temporary.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, FIELDS)
                writer.writeheader()
                writer.writerows(rows)
            temporary.replace(path)
            print(f"{day} {len(rows)}건", flush=True)
            time.sleep(1)


if __name__ == "__main__":
    main()
