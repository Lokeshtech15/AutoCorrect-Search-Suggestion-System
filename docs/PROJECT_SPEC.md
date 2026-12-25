# Project Specification: AutoCorrect – Real-Time Search Suggestion and Spelling Correction System

> **Status:** Planning & Documentation Phase (no application code or benchmark results exist yet).

---

## 1. Project Objective

Build a web application that displays relevant word suggestions automatically as users type, similar to the suggestion bar above a mobile keyboard. The system combines:

- **Typo correction** powered by Levenshtein Edit Distance using Dynamic Programming (comparing a **Naive** baseline against an **Optimized** implementation).
- **Prefix-based autocomplete** powered by a **Trie** for incomplete words (as a complementary feature, not a replacement for the DP correction engine).
- **Frequency-aware ranking** that prioritizes lower edit distance first and higher word frequency second, while displaying suggestions without automatically modifying the user's input.
- **Empirical performance comparison and benchmarking** across multiple dictionary scales to measure latency, DP work performed, candidate elimination, peak auxiliary memory, and Precision@5.

---

## 2. Scope and Non-Goals

### In Scope
- Interactive web UI for real-time word suggestions, prefix autocomplete, and typo correction.
- Side-by-side comparison of Naive DP versus Optimized DP on the same query and dictionary.
- Performance dashboard visualizing benchmark metrics and algorithm comparisons.
- Java / Spring Boot backend exposing REST APIs backed by a word-frequency dictionary.
- Reproducible benchmarking plan covering five dictionary sizes from 1,000 to 500,000 words.

### Out of Scope (for Current Phase)
- Automatic replacement/rewriting of user input as they type.
- Replacing the Levenshtein DP typo-correction engine with the Trie.
- Context-aware sentence/n-gram or neural language modeling.
- Fabricated or estimated benchmark metrics.

---

## 3. Functional Requirements

### 3.1 Real-Time Search Suggestions & UX
- **Live suggestions:** Trigger suggestion lookups as the user types in the search box (with input handling/debouncing configured during implementation to keep interactions responsive).
- **Non-intrusive display:** Show ranked suggestions below or above the search box (similar to a mobile keyboard suggestion strip) **without automatically changing the user's input**.
- **Suggestion selection:** Allow the user to click or select a suggestion to populate or submit the search box intentionally.
- **Prefix autocomplete:** Suggest completions for incomplete words using the Trie.
- **Typo correction:** Suggest close dictionary matches for misspelled words using Levenshtein Edit Distance.

### 3.2 Algorithm Modes
The backend shall support the following algorithms:

1. **Naive Levenshtein DP (Baseline)**
   - Evaluates the query against **every** word in the active dictionary.
   - Allocates and populates a complete $(m + 1) \times (n + 1)$ DP matrix for each comparison.
2. **Optimized Levenshtein DP**
   - Filters out dictionary candidates whose absolute length difference from the query exceeds the maximum edit threshold $T$ (i.e., excludes any word where $|len(\text{query}) - len(\text{word})| > T$).
   - Uses rolling 1D rows instead of a full 2D matrix to reduce peak auxiliary memory.
3. **Trie (Prefix Autocomplete)**
   - Returns dictionary words matching the user's typed prefix.
   - Complements the DP correction engine for incomplete input; it **does not** replace DP-based typo correction.

### 3.3 Suggestion Ranking Rules
All typo-correction suggestions must follow this deterministic ranking order:

1. **Primary key:** Lowest Levenshtein edit distance first (ascending).
2. **Secondary key (tie-breaker):** Highest word frequency first (descending).
3. **Tertiary key (optional determinism tie-breaker):** Alphabetical order (ascending) when both edit distance and frequency are identical.

For prefix autocomplete suggestions from the Trie, matching words are ranked by highest word frequency first (with alphabetical order as a deterministic tie-breaker).

> **Note:** Suggestions are strictly advisory; selecting a suggestion requires explicit user action.

### 3.4 Naive vs. Optimized Comparison
- Allow running the same query against both the Naive DP and Optimized DP engines under the same threshold $T$ and dictionary size.
- Display both result sets alongside per-query runtime diagnostics (e.g., execution latency, number of DP calculations executed, candidates eliminated, and edit-distance match equivalence).

### 3.5 Performance Dashboard
- Present measured benchmark results across dictionary sizes (`1,000`, `10,000`, `50,000`, `100,000`, `500,000`).
- Visualize latency and DP calculation comparisons between Naive and Optimized DP using generated graphs stored under `benchmarks/graphs/` (or interactive charts driven by real data in `benchmarks/results/`).
- Display key metrics: average query latency, DP calculations, candidates eliminated, peak auxiliary memory, and Precision@5.
- Until benchmarks are actually executed, the dashboard must show an empty/pending state rather than placeholder or fabricated values.

---

## 4. Non-Functional Requirements

- **Correctness:** For any query and edit threshold $T$, the Optimized DP implementation must produce the exact same edit distances and candidate set as Naive DP restricted to distance $\le T$.
- **Responsiveness:** Low-latency API responses appropriate for interactive typing; measure and report actual latency rather than assuming targets.
- **Reproducibility:** Benchmark datasets, query sets, repetition counts, and output artifacts must be structured consistently under `data/` and `benchmarks/`.
- **Maintainability:** Clear separation between frontend presentation, backend REST controllers, dictionary management, ranking logic, and algorithm implementations.
- **Observability:** Instrument query execution to record DP calculations, candidates evaluated, candidates eliminated, latency, and auxiliary memory cleanly without distorting core algorithms.

