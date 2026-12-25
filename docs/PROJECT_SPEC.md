# Project Specification: AutoCorrect – Real-Time Search Suggestion and Spelling Correction System

> **Status:** Core application implemented and tested; full 1,000–500,000 word benchmarks and cloud deployment pending.

---

## 1. Project Objective

Build a simple, fast web application that displays relevant word suggestions automatically as users type — similar to the suggestion bar above a mobile keyboard.

The core goal is to implement and compare two versions of **Levenshtein Edit Distance using Dynamic Programming (DP)**:
- A **Naive DP** baseline that checks every word using a full matrix.
- An **Optimized DP** version that uses length-based candidate filtering and rolling rows to reduce work and memory.

---

## 2. Scope

### In Scope
- React + CSS frontend with a clean search box and live suggestion bar.
- Python + FastAPI backend serving REST APIs.
- Naive Levenshtein DP and Optimized Levenshtein DP engines.
- Ranking suggestions by edit distance ascending, then word frequency descending.
- Side-by-side comparison of Naive vs. Optimized DP on the same query.
- Performance dashboard displaying real benchmark results and graphs.
- Benchmarks across five dictionary sizes from `1,000` to `500,000` words.

### Out of Scope
- Automatically replacing or rewriting the user's text while typing.
- Sentence-level grammar checking or machine learning / neural models.
- Fake or placeholder benchmark numbers.

---

## 3. Functional Requirements

### 3.1 Live Search & Suggestion Behavior
- **Real-time suggestions:** Fetch and display suggestions automatically as the user types in the search box.
- **No auto-replace:** Suggestions appear as options to choose from; the app must **never** change the user's input automatically.
- **User selection:** Clicking or choosing a suggestion fills the search box only when the user intentionally selects it.
- **Lightweight prefix matching:** For incomplete words such as `ama`, uses ordinary Python `startswith()` ranked by word frequency (no Trie).
- **Maximum edit threshold `T`:** Only dictionary words within edit distance `T` (default `2`, configurable via API) are returned as typo corrections.

### 3.2 Algorithm Requirements
1. **Naive Levenshtein DP (Baseline)**
   - Compares the query against **every** word in the dictionary.
   - Builds a **complete 2D DP matrix** of size `(m + 1) × (n + 1)` for every comparison.
2. **Optimized Levenshtein DP**
   - Uses **length-based candidate filtering**: skips any word where `|len(query) - len(word)| > T`.
   - Uses **rolling rows** (only two 1D arrays instead of a full 2D matrix) to reduce auxiliary memory.
   - Must return the exact same words and edit distances (≤ `T`) as Naive DP.

### 3.3 Ranking Rules
Suggestions must always be sorted in this order:
1. **Edit distance (ascending):** Smaller edit distance comes first (exact matches with distance `0` are highest).
2. **Word frequency (descending):** When two words have the same edit distance, the more common word comes first.
3. **Alphabetical order (ascending):** Optional final tie-breaker if both edit distance and frequency are identical.

### 3.4 Naive vs. Optimized Comparison
- Let users run the same query through both Naive DP and Optimized DP with the same threshold `T`.
- Show both suggestion lists side by side along with query stats:
  - Query latency
  - Number of DP calculations run
  - Number of candidates eliminated
  - Peak auxiliary memory (when measured)

### 3.5 Performance Dashboard
- Show measured benchmark results for dictionary sizes `1,000`, `10,000`, `50,000`, `100,000`, and `500,000`.
- Display generated performance graphs from `benchmarks/graphs/` (or charts powered by real saved files in `benchmarks/results/`).
- Until real benchmarks are run, display an empty/pending message instead of fake numbers.

---

## 4. Non-Functional Requirements

- **Correctness:** Optimized DP must produce the exact same matches and distances (≤ `T`) as Naive DP for every query.
- **Simplicity & Readability:** Clean, beginner-friendly Python and React code with clear separation between algorithms, API routes, and UI components.
- **Responsiveness:** Fast API responses for live typing (measure actual latency in benchmarks rather than guessing).
- **Reproducibility:** Clear folder structure under `data/` and `benchmarks/` so the team can rerun tests consistently.

---

## 5. System Architecture

