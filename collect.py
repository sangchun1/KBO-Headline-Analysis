import argparse
import time
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from selenium import webdriver
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from tqdm import tqdm

NEWS = "https://m.sports.naver.com/kbaseball/news"
CARD = 'a[class*="NewsItem_link_news__"][href*="/article/"]'
MORE = 'button[class*="NewsList_button_more__"]'
FIELDS = ("date", "title", "press", "url")


def collect_day(driver, day):
    driver.get(f"{NEWS}?sectionId=kbo&sort=latest&date={day:%Y%m%d}&isPhoto=N")
    wait = WebDriverWait(driver, 20, ignored_exceptions=(StaleElementReferenceException,))
    more = (By.CSS_SELECTOR, MORE)

    def loaded_cards(previous_count):
        def find_cards(browser):
            cards = browser.find_elements(By.CSS_SELECTOR, CARD)
            return cards if len(cards) > previous_count else False

        return wait.until(find_cards, message=f"기사 카드가 {previous_count}개에서 늘지 않았습니다.")

    def click_more(browser):
        button = EC.element_to_be_clickable(more)(browser)
        if not button:
            return False
        browser.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
        button.click()
        return True

    cards = loaded_cards(0)
    while True:
        try:
            WebDriverWait(driver, 5, ignored_exceptions=(StaleElementReferenceException,)).until(
                EC.visibility_of_element_located(more)
            )
        except TimeoutException:
            break
        WebDriverWait(
            driver, 20,
            ignored_exceptions=(StaleElementReferenceException, ElementClickInterceptedException),
        ).until(click_more, message="더 보기 버튼을 클릭하지 못했습니다.")
        cards = loaded_cards(len(cards))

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
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_experimental_option("mobileEmulation", {"deviceName": "iPhone 12 Pro"})
    day_count = (args.end - args.start).days + 1
    total_rows = 0
    with webdriver.Chrome(options=options) as driver:
        driver.set_page_load_timeout(45)
        for offset in tqdm(range(day_count), desc="Collecting", unit="day", file=sys.stdout):
            day = args.start + timedelta(days=offset)
            path = args.out / f"{day}.csv"
            progress = f"[{offset + 1}/{day_count}] {day}"
            tqdm.write(f"{progress} 수집 시작")
            try:
                rows = list(collect_day(driver, day))
            except Exception as error:
                raise RuntimeError(f"{day} 목록을 확인할 수 없어 중단했습니다.") from error
            temporary = path.with_suffix(".tmp")
            pd.DataFrame(rows, columns=FIELDS).to_csv(
                temporary, index=False, encoding="utf-8-sig", lineterminator="\r\n"
            )
            temporary.replace(path)
            total_rows += len(rows)
            tqdm.write(f"{progress} 수집 종료 ({len(rows):,}건, 누적 {total_rows:,}건)")
            time.sleep(1)
    print(f"전체 수집 완료 ({day_count:,}일, 총 {total_rows:,}건)", flush=True)


if __name__ == "__main__":
    main()
