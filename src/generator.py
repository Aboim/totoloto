import random
import math
import logging
from config import NUM_MAX, NUM_COUNT, BONUS_MAX

logger = logging.getLogger(__name__)


class Generator:
    def __init__(self, stats):
        self.stats = stats

    def score_key_patterns(self, nums):
        if not nums:
            return 0.0
        n_par = sum(1 for n in nums if n % 2 == 0)
        par_ratio = min(n_par, 5 - n_par) / 5

        n_alto = sum(1 for n in nums if n > NUM_MAX // 2)
        alto_ratio = min(n_alto, 5 - n_alto) / 5

        gaps = [nums[i + 1] - nums[i] for i in range(len(nums) - 1)]
        avg_gap = sum(gaps) / len(gaps) if gaps else 0
        gap_score = min(avg_gap / 15, 1.0)

        return round((par_ratio + alto_ratio + gap_score) / 3, 4)

    def generate_most_probable_keys(self, n_bets=1, multiple=False, n_nums=5, n_stars=2):
        scores = self.stats.get_probability_scores()
        if not scores:
            return self._fallback_keys(n_bets, n_nums, n_stars)

        num_scores = scores.get("nums", {})
        bonus_scores = scores.get("bonus", {})

        nums_sorted = sorted(num_scores.items(), key=lambda x: x[1], reverse=True)
        bonus_sorted = sorted(bonus_scores.items(), key=lambda x: x[1], reverse=True)

        bets = []
        for _ in range(n_bets):
            if multiple:
                count = n_nums
                candidates = nums_sorted[:count * 3]
            else:
                count = NUM_COUNT
                candidates = nums_sorted[:20]

            items = [c[0] for c in candidates]
            weights = [max(0.01, c[1]) for c in candidates]

            selected = self._weighted_sample_no_replace(items, weights, count)
            selected = sorted(selected)

            if multiple:
                bonus_candidates = bonus_sorted[:n_stars * 2]
                bonus_items = [c[0] for c in bonus_candidates]
                bonus_weights = [max(0.01, c[1]) for c in bonus_candidates]
                selected_bonus = self._weighted_sample_no_replace(
                    bonus_items, bonus_weights, n_stars
                )
            else:
                selected_bonus = self._weighted_sample_no_replace(
                    [c[0] for c in bonus_sorted[:BONUS_MAX]],
                    [max(0.01, c[1]) for c in bonus_sorted[:BONUS_MAX]],
                    1,
                )

            bets.append((selected, selected_bonus))
        return bets

    def _weighted_sample_no_replace(self, items, weights, count):
        if len(items) <= count:
            return sorted(items)
        items = list(items)
        weights = list(weights)
        result = []
        remaining = list(zip(items, weights))
        for _ in range(count):
            if not remaining:
                break
            total_w = sum(w for _, w in remaining)
            if total_w <= 0:
                idx = random.randrange(len(remaining))
            else:
                r = random.uniform(0, total_w)
                cumulative = 0
                idx = 0
                for i, (_, w) in enumerate(remaining):
                    cumulative += w
                    if cumulative >= r:
                        idx = i
                        break
            result.append(remaining.pop(idx)[0])
        return sorted(result)

    def _fallback_keys(self, n_bets, n_nums, n_stars):
        bets = []
        for _ in range(n_bets):
            nums = sorted(random.sample(range(1, NUM_MAX + 1), n_nums))
            bonus = sorted(random.sample(range(1, BONUS_MAX + 1), n_stars))
            bets.append((nums, bonus))
        return bets

    def generate_smart_bet(self, strategy="balanced", n_nums=5, n_stars=1):
        scores = self.stats.get_probability_scores()
        if not scores:
            return self._fallback_keys(1, n_nums, n_stars)[0]

        num_scores = scores.get("nums", {})
        bonus_scores = scores.get("bonus", {})
        nums_sorted = sorted(num_scores.items(), key=lambda x: x[1], reverse=True)
        bonus_sorted = sorted(bonus_scores.items(), key=lambda x: x[1], reverse=True)

        if strategy == "hot":
            pool = nums_sorted[:n_nums + 10]
            bonus_pool = bonus_sorted[:n_stars + 5]
        elif strategy == "cold":
            pool = nums_sorted[-n_nums - 10:]
            bonus_pool = bonus_sorted[-n_stars - 5:]
        elif strategy == "overdue":
            details = self.stats.get_detailed_stats()
            overdue = details.get("overdue", {}).get("nums", [])
            pool = [(n, 1.0) for n, _ in overdue[:n_nums + 10]]
            if not pool:
                pool = nums_sorted[:n_nums + 10]
            bonus_overdue = details.get("overdue", {}).get("bonus", [])
            bonus_pool = [(b, 1.0) for b, _ in bonus_overdue[:n_stars + 5]]
            if not bonus_pool:
                bonus_pool = bonus_sorted[:n_stars + 5]
        else:
            mid = len(nums_sorted) // 3
            pool = nums_sorted[mid:mid + n_nums + 15]
            mid_b = len(bonus_sorted) // 3
            bonus_pool = bonus_sorted[mid_b:mid_b + n_stars + 5]

        items = [c[0] for c in pool]
        weights = [max(0.01, c[1]) for c in pool]
        nums = sorted(self._weighted_sample_no_replace(items, weights, n_nums))

        bonus_items = [c[0] for c in bonus_pool]
        bonus_weights = [max(0.01, c[1]) for c in bonus_pool]
        bonus = self._weighted_sample_no_replace(bonus_items, bonus_weights, n_stars)

        return (nums, bonus)
