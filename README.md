# AutoCorrect – Real-Time Search Suggestion and Spelling Correction System

A **ShopSmart** demo e-commerce storefront powered by **AutoCorrect**, demonstrating real-time word suggestions and spelling correction as users search for products. It uses **Python + FastAPI** on the backend, **React + CSS** on the frontend, and compares **Naive** vs. **Optimized** **Levenshtein Edit Distance (Dynamic Programming)**.

---

## Live Deployment

- **Frontend (Vercel):** https://auto-correct-search-suggestion-syst.vercel.app/
- **Backend API (Render):** https://autocorrect-api-wwqx.onrender.com

---

## Completed Features

- **ShopSmart e-commerce storefront** (`frontend/`) powered by AutoCorrect search:
  - White & soft-purple/blue responsive layout (desktop & mobile)
  - Sticky header with ShopSmart branding (*Powered by AutoCorrect*), prominent search bar, category nav, live API status pill, and cart drawer with item count
  - 24 demo products across 6 categories (`Smartphones`, `Laptops`, `Headphones`, `Smart Watches`, `Accessories`, `Home & Kitchen`) with INR sample prices and local SVG product illustrations (no external broken images)
  - Category filtering, product search, price sorting (Low to High / High to Low), and local demo cart state (no login, payments, or real orders)
  - Live suggestions with ~200 ms debounce directly below the search input (max 5, no auto-replace, no "Did you mean?", click/Enter/Arrow keys/Escape)
  - `"How AutoCorrect Search Works"` section and `"Algorithm Performance"` section with live Naive vs. Optimized DP comparison and pending benchmark status panel
- **Demo product catalogue** (`backend/products.py`, `data/products/products.csv` — 24 illustrative products with keywords)
- **Dictionary-backed suggestion engine** (`backend/dictionary.py`, `data/dictionary/dictionary_5000.csv` — **5,000 unique words** combining all 262 preserved project words with genuine frequencies from the Google Web Trillion Word Corpus; missing product keywords are indexed separately using actual catalogue occurrence counts without modifying the 5,000-word dictionary)
- **Levenshtein Edit Distance DP** (`backend/algorithms.py`):
  - `levenshtein_distance_naive()` — complete 2D DP matrix
  - `levenshtein_distance_optimized()` — rolling 1D rows
  - `passes_length_filter()` — skips words where `|len(query) - len(word)| > T`
- **Lightweight prefix matching** with Python `startswith()` for incomplete words (e.g., `ama` → `amazon`, `amazing`, `amaze`) ranked by frequency
- **Typo correction** with threshold `T = 2` (default) ranked by edit distance ascending, then word frequency descending (top 5 suggestions, never auto-replaces input)
- **FastAPI REST API** (`backend/main.py`):
  - `GET /` — API status
  - `GET /health` — health check + actual dictionary size + product count
  - `GET /api/suggest?query=iphnoe` — suggestions + live query metrics (`mode`, `threshold`, `limit` optional)
  - `GET /api/products?query=iphone` — search, filter (`category`), and sort (`price_asc` / `price_desc`) demo products
  - `GET /api/benchmarks` — serves real saved summary JSON (reports `pending` until full benchmarks are run)
- **Automated unit & API tests** (`backend/test_autocorrect.py`)
- **Benchmark runner & graph generator** (`benchmarks/run_benchmark.py`) with smoke test verified
- **Deployment configs** for **Vercel** (frontend) and **Render** (backend)

---

## Project Structure

```text
AutoCorrect-Search-Suggestion-System/
├── frontend/
│   ├── public/images/          # 24 local SVG product illustrations
│   ├── src/
│   │   ├── api/autocorrectApi.js
│   │   ├── components/
│   │   │   ├── HowItWorks.jsx
│   │   │   ├── PerformanceSection.jsx
│   │   │   └── SearchSection.jsx
│   │   ├── App.css
│   │   ├── App.jsx
│   │   ├── index.css
│   │   └── main.jsx
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   ├── vercel.json
│   └── vite.config.js
├── backend/
│   ├── .env.example
│   ├── algorithms.py
│   ├── dictionary.py
│   ├── main.py
│   ├── products.py
│   ├── requirements.txt
│   └── test_autocorrect.py
├── data/
│   ├── dictionary/
│   │   ├── dictionary_5000.csv
│   │   └── sample_dictionary.csv
│   └── products/
│       └── products.csv
├── benchmarks/
│   ├── graphs/
│   ├── results/
│   └── run_benchmark.py
├── docs/
│   ├── ALGORITHM.md
│   ├── BENCHMARKS.md
│   ├── COMPLEXITY.md
│   └── PROJECT_SPEC.md
├── .gitignore
├── README.md
└── render.yaml
```