---

## 5. System Architecture

### 5.1 Technology Stack
| Layer | Technology | Responsibility |
| --- | --- | --- |
| **Frontend** | React | Search box, real-time suggestion strip, prefix autocomplete UI, typo correction view, Naive vs. Optimized comparison panel, and performance dashboard |
| **Backend** | Java + Spring Boot | REST APIs, dictionary loading, Trie autocomplete, Naive & Optimized Levenshtein DP engines, suggestion ranking, and per-query instrumentation |
| **Data** | Word-frequency dictionary (`data/dictionary/`) | Stores dictionary words and their associated frequency counts across supported benchmark scales |
| **Benchmarks** | Output artifacts (`benchmarks/results/`, `benchmarks/graphs/`) | Raw/aggregated measurements and latency / DP calculation plots |

### 5.2 High-Level Data Flow

```mermaid
flowchart LR
    U["User"] --> FE["React Frontend"]
    FE -- "REST API (Query, Mode, Threshold T)" --> API["Spring Boot REST Controllers"]
    API --> SVC["Suggestion Service"]
    SVC --> TRIE["Trie Engine (Prefix Autocomplete)"]
    SVC --> NAIVE["Naive Levenshtein DP (Full Matrix)"]
    SVC --> OPT["Optimized Levenshtein DP (Length Filter + Rolling Rows)"]
    TRIE --> DICT["In-Memory Word-Frequency Dictionary"]
    NAIVE --> DICT
    OPT --> DICT
    TRIE --> RANK["Ranker (Distance asc, Frequency desc)"]
    NAIVE --> RANK
    OPT --> RANK
    RANK --> API
    API -- "JSON Suggestions + Metrics" --> FE
```

### 5.3 Planned Backend Components
- **Controller Layer:** Exposes REST endpoints for suggestions, prefix autocomplete, algorithm comparison, dictionary metadata, and benchmark results.
- **Service Layer:** Coordinates query normalization, delegates to Naive DP, Optimized DP, and/or Trie engines, collects execution metrics, and applies ranking rules.
- **Algorithm Layer:**
  - `Levenshtein` Naive DP (full matrix)
  - `Levenshtein` Optimized DP (length-difference filter + rolling rows)
  - `Trie` (prefix lookup and subtree completion)
- **Repository / Loader Layer:** Loads word-frequency datasets from `data/dictionary/` into memory.

### 5.4 Planned Frontend Components
- **Search Bar & Suggestion Strip:** Captures input without auto-mutating it; displays ranked suggestions and handles click/keyboard selection.
- **Mode & Parameter Controls:** Toggle between typo correction, prefix autocomplete, and edit threshold $T$ (with optional dictionary size selector if supported by the loaded backend dataset).
- **Algorithm Comparison View:** Runs Naive vs. Optimized side-by-side and reports timing, DP calls, and candidate elimination.
- **Performance Dashboard:** Loads measured benchmark outputs and displays latency, DP calculation graphs, memory, and Precision@5 summaries.

### 5.5 Planned REST API Surface
*(Exact URLs, query parameters, and JSON schemas will be finalized during backend implementation.)*

| Capability | Purpose |
| --- | --- |
| Typo-correction suggestions | Accept query, algorithm mode (`naive` / `optimized`), threshold $T$, and limit $k$; return ranked suggestions and query metrics |
| Prefix autocomplete | Accept prefix and limit $k$; return Trie-based word completions ranked by frequency |
| Algorithm comparison | Accept query, threshold $T$, and limit $k$; execute both Naive and Optimized DP and return side-by-side results and metrics |
| Dictionary info | Report currently loaded dictionary size and metadata |
| Benchmark data | Serve measured summary metrics from `benchmarks/results/` for the dashboard |

---

## 6. Repository Structure

```text
AutoCorrect-Search-Suggestion-System/
├── frontend/               # React web application (planned)
├── backend/                # Java + Spring Boot REST API and algorithms (planned)
├── data/
│   └── dictionary/         # Word and frequency datasets (1K–500K words)
├── benchmarks/
│   ├── results/            # Measured benchmark outputs (no fabricated data)
│   └── graphs/             # Latency and DP calculation plots
├── docs/
│   ├── PROJECT_SPEC.md     # Project specification and architecture
│   ├── ALGORITHM.md        # Algorithm explanations and recurrences
│   ├── COMPLEXITY.md       # Time and space complexity analysis
│   └── BENCHMARKS.md       # Benchmark methodology and metrics
├── README.md               # Project overview
└── .gitignore              # Ignore rules for Java, Maven, React, Node.js, IDEs
```

---

## 7. Team Milestones (Suggested Order)

1. **Documentation & Structure** *(current phase)* — Repository layout and specifications agreed upon by the team.
2. **Dictionary Preparation** — Prepare word-frequency dictionary files for sizes `1,000`, `10,000`, `50,000`, `100,000`, and `500,000`.
3. **Backend Algorithms & APIs** — Implement Naive DP, Optimized DP, Trie, ranking, instrumentation, and Spring Boot REST endpoints.
4. **Correctness Verification** — Verify that Optimized DP matches Naive DP for all queries within threshold $T$, and validate ranking tie-breaking and Trie behavior.
5. **Frontend Application** — Build the React UI with live suggestions, selection, Naive vs. Optimized comparison, and performance dashboard.
6. **Benchmarking & Reporting** — Execute the benchmark protocol (100+ queries per size, 5 repetitions), save raw/aggregated outputs in `benchmarks/results/`, and generate graphs in `benchmarks/graphs/`.
