# AutoCorrect – Real-Time Search Suggestion and Spelling Correction System

A web application that shows helpful word suggestions as users type — similar to the suggestion bar above a mobile keyboard. It uses **Levenshtein Edit Distance with Dynamic Programming (DP)** and compares a **Naive** baseline against an **Optimized** version to show real speed and memory improvements.

> **Current Status:** Planning and documentation phase. No application code, dependencies, or benchmark results exist yet.

---

## What It Does

When a user types a word (even with typos) into the search box, the app automatically displays ranked word suggestions below or above the input. The app **never automatically replaces** what the user typed — the user chooses whether to click or accept a suggestion.

### Key Features
- **Live word suggestions** as the user types
- **Spelling correction** using Levenshtein Edit Distance (DP)
- **Search box with suggestion selection**
- **Naive vs. Optimized comparison** on the same query
- **Performance dashboard** showing real benchmark results and graphs

---

## Algorithms

1. **Levenshtein Edit Distance (Dynamic Programming):** Counts the minimum insertions, deletions, and substitutions needed to turn one word into another.
2. **Naive DP (Baseline):** Checks the query against **every** word in the dictionary using a full 2D DP matrix for each word.
3. **Optimized DP:**
   - **Length-based filtering:** Skips any word when `|len(query) - len(word)| > T` (where `T` is the maximum edit-distance threshold).
   - **Rolling rows:** Uses only two 1D rows instead of a full 2D matrix to reduce extra memory.

### How Suggestions Are Ranked
1. **Lowest edit distance first** (closest match at the top).
2. **Higher word frequency first** when two words have the same edit distance.
3. **No auto-replace** — suggestions are only displayed until the user selects one.

---

## Technology Stack

- **Frontend:** React + CSS
- **Backend:** Python + FastAPI
- **API Communication:** REST APIs (JSON)
- **Dictionary:** Words and their frequencies stored in `data/dictionary/`

---

## Project Structure

```text
AutoCorrect-Search-Suggestion-System/
├── frontend/               # React + CSS web application (planned)
├── backend/                # Python + FastAPI backend and DP algorithms (planned)
├── data/
│   └── dictionary/         # Word and frequency datasets
├── benchmarks/
│   ├── results/            # Saved benchmark outputs (pending)
│   └── graphs/             # Latency and DP calculation graphs (pending)
├── docs/
│   ├── PROJECT_SPEC.md     # Project goals, features, and architecture
│   ├── ALGORITHM.md        # Step-by-step explanation of Naive & Optimized DP
│   ├── COMPLEXITY.md       # Beginner-friendly time and space complexity
│   └── BENCHMARKS.md       # Benchmark plan, metrics, and empty result table
├── README.md               # Project overview
└── .gitignore              # Git ignore rules
```

---

## Benchmarking Plan

We will compare Naive DP and Optimized DP across five dictionary sizes:

- **Dictionary sizes:** `1,000`, `10,000`, `50,000`, `100,000`, and `500,000` words
- **Queries:** At least `100` queries per dictionary size
- **Repetitions:** `5` repetitions per setup
- **Metrics measured:** Query latency, DP calculations, candidates eliminated, peak auxiliary memory, and Precision@5
- **Graphs:** Performance graphs saved under `benchmarks/graphs/`

No benchmark results are filled in yet. We will never invent or estimate results. See [docs/BENCHMARKS.md](./docs/BENCHMARKS.md) for details.

---

## Documentation

| Document | What's Inside |
| --- | --- |
| [docs/PROJECT_SPEC.md](./docs/PROJECT_SPEC.md) | Project objective, features, requirements, and system architecture |
| [docs/ALGORITHM.md](./docs/ALGORITHM.md) | Simple explanation of Levenshtein Edit Distance, Naive DP, and Optimized DP |
| [docs/COMPLEXITY.md](./docs/COMPLEXITY.md) | Time and space complexity of Naive DP and Optimized DP |
| [docs/BENCHMARKS.md](./docs/BENCHMARKS.md) | Benchmark methodology, metrics, and empty results template |
