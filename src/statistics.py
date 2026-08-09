import sqlite3
import logging
from collections import Counter, defaultdict
import math
from config import DB_PATH, NUM_MAX, BONUS_MAX

logger = logging.getLogger(__name__)


class Statistics:
    def __init__(self):
        self._cache_detailed = None
        self._cache_scores = None
        self._cache_advanced = None

    def invalidate_caches(self):
        self._cache_detailed = None
        self._cache_scores = None
        self._cache_advanced = None

    def _get_all_data(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT n1, n2, n3, n4, n5, bonus, draw_date FROM results ORDER BY draw_date DESC"
        ).fetchall()
        conn.close()
        return rows

    def get_statistics(self, top_n=5):
        rows = self._get_all_data()
        if not rows:
            return {}

        all_nums = []
        all_bonus = []
        for r in rows:
            all_nums.extend([r["n1"], r["n2"], r["n3"], r["n4"], r["n5"]])
            all_bonus.append(r["bonus"])

        num_counter = Counter(all_nums)
        bonus_counter = Counter(all_bonus)

        return {
            "total_draws": len(rows),
            "hot_nums": num_counter.most_common(top_n),
            "cold_nums": num_counter.most_common()[:-top_n - 1:-1],
            "hot_bonus": bonus_counter.most_common(top_n),
            "cold_bonus": bonus_counter.most_common()[:-top_n - 1:-1],
        }

    def get_detailed_stats(self, force_refresh=False):
        if self._cache_detailed is not None and not force_refresh:
            return self._cache_detailed

        rows = self._get_all_data()
        if not rows:
            return {}

        all_nums = []
        all_bonus = []
        last_seen_nums = {}
        last_seen_bonus = {}

        for idx, r in enumerate(rows):
            for n in [r["n1"], r["n2"], r["n3"], r["n4"], r["n5"]]:
                all_nums.append(n)
                if n not in last_seen_nums:
                    last_seen_nums[n] = idx
            b = r["bonus"]
            all_bonus.append(b)
            if b not in last_seen_bonus:
                last_seen_bonus[b] = idx

        num_counter = Counter(all_nums)
        bonus_counter = Counter(all_bonus)
        total = len(rows)

        overdue_nums = sorted(last_seen_nums.items(), key=lambda x: x[1], reverse=True)[:10]
        overdue_bonus = sorted(last_seen_bonus.items(), key=lambda x: x[1], reverse=True)[:10]

        num_probs = {}
        for i in range(1, NUM_MAX + 1):
            freq = num_counter.get(i, 0)
            expected = (total * 5) / NUM_MAX
            z = (freq - expected) / math.sqrt(expected) if expected > 0 else 0
            num_probs[i] = round(50 + z * 10, 1)

        bonus_probs = {}
        for i in range(1, BONUS_MAX + 1):
            freq = bonus_counter.get(i, 0)
            expected = total / BONUS_MAX
            z = (freq - expected) / math.sqrt(expected) if expected > 0 else 0
            bonus_probs[i] = round(50 + z * 10, 1)

        result = {
            "total": total,
            "hot": {"nums": num_counter.most_common(10), "bonus": bonus_counter.most_common(10)},
            "cold": {"nums": num_counter.most_common()[:-11:-1], "bonus": bonus_counter.most_common()[:-11:-1]},
            "overdue": {"nums": overdue_nums, "bonus": overdue_bonus},
            "probabilities": {"nums": num_probs, "bonus": bonus_probs},
        }
        self._cache_detailed = result
        return result

    def get_probability_scores(self, force_refresh=False):
        if self._cache_scores is not None and not force_refresh:
            return self._cache_scores

        rows = self._get_all_data()
        if not rows:
            return {}

        all_nums = []
        all_bonus = []
        for r in rows:
            all_nums.extend([r["n1"], r["n2"], r["n3"], r["n4"], r["n5"]])
            all_bonus.append(r["bonus"])

        num_counter = Counter(all_nums)
        bonus_counter = Counter(all_bonus)
        total = len(rows)
        total_nums = total * 5

        num_scores = {}
        for i in range(1, NUM_MAX + 1):
            freq = num_counter.get(i, 0)
            raw_score = freq / total_nums * NUM_MAX
            expected = total_nums / NUM_MAX
            z = (freq - expected) / (math.sqrt(expected) * 2 + 1)
            num_scores[i] = round(raw_score + z * 0.15, 4)

        bonus_scores = {}
        for i in range(1, BONUS_MAX + 1):
            freq = bonus_counter.get(i, 0)
            raw_score = freq / total * BONUS_MAX
            bonus_scores[i] = round(raw_score, 4)

        result = {"nums": num_scores, "bonus": bonus_scores}
        self._cache_scores = result
        return result

    def get_advanced_stats(self, force_refresh=False):
        if self._cache_advanced is not None and not force_refresh:
            return self._cache_advanced

        rows = self._get_all_data()
        if not rows:
            return {}

        par_impar = Counter()
        alto_baixo = Counter()
        somas = []
        dezenas_counter = defaultdict(int)
        total_reps = []
        deltas = []

        all_numbers = []
        for r in rows:
            nums = sorted([r["n1"], r["n2"], r["n3"], r["n4"], r["n5"]])

            n_par = sum(1 for n in nums if n % 2 == 0)
            par_impar[f"{n_par}P/{5 - n_par}I"] += 1

            n_alto = sum(1 for n in nums if n > NUM_MAX // 2)
            alto_baixo[f"{n_alto}A/{5 - n_alto}B"] += 1

            somas.append(sum(nums))

            for n in nums:
                dez = (n - 1) // 10 + 1
                dezenas_counter[dez] += 1

            deltas.append([nums[i + 1] - nums[i] for i in range(4)])

            for n in nums:
                all_numbers.append(n)

        rep_counter = Counter(all_numbers)
        for _ in range(50):
            prev_set = None
            for r in rows:
                curr = set([r["n1"], r["n2"], r["n3"], r["n4"], r["n5"]])
                if prev_set is not None:
                    common = prev_set & curr
                    total_reps.append(len(common))
                prev_set = curr

        total = len(rows)
        par_impar_pct = {k: round(v / total * 100, 1) for k, v in par_impar.items()}
        alto_baixo_pct = {k: round(v / total * 100, 1) for k, v in alto_baixo.items()}

        top_patterns = sorted(par_impar_pct.items(), key=lambda x: x[1], reverse=True)
        soma_mean = round(sum(somas) / len(somas), 1) if somas else 0
        soma_sorted = sorted(somas)

        num_z_scores = {}
        num_freq = Counter(all_numbers)
        exp_nums = (total * 5) / NUM_MAX
        std_nums = math.sqrt(exp_nums)
        for i in range(1, NUM_MAX + 1):
            if std_nums > 0:
                num_z_scores[i] = round((num_freq.get(i, 0) - exp_nums) / std_nums, 2)
            else:
                num_z_scores[i] = 0.0

        bonus_z_scores = {}
        all_bonus = [r["bonus"] for r in rows]
        bonus_freq = Counter(all_bonus)
        exp_bonus = total / BONUS_MAX
        std_bonus = math.sqrt(exp_bonus)
        for i in range(1, BONUS_MAX + 1):
            if std_bonus > 0:
                bonus_z_scores[i] = round((bonus_freq.get(i, 0) - exp_bonus) / std_bonus, 2)
            else:
                bonus_z_scores[i] = 0.0

        result = {
            "par_impar": par_impar_pct,
            "alto_baixo": alto_baixo_pct,
            "top_patterns": top_patterns,
            "soma": {
                "min": min(somas), "max": max(somas),
                "mean": soma_mean,
                "median": soma_sorted[len(soma_sorted) // 2] if soma_sorted else 0,
                "std": round(math.sqrt(sum((s - soma_mean) ** 2 for s in somas) / len(somas)), 1) if somas else 0,
                "most_common_range": f"{min(somas)}-{max(somas)}",
                "range_pct": 100,
            },
            "dezenas": {
                "counts": dict(dezenas_counter),
                "pct": {k: round(v / (total * 5) * 100, 1) for k, v in dezenas_counter.items()},
                "top_patterns": [],
            },
            "z_scores": {
                "nums": num_z_scores,
                "bonus": bonus_z_scores,
            },
            "delta": {
                "avg_delta_per_position": [
                    round(sum(d[i] for d in deltas if len(d) > i) / max(1, sum(1 for d in deltas if len(d) > i)), 1)
                    for i in range(4)
                ],
                "overall_avg_delta": round(sum(sum(d) for d in deltas) / max(1, sum(len(d) for d in deltas)), 1),
            },
            "repetitions": {
                "avg_repeat": round(sum(total_reps) / max(1, len(total_reps)), 2),
                "pct_zero_repeat": round(sum(1 for r in total_reps if r == 0) / max(1, len(total_reps)) * 100, 1),
            },
        }
        self._cache_advanced = result
        return result
