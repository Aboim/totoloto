import requests
from bs4 import BeautifulSoup
import re
import csv
import os
import logging
from config import HOME_URL

logger = logging.getLogger(__name__)

BASE_URL = "https://loteriaguru.com/portugal-resultados-loteria/pt-totoloto/pt-totoloto-historico-de-resultados"

MONTHS_PT = {
    "jan": "01", "fev": "02", "mar": "03", "abr": "04",
    "mai": "05", "jun": "06", "jul": "07", "ago": "08",
    "set": "09", "out": "10", "nov": "11", "dez": "12",
}


class Scraper:
    def __init__(self, start_year=1985):
        self.start_year = start_year

    def _parse_date(self, day_text, date_text):
        """Parse '08 ago.' + '2026' into YYYY-MM-DD"""
        clean = date_text.strip().lower().replace("\n", " ").strip()
        parts = clean.split()
        if len(parts) >= 2:
            day = parts[0].replace(".", "").zfill(2)
            month_abbr = parts[1].replace(".", "")
            month = MONTHS_PT.get(month_abbr, "01")
            year = parts[-1]
            if not year.isdigit():
                year = "2026"
            return f"{year}-{month}-{day}"

        nums = re.findall(r"\d+", clean)
        if len(nums) >= 3:
            return f"{nums[2]}-{nums[1].zfill(2)}-{nums[0].zfill(2)}"
        return None

    def _fetch_url(self, url, timeout=15):
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "pt-PT,pt;q=0.9,en;q=0.8",
        }
        resp = requests.get(url, timeout=timeout, headers=headers)
        resp.raise_for_status()
        return resp

    def _get_total_pages(self, soup):
        page_info = soup.find("div", id="pageInfo")
        if page_info:
            total_pages = page_info.get("lastpage")
            if total_pages:
                return int(total_pages)
        return 1

    def _parse_page(self, html):
        soup = BeautifulSoup(html, "lxml")
        results = []

        for block in soup.find_all("div", class_="lg-line"):
            try:
                date_divs = block.find_all("div", class_="lg-date")
                if not date_divs:
                    continue

                year_text = date_divs[-1].get_text(strip=True)
                day_text = date_divs[0].get_text(strip=True)

                draw_date = self._parse_date(day_text, year_text)

                numbers = []
                bonus = 0
                for li in block.select("ul.lg-numbers-small li"):
                    num_text = li.get_text().strip()
                    if num_text.isdigit():
                        num = int(num_text)
                        classes = li.get("class", [])
                        if "lg-reversed" in classes:
                            bonus = num
                        else:
                            numbers.append(num)

                if len(numbers) >= 5:
                    results.append({
                        "date_text": year_text,
                        "draw_date": draw_date,
                        "n1": numbers[0], "n2": numbers[1],
                        "n3": numbers[2], "n4": numbers[3],
                        "n5": numbers[4],
                        "bonus": bonus,
                    })
            except Exception as e:
                logger.debug(f"Skip result: {e}")
                continue

        return results

    def fetch_year_data(self, year=None):
        """Scrape all pages of historical results."""
        all_results = []
        page = 1
        max_pages = None

        while True:
            url = f"{BASE_URL}?page={page}"
            logger.info(f"Fetching {url}")
            try:
                resp = self._fetch_url(url)
            except Exception as e:
                logger.warning(f"Page {page} failed: {e}")
                break

            if max_pages is None:
                soup = BeautifulSoup(resp.text, "lxml")
                max_pages = self._get_total_pages(soup)
                logger.info(f"Total pages: {max_pages}")

            results = self._parse_page(resp.text)
            all_results.extend(results)
            logger.info(f"Page {page}: {len(results)} results")

            if not results or (max_pages and page >= max_pages):
                break

            page += 1

        return all_results

    def get_latest_result(self):
        try:
            import sqlite3
            from config import DB_PATH
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM results ORDER BY draw_date DESC, id DESC LIMIT 1"
            ).fetchone()
            conn.close()
            if row:
                return {
                    "date": row["date_text"],
                    "numbers": [row["n1"], row["n2"], row["n3"], row["n4"], row["n5"]],
                    "bonus": row["bonus"],
                }
        except Exception:
            pass

        try:
            resp = self._fetch_url(f"{BASE_URL}?page=1")
            results = self._parse_page(resp.text)
            if results:
                r = results[0]
                return {
                    "date": r.get("date_text", ""),
                    "numbers": [r["n1"], r["n2"], r["n3"], r["n4"], r["n5"]],
                    "bonus": r["bonus"],
                }
        except Exception:
            pass

        return None

    def load_csv_data(self, filepath):
        results = []
        encodings = ["utf-8", "utf-8-sig", "latin1", "cp1252"]
        for enc in encodings:
            try:
                with open(filepath, "r", encoding=enc) as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        try:
                            date_text = (
                                row.get("Data", "")
                                or row.get("data", "")
                                or row.get("date_text", "")
                                or row.get("date", "")
                            )
                            n1 = int(row.get("N1", row.get("n1", row.get("Num1", 0))))
                            n2 = int(row.get("N2", row.get("n2", row.get("Num2", 0))))
                            n3 = int(row.get("N3", row.get("n3", row.get("Num3", 0))))
                            n4 = int(row.get("N4", row.get("n4", row.get("Num4", 0))))
                            n5 = int(row.get("N5", row.get("n5", row.get("Num5", 0))))
                            bonus = int(row.get(
                                "Bonus", row.get("bonus", row.get(
                                    "NBonus", row.get("n_bonus", row.get(
                                        "Supl", row.get("supl", 0)
                                    ))
                                ))
                            ))

                            if n1 > 0:
                                results.append({
                                    "date_text": date_text,
                                    "draw_date": None,
                                    "n1": n1, "n2": n2, "n3": n3,
                                    "n4": n4, "n5": n5,
                                    "bonus": bonus,
                                })
                        except (ValueError, IndexError):
                            continue
                if results:
                    logger.info(f"Loaded {len(results)} rows from {filepath}")
                    return results
            except Exception as e:
                logger.debug(f"Encoding {enc} failed: {e}")
                continue

        logger.warning(f"Could not load {filepath}")
        return results
