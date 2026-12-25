# AutoCorrect – Real-Time Search Suggestion and Spelling Correction System

A web application that displays relevant word suggestions automatically as users type — similar to the suggestion bar above a mobile keyboard — while comparing **Naive** and **Optimized** Levenshtein Edit Distance Dynamic Programming engines alongside a **Trie** for prefix autocomplete.

> **Current Status:** Project structure and documentation phase. Application code, dependency installation, and benchmarks have not been implemented or executed yet.

---

## Overview

As users enter queries in a search box, the system provides ranked, non-intrusive word suggestions without automatically changing the user's input. Users can review typo corrections, prefix completions, and side-by-side performance comparisons between baseline and optimized algorithms.

### Core Algorithms
- **Levenshtein Edit Distance (Dynamic Programming):** Computes the minimum insertions, deletions, and substitutions required to transform the query into a dictionary word.
- **Naive DP (Baseline):** Evaluates the query against every dictionary word using a complete $(m + 1) \times (n + 1)$ DP matrix per comparison.
- **Optimized DP:**
  - Filters out candidates where `|len(query) - len(word)| > T` (maximum edit threshold $T$).
  - Uses rolling 1D rows instead of a full 2D matrix to reduce peak auxiliary memory.
- **Trie (Prefix Tree):** Provides prefix-based autocomplete for incomplete words as an additional feature (not a replacement for the DP spelling correction engine).

### Suggestion Ranking
1. **Lowest edit distance first** (ascending).
2. **Higher word frequency first** (descending) when edit distances are equal.
3. **Never auto-replaces input** — suggestions are displayed for explicit user selection.

---

## Planned Features

- Real-time word suggestions as the user types
- Prefix autocomplete for incomplete words (Trie)
- Typo correction (Levenshtein Edit Distance DP)
- Search box with interactive suggestion selection
- Naive vs. Optimized algorithm comparison view
- Performance dashboard for benchmark results and graphs

---

## Technology Stack

- **Frontend:** React
- **Backend:** Java & Spring Boot
- **API Communication:** REST APIs
- **Dictionary Data:** Words and their frequencies (`data/dictionary/`)

---

## Project Structure

```text
AutoCorrect-Search-Suggestion-System/
├── frontend/               # React web application (planned)
├── backend/                # Java + Spring Boot REST API and algorithms (planned)
├── data/
│   └── dictionary/         # Word and frequency datasets
├── benchmarks/
│   ├── results/            # Raw and aggregated benchmark outputs (pending)
│   └── graphs/             # Latency and DP calculation graphs (pending)
├── docs/
│   ├── PROJECT_SPEC.md     # Objective, features, requirements, and architecture
│   ├── ALGORITHM.md        # Trie, Levenshtein recurrence, Naive DP, and Optimized DP
│   ├── COMPLEXITY.md       # Time and space complexity analysis
│   └── BENCHMARKS.md       # Benchmark methodology, metrics, and empty result template
├── README.md               # Project introduction
└── .gitignore              # Java, Maven, React, Node.js, and IDE ignore rules
```

---

## Benchmarking Plan

Benchmarks are planned across five dictionary sizes with **at least 100 queries per size** and **5 repetitions** per configuration:

- **Dictionary sizes:** `1,000`, `10,000`, `50,000`, `100,000`, and `500,000` words
- **Measured metrics:** Average query latency, DP calculations, candidates eliminated, peak auxiliary memory, and Precision@5
- **Planned graphs:** Latency comparison and DP calculation comparison (`benchmarks/graphs/`)

No benchmark results are reported yet. See [docs/BENCHMARKS.md](./docs/BENCHMARKS.md) for the full methodology.

---

## Documentation

| Document | Description |
| --- | --- |
| [docs/PROJECT_SPEC.md](./docs/PROJECT_SPEC.md) | Complete project objective, features, requirements, and architecture |
| [docs/ALGORITHM.md](./docs/ALGORITHM.md) | Trie, Levenshtein recurrence, Naive DP, and Optimized DP explanations |
| [docs/COMPLEXITY.md](./docs/COMPLEXITY.md) | Time and space complexity analysis of all implementations |
| [docs/BENCHMARKS.md](./docs/BENCHMARKS.md) | Benchmark methodology, metrics, and results template |