### 5.1 Technology Stack
| Layer | Technology | Role |
| --- | --- | --- |
| **Frontend** | React + CSS | Search input, live suggestion list, suggestion selection, comparison view, and performance dashboard |
| **Backend** | Python + FastAPI | REST API endpoints, dictionary loader, Naive & Optimized DP engines, ranking, and query metrics |
| **Data** | Word-frequency files (`data/dictionary/`) | Stores dictionary words and their frequency counts |
| **Benchmarks** | Output folder (`benchmarks/results/`, `benchmarks/graphs/`) | Stores measured benchmark files and generated performance graphs |

### 5.2 High-Level Data Flow

```mermaid
flowchart LR
    U["User"] --> FE["React + CSS Frontend"]
    FE -- "REST API (query, mode, T)" --> API["Python + FastAPI Backend"]
    API --> SVC["Suggestion Service"]
    SVC --> NAIVE["Naive Levenshtein DP (Full Matrix)"]
    SVC --> OPT["Optimized Levenshtein DP (Length Filter + Rolling Rows)"]
    NAIVE --> DICT["Word-Frequency Dictionary"]
    OPT --> DICT
    NAIVE --> RANK["Ranker (Distance asc, Frequency desc)"]
    OPT --> RANK
    RANK --> API
    API -- "JSON (suggestions + metrics)" --> FE
```

### 5.3 Planned Backend Structure (Python + FastAPI)
- **API routes:** Handle HTTP requests for live suggestions, algorithm comparison, dictionary info, and benchmark data.
- **Algorithm module:** Contains `naive_levenshtein` (full matrix) and `optimized_levenshtein` (length filter + rolling rows).
- **Suggestion & ranking service:** Runs the chosen algorithm, tracks DP calls and skipped candidates, and sorts results by `(distance ASC, frequency DESC)`.
- **Dictionary loader:** Reads word-frequency files from `data/dictionary/` into memory when the server starts.

### 5.4 Planned Frontend Structure (React + CSS)
- **Search bar & suggestion strip:** Captures user typing without auto-replacing text and lets users click a suggestion to select it.
- **Controls:** Choose algorithm (`Naive` or `Optimized`) and edit-distance threshold `T`.
- **Comparison view:** Shows Naive vs. Optimized results and metrics side by side.
- **Performance dashboard:** Displays benchmark summaries and graphs once real tests are complete.

### 5.5 Implemented REST API Endpoints

| Endpoint | Purpose |
| --- | --- |
| `GET /` | Basic welcome/running status check |
| `GET /health` | Health check with loaded dictionary size and metadata |
| `GET /api/suggest?query=amazom` | Returns ranked suggestions (`prefix` or `correction`) and live metrics; supports optional `mode` (`optimized` / `naive`), `threshold`, and `limit` |
| `GET /api/benchmarks` | Serves measured benchmark results from `benchmarks/results/summary.json`, or a `pending` status until full benchmarks are executed |

---

## 6. Repository Structure

```text
AutoCorrect-Search-Suggestion-System/
├── frontend/               # React + CSS web app (planned)
├── backend/                # Python + FastAPI backend (planned)
├── data/
│   └── dictionary/         # Word and frequency datasets
├── benchmarks/
│   ├── results/            # Raw & summary benchmark outputs (no fake data)
│   └── graphs/             # Generated performance graphs
├── docs/
│   ├── PROJECT_SPEC.md     # Project spec & architecture
│   ├── ALGORITHM.md        # Levenshtein DP explanations
│   ├── COMPLEXITY.md       # Time & space complexity analysis
│   └── BENCHMARKS.md       # Benchmark methodology & empty table
├── README.md               # Project introduction
└── .gitignore              # Git ignore rules
```

---

## 7. Team Milestones

1. **Documentation & Structure** *(current phase)* — Finalize folder layout and docs.
2. **Dictionary Preparation** — Prepare word-frequency files for `1,000`, `10,000`, `50,000`, `100,000`, and `500,000` words.
3. **Backend Implementation** — Build Naive DP, Optimized DP, ranking logic, metrics tracking, and FastAPI endpoints.
4. **Correctness Testing** — Confirm Optimized DP gives the exact same results as Naive DP for all test queries within threshold `T`.
5. **Frontend Implementation** — Build the React + CSS UI with live suggestions, comparison view, and dashboard.
6. **Benchmarking & Graphs** — Run 100+ queries per size with 5 repetitions, save real results to `benchmarks/results/`, and generate graphs in `benchmarks/graphs/`.
