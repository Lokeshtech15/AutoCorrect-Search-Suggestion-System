"""Dictionary loader and suggestion engine for AutoCorrect.

Uses the existing Levenshtein DP functions from ``algorithms.py`` for typo
correction and ordinary Python ``startswith()`` for lightweight prefix matching.
"""

from __future__ import annotations

import csv
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from algorithms import (
    levenshtein_distance_naive,
    levenshtein_distance_optimized,
    passes_length_filter,
)

AlgorithmMode = Literal["naive", "optimized"]

DEFAULT_THRESHOLD = 2
DEFAULT_LIMIT = 5
DEFAULT_DICTIONARY_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "dictionary" / "dictionary_10000.csv"
)


@dataclass(frozen=True)
class DictionaryEntry:
    word: str
    frequency: int


def normalize_text(text: str) -> str:
    """Normalize input words consistently for matching and filtering."""
    return text.lower().strip()


def load_dictionary(csv_path: str | Path = DEFAULT_DICTIONARY_PATH) -> list[DictionaryEntry]:
    """Load unique (word, frequency) pairs from a CSV file.

    Expected columns: ``word,frequency`` (header optional only if not matched).
    If duplicate words appear, the highest frequency is retained.
    """
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(f"Dictionary file not found: {path}")

    entries_by_word: dict[str, int] = {}

    with path.open("r", encoding="utf-8", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        if not reader.fieldnames or "word" not in reader.fieldnames or "frequency" not in reader.fieldnames:
            raise ValueError("Dictionary CSV must contain 'word' and 'frequency' columns.")

        for row in reader:
            raw_word = row.get("word")
            raw_frequency = row.get("frequency")
            if raw_word is None or raw_frequency is None:
                continue

            word = normalize_text(raw_word)
            if not word:
                continue

            try:
                frequency = int(float(raw_frequency.strip()))
            except ValueError:
                continue

            if frequency <= 0:
                continue

            previous = entries_by_word.get(word)
            if previous is None or frequency > previous:
                entries_by_word[word] = frequency

    return [
        DictionaryEntry(word=word, frequency=frequency)
        for word, frequency in entries_by_word.items()
    ]


class SuggestionEngine:
    """Provides prefix suggestions and DP-based typo corrections."""

    def __init__(
        self,
        entries: list[DictionaryEntry],
        extra_terms: list[DictionaryEntry] | None = None,
    ) -> None:
        self.entries = list(entries)
        self.extra_terms = list(extra_terms) if extra_terms else []
        self._search_entries = self.entries + self.extra_terms

    @property
    def size(self) -> int:
        """Size of the primary word-frequency dictionary."""
        return len(self.entries)

    @property
    def extra_terms_count(self) -> int:
        return len(self.extra_terms)

    def prefix_suggestions(self, query: str, limit: int = DEFAULT_LIMIT) -> list[dict]:
        """Return lightweight prefix matches using Python ``startswith()``."""
        normalized = normalize_text(query)
        if not normalized or limit <= 0:
            return []

        matches = [
            entry for entry in self._search_entries if entry.word.startswith(normalized)
        ]
        matches.sort(key=lambda entry: (-entry.frequency, entry.word))

        return [
            {
                "word": entry.word,
                "edit_distance": 0 if entry.word == normalized else None,
                "frequency": entry.frequency,
                "type": "prefix",
            }
            for entry in matches[:limit]
        ]

    def correct_typos(
        self,
        query: str,
        mode: AlgorithmMode = "optimized",
        threshold: int = DEFAULT_THRESHOLD,
        limit: int = DEFAULT_LIMIT,
    ) -> dict:
        """Find spelling corrections using Naive or Optimized Levenshtein DP.

        Ranking order:
          1. Edit distance ascending
          2. Word frequency descending
          3. Word ascending (deterministic tie-breaker)
        """
        if mode not in ("naive", "optimized"):
            raise ValueError("mode must be 'naive' or 'optimized'.")
        if threshold < 0:
            raise ValueError("threshold must be non-negative.")

        normalized = normalize_text(query)
        if not normalized or limit <= 0:
            return {
                "suggestions": [],
                "metrics": {
                    "latency_ms": 0.0,
                    "candidates_evaluated": 0,
                    "candidates_eliminated": 0,
                    "dp_calls": 0,
                    "dp_cells": 0,
                },
            }

        start_ns = time.perf_counter_ns()

        candidates_evaluated = 0
        candidates_eliminated = 0
        dp_cells = 0
        matches: list[tuple[int, int, str]] = []
        query_len = len(normalized)

        for entry in self._search_entries:
            word = entry.word

            if mode == "optimized":
                if not passes_length_filter(normalized, word, threshold):
                    candidates_eliminated += 1
                    continue
                distance = levenshtein_distance_optimized(normalized, word)
            else:
                distance = levenshtein_distance_naive(normalized, word)

            candidates_evaluated += 1
            dp_cells += query_len * len(word)

            if distance <= threshold:
                matches.append((distance, -entry.frequency, word))

        matches.sort()
        elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000

        suggestions = [
            {
                "word": word,
                "edit_distance": distance,
                "frequency": -neg_freq,
                "type": "correction",
            }
            for distance, neg_freq, word in matches[:limit]
        ]

        return {
            "suggestions": suggestions,
            "metrics": {
                "latency_ms": round(elapsed_ms, 4),
                "candidates_evaluated": candidates_evaluated,
                "candidates_eliminated": candidates_eliminated,
                "dp_calls": candidates_evaluated,
                "dp_cells": dp_cells,
            },
        }

    def suggest(
        self,
        query: str,
        mode: AlgorithmMode = "optimized",
        threshold: int = DEFAULT_THRESHOLD,
        limit: int = DEFAULT_LIMIT,
    ) -> dict:
        """Return combined suggestions for the interactive search bar.

        - Incomplete words with prefix matches surface ``startswith()`` matches
          ranked by frequency descending.
        - Remaining slots (or misspelled words with no prefix matches) are
          filled using Levenshtein DP corrections ranked by edit distance
          ascending, then word frequency descending.
        """
        if mode not in ("naive", "optimized"):
            raise ValueError("mode must be 'naive' or 'optimized'.")
        if threshold < 0:
            raise ValueError("threshold must be non-negative.")

        normalized = normalize_text(query)
        if not normalized or limit <= 0:
            return {
                "query": query,
                "mode": mode,
                "threshold": threshold,
                "dictionary_size": self.size,
                "suggestions": [],
                "metrics": {
                    "latency_ms": 0.0,
                    "candidates_evaluated": 0,
                    "candidates_eliminated": 0,
                    "dp_calls": 0,
                    "dp_cells": 0,
                },
            }

        prefix_results = self.prefix_suggestions(normalized, limit=limit)
        correction_result = self.correct_typos(
            normalized,
            mode=mode,
            threshold=threshold,
            limit=limit + len(prefix_results),
        )

        seen_words = {item["word"] for item in prefix_results}
        combined = list(prefix_results)

        if len(combined) < limit:
            for item in correction_result["suggestions"]:
                if item["word"] not in seen_words:
                    combined.append(item)
                    seen_words.add(item["word"])
                    if len(combined) >= limit:
                        break

        return {
            "query": query,
            "mode": mode,
            "threshold": threshold,
            "dictionary_size": self.size,
            "suggestions": combined[:limit],
            "metrics": correction_result["metrics"],
        }