---

## Local Development

### 1. Backend (Python + FastAPI)

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Verify the API:
- Health: `http://localhost:8000/health`
- Prefix suggestion: `http://localhost:8000/api/suggest?query=ama`
- Typo correction: `http://localhost:8000/api/suggest?query=amazom`
- Benchmarks status: `http://localhost:8000/api/benchmarks`

### 2. Frontend (React + Vite + CSS)

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173`. Set `VITE_API_BASE_URL` in `frontend/.env` if your backend runs on another URL.

---

## Automated Tests

Run from the repository root:

```bash
backend\.venv\Scripts\python.exe -m unittest discover -s backend -p "test_*.py" -v
```

Covers identical words, empty strings, insertion/deletion/substitution, length filtering, Naive vs. Optimized consistency, threshold filtering, ranking rules, prefix suggestions, and FastAPI endpoint responses.

---

## Benchmarking

### Smoke Test (sample dictionary — does not claim full sizes)

```bash
backend\.venv\Scripts\python.exe benchmarks/run_benchmark.py --smoke
```

Writes separate `smoke_test_results.csv`, `smoke_test_summary.json`, and `smoke_test_*.svg` files.

### Full Benchmark (1,000 to 500,000 real words)

Supply a **real** word-frequency CSV (`word,frequency` columns) containing at least 500,000 entries:

```bash
python benchmarks/run_benchmark.py --dictionary <path-to-real-dictionary.csv> --sizes 1000 10000 50000 100000 500000 --queries 100 --reps 5 --threshold 2
```

Generates:
- `benchmarks/results/benchmark_results.csv`
- `benchmarks/results/summary.json` (served automatically by `GET /api/benchmarks`)
- Latency and DP-calculation graphs in `benchmarks/graphs/` (PNG via `matplotlib` if installed, otherwise standalone SVG)

No fake dictionary entries or fabricated benchmark numbers are generated. See [docs/BENCHMARKS.md](./docs/BENCHMARKS.md) for methodology and status.

---

## Deployment Preparation

### Backend on Render
1. Push the repository to GitHub.
2. In Render, create a new **Web Service** (or use the included [render.yaml](./render.yaml) Blueprint).
3. Settings:
   - **Root Directory:** `backend`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/health`
   - **Environment Variables:**
     - `DICTIONARY_PATH` = `../data/dictionary/dictionary_5000.csv` (configured in `render.yaml`)
     - `PRODUCTS_PATH` = `../data/products/products.csv` (configured in `render.yaml`)
     - `CORS_ORIGINS` = your Vercel frontend URL (e.g. `https://auto-correct-search-suggestion-syst.vercel.app`)

### Frontend on Vercel
1. In Vercel, import the GitHub repository.
2. Settings:
   - **Root Directory:** `frontend`
   - **Framework Preset:** Vite
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
   - **Environment Variables:**
     - `VITE_API_BASE_URL` = your deployed Render backend URL (e.g. `https://autocorrect-api.onrender.com`)
3. `frontend/vercel.json` is already configured for SPA routing.

---

## Dataset Attribution

The expanded dictionary (`data/dictionary/dictionary_5000.csv`, **5,000 unique words**) was built from:

- **Google Web Trillion Word Corpus (via Peter Norvig's `count_1w.txt`):** https://norvig.com/ngrams/count_1w.txt (derived from Google's Web 1T 5-gram corpus, unigram counts).
- **Project starter words (`data/dictionary/sample_dictionary.csv`):** All **262** original words are preserved:
  - **257** matched the corpus and use their genuine Google Web occurrence counts.
  - **5** modern technical/product terms not present in the 2006 corpus (`fastapi`, `github`, `nodejs`, `spotify`, `vercel`) retain their original positive frequencies from `sample_dictionary.csv`.
- Remaining **4,738** entries are the highest-frequency clean ASCII alphabetic English words from `count_1w.txt` (single-letter tokens restricted to `a` and `i`). All 5,000 entries are unique, lowercase, deduplicated, and have strictly positive integer frequencies.

---

## Documentation

| Document | Description |
| --- | --- |
| [docs/PROJECT_SPEC.md](./docs/PROJECT_SPEC.md) | Objective, features, requirements, and system architecture |
| [docs/ALGORITHM.md](./docs/ALGORITHM.md) | Levenshtein Edit Distance, Naive DP, and Optimized DP |
| [docs/COMPLEXITY.md](./docs/COMPLEXITY.md) | Time and space complexity analysis |
| [docs/BENCHMARKS.md](./docs/BENCHMARKS.md) | Benchmark methodology, smoke test note, and pending full table |
