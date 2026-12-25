import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from dictionary import (
    DEFAULT_DICTIONARY_PATH,
    DEFAULT_LIMIT,
    DEFAULT_THRESHOLD,
    SuggestionEngine,
    load_dictionary,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BENCHMARK_SUMMARY_PATH = REPO_ROOT / "benchmarks" / "results" / "summary.json"
DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]


def _get_cors_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "")
    if not raw.strip():
        return DEFAULT_CORS_ORIGINS
    origins = [origin.strip() for origin in raw.split(",") if origin.strip()]
    return origins or DEFAULT_CORS_ORIGINS


def _resolve_dictionary_path(raw_path: str | None) -> Path:
    if not raw_path or not raw_path.strip():
        return DEFAULT_DICTIONARY_PATH

    candidate = Path(raw_path.strip())
    if candidate.is_absolute() or candidate.is_file():
        return candidate

    backend_relative = Path(__file__).resolve().parent / candidate
    if backend_relative.is_file():
        return backend_relative

    repo_relative = REPO_ROOT / candidate
    if repo_relative.is_file():
        return repo_relative

    return candidate


dictionary_path = _resolve_dictionary_path(os.getenv("DICTIONARY_PATH"))
dictionary_entries = load_dictionary(dictionary_path)
suggestion_engine = SuggestionEngine(dictionary_entries)

app = FastAPI(
    title="AutoCorrect API",
    description="Real-time word suggestion and spelling correction system",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_get_cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "Welcome to AutoCorrect!",
        "status": "Backend is running",
    }


@app.get("/health")
def health():
    filename_lower = dictionary_path.name.lower()
    if "sample" in filename_lower:
        dictionary_kind = "sample"
    elif dictionary_path.name == "dictionary_5000.csv":
        dictionary_kind = "expanded"
    else:
        dictionary_kind = "custom"

    return {
        "status": "ok",
        "dictionary_size": suggestion_engine.size,
        "dictionary_file": dictionary_path.name,
        "dictionary_kind": dictionary_kind,
    }


@app.get("/api/suggest")
def suggest(
    query: str = Query(default="", max_length=64, description="Word or prefix to suggest/correct"),
    mode: str = Query(default="optimized", description="DP algorithm mode: 'optimized' or 'naive'"),
    threshold: int = Query(
        default=DEFAULT_THRESHOLD,
        ge=0,
        le=5,
        description="Maximum Levenshtein edit distance threshold T",
    ),
    limit: int = Query(
        default=DEFAULT_LIMIT,
        ge=1,
        le=20,
        description="Maximum number of suggestions to return",
    ),
):
    normalized_mode = mode.lower().strip()
    if normalized_mode not in ("naive", "optimized"):
        raise HTTPException(
            status_code=400,
            detail="Invalid mode. Use 'optimized' or 'naive'.",
        )

    return suggestion_engine.suggest(
        query=query,
        mode=normalized_mode,
        threshold=threshold,
        limit=limit,
    )


@app.get("/api/benchmarks")
def benchmarks():
    summary_path = Path(
        os.getenv("BENCHMARK_SUMMARY_PATH", str(DEFAULT_BENCHMARK_SUMMARY_PATH))
    )

    if not summary_path.is_file():
        return {
            "status": "pending",
            "message": "Full benchmark results have not been generated yet.",
            "planned_dictionary_sizes": [1000, 10000, 50000, 100000, 500000],
            "queries_per_size_min": 100,
            "repetitions": 5,
            "command": "python benchmarks/run_benchmark.py --dictionary <path-to-real-dictionary.csv>",
            "results": [],
        }

    try:
        with summary_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to read benchmark summary file: {exc}",
        ) from exc

    return data
