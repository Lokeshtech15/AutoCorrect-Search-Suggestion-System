# Benchmark Methodology

> **Status:** Benchmark runner (`benchmarks/run_benchmark.py`) is implemented and verified with a small **smoke test** on `data/dictionary/sample_dictionary.csv` (262 words). **Full 1,000–500,000 word benchmarks have NOT been executed yet.** Never fill in invented or estimated numbers.

---

## 1. Goals

Our benchmarks compare **Naive Levenshtein DP** (full matrix) against **Optimized Levenshtein DP** (length filtering + rolling rows) to measure:

1. How query latency grows as the dictionary increases from `1,000` to `500,000` words.
2. How many DP calculations are avoided by length-based filtering (`|len(query) - len(word)| > T`).
3. How much peak auxiliary memory is saved by rolling rows compared to a full 2D matrix.
4. How accurate the top 5 suggestions are using **Precision@5**.
5. Whether Naive DP and Optimized DP return identical matches and edit distances (≤ `T`).

---

## 2. Benchmark Setup

| Setting | Requirement |
| --- | --- |
| **Dictionary sizes (`N`)** | `1,000`, `10,000`, `50,000`, `100,000`, and `500,000` words |
| **Queries per size** | At least **100 queries** per dictionary size |
| **Repetitions** | **5 repetitions** for each dictionary size and algorithm |
| **Algorithms tested** | Naive Levenshtein DP vs. Optimized Levenshtein DP |
| **Edit threshold (`T`)** | Same fixed value of `T` for both algorithms in every run (record `T` with results) |
| **Top-`k` cutoff** | `k = 5` (used for Precision@5) |
| **Dictionary format** | Words and their frequencies stored in `data/dictionary/` |

---

## 3. Query Set Guidelines

- Prepare at least **100 queries** for each dictionary size.
- Store the expected target word(s) for each query so **Precision@5** can be calculated objectively.
- Include a realistic mix of inputs, such as:
  - Exact valid words
  - Single-letter typos (insertions, deletions, substitutions)
  - Multi-letter typos within threshold `T`
  - Words with no close match within `T`
- Use the **exact same query list** when comparing Naive DP and Optimized DP at a given dictionary size.

---

## 4. How to Run a Fair Benchmark

1. **Record machine & Python details:** CPU, RAM, OS, Python version, and FastAPI version (if timing via API).
2. **Load dictionary once before timing:** Keep file reading time separate from query latency.
3. **Run a small warm-up:** Run a few unmeasured queries first so initial setup overhead doesn't skew repetition 1.
4. **Execute 5 repetitions:** Time the full query set (100+ queries) 5 times for Naive DP and 5 times for Optimized DP.
5. **Measure auxiliary memory consistently:** Record peak extra memory used during query execution (e.g., using Python's `tracemalloc`) separately from static dictionary memory.
6. **Verify correctness:** Confirm that Optimized DP returns the exact same words, edit distances, and ranking order as Naive DP for every query.
7. **Save real outputs:** Save raw per-repetition logs and summary averages under `benchmarks/results/`.

---

## 5. Metrics Defined

| Metric | What It Measures | Unit |
| --- | --- | --- |
| **Latency** | Average time per query across the query set and 5 repetitions (also record spread/std dev) | ms (or µs) |
| **DP Calculations** | Average number of Levenshtein DP comparisons run per query (`N` for Naive; `K <= N` for Optimized) | count / query |
| **Candidates Eliminated** | Words skipped by the length filter: `N - K` (and percentage `(N - K) / N * 100%`) | count & % |
| **Peak Auxiliary Memory** | Highest extra working memory used during query execution (DP table/rows and result list), excluding the loaded dictionary | bytes / KB / MB |
| **Precision@5** | How accurately the top 5 returned suggestions match the expected answer(s) across all labeled queries | score `0.0–1.0` (or `%`) |

> **Precision@5 note:** When saving results, note which standard definition was used:
> - **Hit Rate@5** (one expected word per typo query): fraction of queries where the expected word appears in the top 5 suggestions.
> - **Multi-relevant Precision@5** (multiple valid words per query): average of `(number of relevant words in top 5) / 5`.

---

## 6. Output Files and Graphs

```text
benchmarks/
├── results/    # Raw and summary CSV/JSON benchmark outputs (no fake data)
└── graphs/     # Performance graphs generated from real benchmark results
```

### Planned Graphs (`benchmarks/graphs/`)
1. **Average Latency vs. Dictionary Size** (Naive DP vs. Optimized DP across `1,000` to `500,000` words).
2. **DP Calculations vs. Dictionary Size** (Naive DP vs. Optimized DP showing comparisons saved by length filtering).
3. *(Optional)* **Candidates Eliminated (%)** and **Peak Auxiliary Memory** comparison charts.

---

### Commands

Smoke test (small sample dictionary; writes separate `smoke_test_*` files):
```bash
backend\.venv\Scripts\python.exe benchmarks/run_benchmark.py --smoke
```

Full benchmark (requires a real word-frequency CSV with at least 500,000 entries):
```bash
python benchmarks/run_benchmark.py --dictionary <path-to-real-dictionary.csv> --sizes 1000 10000 50000 100000 500000 --queries 100 --reps 5 --threshold 2
```

### Full Results Template *(Pending Execution)*

Leave empty until real benchmarks are executed and saved in `benchmarks/results/summary.json`.

| Dictionary Size (`N`) | Algorithm | Queries | Repetitions | Avg Latency | DP Calculations | Candidates Eliminated | Peak Aux Memory | Precision@5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1,000 | Naive DP | TBD (≥100) | 5 | — | — | — | — | — |
| 1,000 | Optimized DP | TBD (≥100) | 5 | — | — | — | — | — |
| 10,000 | Naive DP | TBD (≥100) | 5 | — | — | — | — | — |
| 10,000 | Optimized DP | TBD (≥100) | 5 | — | — | — | — | — |
| 50,000 | Naive DP | TBD (≥100) | 5 | — | — | — | — | — |
| 50,000 | Optimized DP | TBD (≥100) | 5 | — | — | — | — | — |
| 100,000 | Naive DP | TBD (≥100) | 5 | — | — | — | — | — |
| 100,000 | Optimized DP | TBD (≥100) | 5 | — | — | — | — | — |
| 500,000 | Naive DP | TBD (≥100) | 5 | — | — | — | — | — |
| 500,000 | Optimized DP | TBD (≥100) | 5 | — | — | — | — | — |
