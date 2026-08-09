import os
import logging
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

from config import START_YEAR, DB_PATH
from src.database import init_db, insert_results, get_connection
from src.scraper import Scraper
from src.statistics import Statistics
from src.generator import Generator

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")


class TotolotoEngine:
    def __init__(self, start_year=START_YEAR):
        self.start_year = start_year
        self.current_year = datetime.now().year
        self.DB_PATH = DB_PATH

        self.scraper = Scraper(start_year)
        self.stats = Statistics()
        self.gen = Generator(self.stats)

        init_db()

    @property
    def _cache_advanced(self):
        return self.stats._cache_advanced

    @_cache_advanced.setter
    def _cache_advanced(self, value):
        self.stats._cache_advanced = value

    @property
    def _cache_scores(self):
        return self.stats._cache_scores

    @_cache_scores.setter
    def _cache_scores(self, value):
        self.stats._cache_scores = value

    @property
    def _cache_detailed(self):
        return self.stats._cache_detailed

    @_cache_detailed.setter
    def _cache_detailed(self, value):
        self.stats._cache_detailed = value

    def get_latest_result(self):
        return self.scraper.get_latest_result()

    def update_database(self):
        logger.info("Starting data import...")
        all_results = []

        csv_files = ["totoloto.csv", "TOTOLOTO.csv", "data/totoloto.csv"]
        for f in csv_files:
            if os.path.exists(f):
                all_results = self.scraper.load_csv_data(f)
                if all_results:
                    logger.info("Loaded %d results from %s", len(all_results), f)
                    break

        if not all_results:
            logger.info("No CSV found. Trying web scraper...")
            try:
                all_results = self.scraper.fetch_homepage_latest()
            except Exception as e:
                logger.warning("Web scraper failed: %s", e)

            if not all_results:
                for year in range(self.start_year, self.current_year + 1):
                    try:
                        data = self.scraper.fetch_year_data(year)
                        if data:
                            all_results.extend(data)
                            logger.info("Year %d: %d results", year, len(data))
                    except Exception as exc:
                        logger.error("Year %d: %s", year, exc)

        new_count = insert_results(all_results) if all_results else 0
        self.stats.invalidate_caches()
        logger.info("Import complete. %d new results.", new_count)
        return new_count

    def get_history(self, limit=100):
        import pandas as pd
        with get_connection() as conn:
            query = "SELECT date_text, n1, n2, n3, n4, n5, bonus FROM results ORDER BY draw_date DESC, id DESC LIMIT ?"
            df = pd.read_sql_query(query, conn, params=(limit,))
            return df

    def get_statistics(self, top_n=5):
        return self.stats.get_statistics(top_n)

    def get_detailed_stats(self, force_refresh=False):
        return self.stats.get_detailed_stats(force_refresh)

    def get_probability_scores(self, force_refresh=False):
        return self.stats.get_probability_scores(force_refresh)

    def get_advanced_stats(self, force_refresh=False):
        return self.stats.get_advanced_stats(force_refresh)

    def _score_key_patterns(self, nums):
        return self.gen.score_key_patterns(nums)

    def generate_most_probable_keys(self, n_bets=1, multiple=False, n_nums=5, n_stars=1):
        return self.gen.generate_most_probable_keys(n_bets, multiple, n_nums, n_stars)

    def generate_smart_bet(self, strategy="balanced", n_nums=5, n_stars=1):
        return self.gen.generate_smart_bet(strategy, n_nums, n_stars)

    def _fallback_keys(self, n_bets, n_nums, n_stars):
        return self.gen._fallback_keys(n_bets, n_nums, n_stars)

    def _weighted_sample_no_replace(self, items, weights, count):
        return self.gen._weighted_sample_no_replace(items, weights, count)
