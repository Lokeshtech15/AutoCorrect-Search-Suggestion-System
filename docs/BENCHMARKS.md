# Benchmark Methodology: AutoCorrect – Real-Time Search Suggestion and Spelling Correction System

> **Status:** Methodology defined. **No benchmarks have been executed yet and no results exist.** All result tables below are empty templates awaiting real measurements.

---

## 1. Objectives

The benchmark suite empirically evaluates and compares the **Naive Levenshtein DP** and **Optimized Levenshtein DP** engines (and, separately where relevant, **Trie** prefix autocomplete) to answer:

1. How does query latency scale as dictionary size grows from 1,000 to 500,000 words?
2. How many DP calculations and candidates are eliminated by length-difference filtering (`|len(query) - len(word)| > T`)?
3. How much peak auxiliary memory is saved by switching from a full DP matrix to rolling rows?
4. Does the system produce accurate top-5 spelling corrections as measured by **Precision@5**?
5. Do Naive DP and Optimized DP return identical match sets and edit distances for every query under threshold $T$?

---

## 2. Experimental Matrix

| Parameter | Specification |
| --- | --- |
| **Dictionary Sizes ($N$)** | `1,000`, `10,000`, `50,000`, `100,000`, `500,000` words |
| **Queries per Dictionary Size** | At least **100 queries** per size |
| **Repetitions** | **5 repetitions** per configuration (dictionary size × algorithm) |
| **Algorithms Compared** | Naive Levenshtein DP (full matrix) vs. Optimized Levenshtein DP (length filter + rolling rows); Trie recorded separately for prefix queries |
| **Edit Distance Threshold ($T$)** | Fixed and recorded for every run (Naive and Optimized must always share the same $T$) |
| **Top-$k$ Cutoff** | $k = 5$ (for ranking output and Precision@5) |
| **Dictionary Format** | Words paired with their frequencies, stored under `data/dictionary/` |

---

## 3. Query Set Design

To ensure fair and representative evaluation across all five dictionary sizes:

- Prepare a query set containing **at least 100 queries per dictionary size** with known intended target word(s) so Precision@5 can be computed objectively.
- Include a documented mix of realistic input categories (e.g., exact valid words, single-character typos such as insertion/deletion/substitution, multi-character typos within $T$, out-of-threshold words, and incomplete prefixes for separate Trie autocomplete testing).
- Keep the exact same query list and threshold $T$ when comparing Naive DP and Optimized DP at a given dictionary size.
- Record the query set source/generation parameters alongside the benchmark output files.

---

## 4. Execution Protocol

To keep timings reproducible and minimize noise on the JVM:

1. **Record Environment Details:** Capture CPU model, core count, RAM, OS version, Java (JDK) version, JVM flags (e.g., heap size), and Spring Boot version.
2. **Load Dictionary Cleanly:** Load only the target dictionary size $N$ (with word frequencies) prior to timing. Exclude startup/file I/O time from query latency measurements.
3. **Warm-up Phase:** Run a warm-up pass before recording timings so JVM JIT compilation and class loading do not skew the first repetition.
4. **Measured Repetitions:** Execute **5 full repetitions** of the query workload (100+ queries each) for Naive DP and 5 for Optimized DP.
5. **Isolate Memory Measurement:** Track peak auxiliary memory allocated/used during query execution (e.g., DP matrix vs. rolling rows, plus any candidate collection) using a consistent method across both implementations. Note any GC runs or instrumentation overhead.
6. **Correctness Check:** Verify that for every query, Optimized DP yields the exact same candidate words, edit distances ($\le T$), and ranked order as Naive DP.
7. **Save Raw & Aggregated Data:** Store per-repetition raw outputs and aggregated summary statistics under `benchmarks/results/`.

---

## 5. Metrics Definitions

| Metric | Definition | Unit |
| --- | --- | --- |
| **Average Query Latency** | Mean elapsed wall-clock time per query across all queries in a repetition, then summarized across the 5 repetitions (report mean and standard deviation / spread) | ms (or µs) |
| **DP Calculations** | Number of full Levenshtein distance computations invoked per query (`N` for Naive; `K <= N` for Optimized) | count / query |
| **Candidates Eliminated** | Number (and percentage) of dictionary words skipped by the length-difference filter: $N - K$, and $\frac{N - K}{N} \times 100\%$ | count & % |
| **Peak Auxiliary Memory** | Maximum extra working memory required during a single query's DP computation (and ranking structure), separate from static dictionary storage | bytes / KB / MB |
| **Precision@5** | Fraction of queries for which the expected target word appears in (or fraction of top-5 returned suggestions that are relevant to) the top-5 ranked results, evaluated consistently across the labeled query set | score in `[0.0, 1.0]` (or %) |

> **Formula note for Precision@5:** Document explicitly in the result metadata which convention is used when executing the benchmark:
> - **Top-1 Target Hit Rate@5** (single expected correction per typo query): $\frac{1}{|Q|} \sum_{q \in Q} \mathbf{1}[\text{target}(q) \in \text{top}_5(q)]$, or
> - **Multi-Relevant Precision@5** (set of relevant suggestions per query): $\frac{1}{|Q|} \sum_{q \in Q} \frac{|\text{top}_5(q) \cap \text{relevant}(q)|}{5}$.

---

## 6. Planned Result Storage & Graphs

### 6.1 Directory Layout
```text
benchmarks/
├── results/    # Raw per-repetition CSV/JSON logs and aggregated summary tables
└── graphs/     # Rendered plots comparing Naive vs. Optimized DP
```

### 6.2 Required Graphs (`benchmarks/graphs/`)
1. **Average Query Latency vs. Dictionary Size** — Comparing Naive DP and Optimized DP across `1,000`, `10,000`, `50,000`, `100,000`, and `500,000` words (with error bars across the 5 repetitions).
2. **DP Calculations vs. Dictionary Size** — Comparing Naive DP ($N$ calculations) against Optimized DP ($K$ calculations after length-difference filtering).

*(Additional optional plots such as Candidates Eliminated %, Peak Auxiliary Memory, and Precision@5 may also be generated once real data is collected.)*

---

## 7. Results Template *(Pending Execution)*

Do **not** fill this table until real benchmark runs are completed and saved to `benchmarks/results/`.

| Dictionary Size ($N$) | Algorithm | Queries | Repetitions | Avg Latency | DP Calculations | Candidates Eliminated | Peak Aux Memory | Precision@5 |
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
