"""Benchmark runner for AutoCorrect Naive vs. Optimized Levenshtein DP.

Full benchmark protocol (default):
    python benchmarks/run_benchmark.py --dictionary <path-to-real-dictionary.csv>

Dictionary sizes: 1,000, 10,000 (final benchmark scope; larger sizes optional via --sizes)
Queries per size: >= 100 misspelling queries (insertion, deletion, substitution)
                  plus verified no-match queries (no valid correction within T)
Repetitions: 5

Methodology highlights:
- Timing pass runs WITHOUT tracemalloc so allocation hooks do not skew latency.
- Peak auxiliary memory is measured in a separate tracemalloc pass.
- Identical dictionary subsets and query lists are used for Naive and Optimized DP.
- Output suggestion lists are strictly checked for exact equivalence.

Smoke test (uses the small sample dictionary without claiming full sizes):
    python benchmarks/run_benchmark.py --smoke
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import random
import statistics
import sys
import time
import tracemalloc
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from dictionary import (  # noqa: E402
    DEFAULT_DICTIONARY_PATH,
    DictionaryEntry,
    SuggestionEngine,
    load_dictionary,
)

DEFAULT_SIZES = [1000, 10000]
ALPHABET = "abcdefghijklmnopqrstuvwxyz"
RARE_CONSONANTS = "qzjxkvbwfp"
RESULTS_DIR = REPO_ROOT / "benchmarks" / "results"
GRAPHS_DIR = REPO_ROOT / "benchmarks" / "graphs"


def mutate_word(word: str, kind: str, rng: random.Random) -> str:
    """Create a single-edit misspelling (insertion, deletion, or substitution)."""
    if not word:
        return word

    if kind == "insertion":
        pos = rng.randrange(len(word) + 1)
        ch = rng.choice(ALPHABET)
        return word[:pos] + ch + word[pos:]

    if kind == "deletion" and len(word) >= 2:
        pos = rng.randrange(len(word))
        return word[:pos] + word[pos + 1 :]

    # Substitution (also used as fallback if word length is 1)
    pos = rng.randrange(len(word))
    original = word[pos]
    choices = [c for c in ALPHABET if c != original]
    return word[:pos] + rng.choice(choices) + word[pos + 1 :]


def generate_no_match_queries(
    engine: SuggestionEngine,
    count: int,
    threshold: int,
    seed: int,
) -> list[tuple[str, str | None, str]]:
    """Generate synthetic out-of-vocabulary strings verified to have 0 matches <= T."""
    rng = random.Random(seed + 99991)
    lengths = [6, 7, 8, 9, 10, 11, 12, 14, 16, 18]
    results: list[tuple[str, str | None, str]] = []
    seen: set[str] = set()
    attempts = 0
    max_attempts = max(count * 50, 500)

    while len(results) < count and attempts < max_attempts:
        attempts += 1
        length = lengths[len(results) % len(lengths)]
        candidate = "".join(rng.choice(RARE_CONSONANTS) for _ in range(length))
        if candidate in seen:
            continue
        check = engine.correct_typos(candidate, mode="optimized", threshold=threshold, limit=1)
        if not check["suggestions"]:
            seen.add(candidate)
            results.append((candidate, None, "no_match"))

    if len(results) < count:
        raise RuntimeError(
            f"Could only verify {len(results)}/{count} no-match queries after {attempts} attempts."
        )
    return results


def generate_queries(
    engine: SuggestionEngine,
    entries: list[DictionaryEntry],
    num_misspellings: int,
    num_no_match: int,
    threshold: int,
    seed: int,
) -> list[tuple[str, str | None, str]]:
    """Return list of (query, expected_target_word_or_None, mutation_kind)."""
    eligible = [entry.word for entry in entries if len(entry.word) >= 4]
    if len(eligible) < 50:
        eligible = [entry.word for entry in entries if len(entry.word) >= 3] or [
            entry.word for entry in entries
        ]

    rng = random.Random(seed)
    mutation_kinds = ["insertion", "deletion", "substitution"]
    queries: list[tuple[str, str | None, str]] = []

    for idx in range(num_misspellings):
        target = eligible[rng.randrange(len(eligible))]
        kind = mutation_kinds[idx % len(mutation_kinds)]
        misspelled = mutate_word(target, kind, rng)
        if misspelled == target:
            misspelled = mutate_word(target, "substitution", rng)
            kind = "substitution"
        queries.append((misspelled, target, kind))

    if num_no_match > 0:
        queries.extend(
            generate_no_match_queries(engine, num_no_match, threshold=threshold, seed=seed)
        )

    return queries


def select_memory_sample(
    queries: list[tuple[str, str | None, str]], max_samples: int = 12
) -> list[tuple[str, str | None, str]]:
    """Select a deterministic stratified subset across query types for tracemalloc."""
    if len(queries) <= max_samples:
        return queries

    by_kind: dict[str, list[tuple[str, str | None, str]]] = {}
    for q in queries:
        by_kind.setdefault(q[2], []).append(q)

    selected: list[tuple[str, str | None, str]] = []
    idx = 0
    while len(selected) < max_samples:
        added = False
        for kind in ("insertion", "deletion", "substitution", "no_match"):
            group = by_kind.get(kind, [])
            if idx < len(group):
                selected.append(group[idx])
                added = True
                if len(selected) >= max_samples:
                    break
        if not added:
            break
        idx += 1
    return selected


def measure_mode(
    engine: SuggestionEngine,
    queries: list[tuple[str, str | None, str]],
    mode: str,
    threshold: int,
    repetitions: int,
    limit: int = 5,
    max_memory_queries: int = 12,
) -> tuple[dict, list[dict], list[list[dict]]]:
    """Run timing repetitions without tracemalloc, then measure peak memory separately."""
    rep_latencies: list[float] = []
    rep_dp_calls: list[float] = []
    rep_dp_cells: list[float] = []
    rep_eliminated: list[float] = []
    rep_precision_at_5: list[float] = []
    rep_no_match_rejected: list[float] = []
    raw_reps: list[dict] = []
    last_suggestion_lists: list[list[dict]] = []

    misspelling_count = sum(1 for _, target, _ in queries if target is not None)
    no_match_count = sum(1 for _, target, _ in queries if target is None)
    dict_size = engine.size
    algo_name = "Naive DP" if mode == "naive" else "Optimized DP"

    # Warm-up (unmeasured)
    for query, _, _ in queries[: min(3, len(queries))]:
        engine.correct_typos(query, mode=mode, threshold=threshold, limit=limit)

    # 1. Clean timing & accuracy repetitions (NO tracemalloc overhead)
    for rep in range(1, repetitions + 1):
        rep_start = time.perf_counter()
        total_latency = 0.0
        total_dp_calls = 0
        total_dp_cells = 0
        total_eliminated = 0
        hits_at_5 = 0
        no_match_rejected = 0
        suggestion_lists: list[list[dict]] = []

        for query, target, _ in queries:
            result = engine.correct_typos(
                query, mode=mode, threshold=threshold, limit=limit
            )
            metrics = result["metrics"]
            total_latency += metrics["latency_ms"]
            total_dp_calls += metrics["dp_calls"]
            total_dp_cells += metrics["dp_cells"]
            total_eliminated += metrics["candidates_eliminated"]

            returned_words = [item["word"] for item in result["suggestions"]]
            if target is not None:
                if target in returned_words:
                    hits_at_5 += 1
            else:
                if not returned_words:
                    no_match_rejected += 1
            suggestion_lists.append(result["suggestions"])

        q_count = len(queries)
        avg_lat = total_latency / q_count
        avg_calls = total_dp_calls / q_count
        avg_cells = total_dp_cells / q_count
        avg_elim = total_eliminated / q_count
        p_at_5 = (hits_at_5 / misspelling_count) if misspelling_count else 0.0
        nm_rate = (no_match_rejected / no_match_count) if no_match_count else 1.0
        wall_s = time.perf_counter() - rep_start

        rep_latencies.append(avg_lat)
        rep_dp_calls.append(avg_calls)
        rep_dp_cells.append(avg_cells)
        rep_eliminated.append(avg_elim)
        rep_precision_at_5.append(p_at_5)
        rep_no_match_rejected.append(nm_rate)
        last_suggestion_lists = suggestion_lists

        raw_reps.append(
            {
                "dictionary_size": dict_size,
                "algorithm": algo_name,
                "mode": mode,
                "repetition": rep,
                "queries": q_count,
                "misspelling_queries": misspelling_count,
                "no_match_queries": no_match_count,
                "avg_latency_ms": round(avg_lat, 4),
                "total_wall_seconds": round(wall_s, 3),
                "avg_dp_calls": round(avg_calls, 2),
                "avg_dp_cells": round(avg_cells, 2),
                "avg_candidates_eliminated": round(avg_elim, 2),
                "eliminated_pct": round((avg_elim / dict_size) * 100, 2) if dict_size else 0.0,
                "precision_at_5": round(p_at_5, 4),
                "no_match_empty_rate": round(nm_rate, 4),
            }
        )
        print(
            f"    [{algo_name} rep {rep}/{repetitions}] "
            f"avg={avg_lat:.2f} ms | wall={wall_s:.2f}s | "
            f"cells={avg_cells:,.0f} | elim={(avg_elim / dict_size) * 100:.1f}% | P@5={p_at_5:.3f}",
            flush=True,
        )

    # 2. Separate tracemalloc peak auxiliary memory pass
    memory_sample = select_memory_sample(queries, max_samples=max_memory_queries)
    peak_bytes_max = 0
    for query, _, _ in memory_sample:
        tracemalloc.start()
        engine.correct_typos(query, mode=mode, threshold=threshold, limit=limit)
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        if peak_bytes > peak_bytes_max:
            peak_bytes_max = peak_bytes

    avg_eliminated = statistics.mean(rep_eliminated)
    summary = {
        "dictionary_size": dict_size,
        "algorithm": algo_name,
        "mode": mode,
        "queries": len(queries),
        "misspelling_queries": misspelling_count,
        "no_match_queries": no_match_count,
        "repetitions": repetitions,
        "threshold": threshold,
        "avg_latency_ms": round(statistics.mean(rep_latencies), 4),
        "latency_std_ms": round(statistics.pstdev(rep_latencies), 4),
        "min_latency_ms": round(min(rep_latencies), 4),
        "max_latency_ms": round(max(rep_latencies), 4),
        "avg_dp_calls": round(statistics.mean(rep_dp_calls), 2),
        "avg_dp_cells": round(statistics.mean(rep_dp_cells), 2),
        "avg_candidates_eliminated": round(avg_eliminated, 2),
        "eliminated_pct": round((avg_eliminated / dict_size) * 100, 2) if dict_size else 0.0,
        "peak_aux_memory_kb": round(peak_bytes_max / 1024, 2),
        "memory_queries_sampled": len(memory_sample),
        "precision_at_5": round(statistics.mean(rep_precision_at_5), 4),
        "no_match_empty_rate": round(statistics.mean(rep_no_match_rejected), 4),
    }
    return summary, raw_reps, last_suggestion_lists


def _format_tick(val: float) -> str:
    if val >= 1_000_000:
        return f"{val / 1_000_000:.1f}M"
    if val >= 10_000:
        return f"{val / 1_000:.0f}K"
    if val >= 100:
        return f"{val:,.0f}"
    if val >= 10:
        return f"{val:.1f}"
    return f"{val:.2f}"


def write_svg_line_chart(
    output_path: Path,
    title: str,
    subtitle: str,
    y_label: str,
    sizes: list[int],
    naive_values: list[float],
    opt_values: list[float],
) -> None:
    """Write a clean standalone SVG comparison chart with zero external dependencies."""
    width, height = 820, 460
    pad_left, pad_right, pad_top, pad_bottom = 96, 48, 76, 72
    plot_w = width - pad_left - pad_right
    plot_h = height - pad_top - pad_bottom

    max_val = max(max(naive_values, default=1), max(opt_values, default=1), 1e-6) * 1.15
    n_points = len(sizes)

    def x_pos(index: int) -> float:
        if n_points == 1:
            return pad_left + plot_w / 2
        return pad_left + (index / (n_points - 1)) * plot_w

    def y_pos(val: float) -> float:
        return pad_top + plot_h - (val / max_val) * plot_h

    def polyline(vals: list[float]) -> str:
        return " ".join(f"{x_pos(i):.1f},{y_pos(v):.1f}" for i, v in enumerate(vals))

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{width / 2:.0f}" y="28" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="16" font-weight="700" fill="#181a2a">{title}</text>',
        f'<text x="{width / 2:.0f}" y="47" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="11.5" fill="#6b7280">{subtitle}</text>',
    ]

    # Grid lines and Y labels
    for step in range(5):
        frac = step / 4
        y = pad_top + plot_h - frac * plot_h
        val = frac * max_val
        lines.append(
            f'<line x1="{pad_left}" y1="{y:.1f}" x2="{width - pad_right}" y2="{y:.1f}" stroke="#ece7f7" stroke-width="1"/>'
        )
        lines.append(
            f'<text x="{pad_left - 12}" y="{y + 4:.1f}" text-anchor="end" font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#535870">{_format_tick(val)}</text>'
        )

    # Axes
    lines.append(
        f'<line x1="{pad_left}" y1="{pad_top}" x2="{pad_left}" y2="{pad_top + plot_h}" stroke="#b8a9dd" stroke-width="1.5"/>'
    )
    lines.append(
        f'<line x1="{pad_left}" y1="{pad_top + plot_h}" x2="{width - pad_right}" y2="{pad_top + plot_h}" stroke="#b8a9dd" stroke-width="1.5"/>'
    )

    # X labels (evenly spaced categories for clear readability from 1K to 500K)
    for i, size in enumerate(sizes):
        x = x_pos(i)
        lines.append(
            f'<line x1="{x:.1f}" y1="{pad_top + plot_h}" x2="{x:.1f}" y2="{pad_top + plot_h + 5}" stroke="#b8a9dd" stroke-width="1.2"/>'
        )
        lines.append(
            f'<text x="{x:.1f}" y="{pad_top + plot_h + 22}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="11.5" font-weight="600" fill="#535870">{size:,}</text>'
        )

    lines.append(
        f'<text x="{pad_left + plot_w / 2:.0f}" y="{height - 16}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12" font-weight="600" fill="#181a2a">Dictionary Size (words, categorical spacing)</text>'
    )
    lines.append(
        f'<text x="22" y="{pad_top + plot_h / 2:.0f}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12" font-weight="600" fill="#181a2a" transform="rotate(-90 22 {pad_top + plot_h / 2:.0f})">{y_label}</text>'
    )

    # Data series
    if n_points > 1:
        lines.append(
            f'<polyline fill="none" stroke="#64748b" stroke-width="2.6" points="{polyline(naive_values)}"/>'
        )
        lines.append(
            f'<polyline fill="none" stroke="#6d28d9" stroke-width="2.6" points="{polyline(opt_values)}"/>'
        )

    for i, (nv, ov) in enumerate(zip(naive_values, opt_values)):
        x = x_pos(i)
        ny = y_pos(nv)
        oy = y_pos(ov)
        lines.append(f'<circle cx="{x:.1f}" cy="{ny:.1f}" r="5" fill="#64748b"/>')
        lines.append(f'<circle cx="{x:.1f}" cy="{oy:.1f}" r="5" fill="#6d28d9"/>')
        # Value labels (avoid overlap)
        n_label_y = ny - 10
        o_label_y = oy + 18 if abs(ny - oy) < 24 else oy - 10
        lines.append(
            f'<text x="{x:.1f}" y="{n_label_y:.1f}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="10" fill="#475569">{_format_tick(nv)}</text>'
        )
        lines.append(
            f'<text x="{x:.1f}" y="{o_label_y:.1f}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="10" font-weight="600" fill="#5b21b6">{_format_tick(ov)}</text>'
        )

    # Legend
    lx, ly = pad_left + 12, pad_top - 14
    lines.append(
        f'<circle cx="{lx}" cy="{ly}" r="5" fill="#64748b"/><text x="{lx + 11}" y="{ly + 4}" font-family="Segoe UI, Arial, sans-serif" font-size="11.5" font-weight="600" fill="#334155">Naive DP (full matrix)</text>'
    )
    lines.append(
        f'<circle cx="{lx + 168}" cy="{ly}" r="5" fill="#6d28d9"/><text x="{lx + 179}" y="{ly + 4}" font-family="Segoe UI, Arial, sans-serif" font-size="11.5" font-weight="600" fill="#5b21b6">Optimized DP (length filter + rolling rows)</text>'
    )
    lines.append("</svg>")

    output_path.write_text("\n".join(lines), encoding="utf-8")


def generate_graphs(results: list[dict], subtitle: str, prefix: str = "") -> list[str]:
    """Generate latency and DP-calculation comparison graphs.

    Uses matplotlib (PNG) when available; falls back to standalone SVG charts.
    """
    GRAPHS_DIR.mkdir(parents=True, exist_ok=True)
    sizes = sorted({row["dictionary_size"] for row in results})
    naive_map = {r["dictionary_size"]: r for r in results if r["mode"] == "naive"}
    opt_map = {r["dictionary_size"]: r for r in results if r["mode"] == "optimized"}

    naive_latency = [naive_map[s]["avg_latency_ms"] for s in sizes]
    opt_latency = [opt_map[s]["avg_latency_ms"] for s in sizes]
    naive_cells = [naive_map[s]["avg_dp_cells"] for s in sizes]
    opt_cells = [opt_map[s]["avg_dp_cells"] for s in sizes]

    stem = f"{prefix}_" if prefix else ""
    generated: list[str] = []

    try:
        import matplotlib.pyplot as plt  # type: ignore

        x_positions = list(range(len(sizes)))
        x_labels = [f"{s:,}" for s in sizes]
        for filename, title, y_label, n_vals, o_vals in [
            (
                f"{stem}latency_vs_dictionary_size.png",
                "Average Query Latency vs. Dictionary Size",
                "Average Latency (ms / query)",
                naive_latency,
                opt_latency,
            ),
            (
                f"{stem}dp_calculations_vs_dictionary_size.png",
                "DP Calculations (Recurrence Cells) vs. Dictionary Size",
                "Average DP Recurrence Cells / Query",
                naive_cells,
                opt_cells,
            ),
        ]:
            out_path = GRAPHS_DIR / filename
            plt.figure(figsize=(8.6, 5.0))
            plt.plot(x_positions, n_vals, marker="o", linewidth=2.2, color="#64748b", label="Naive DP (full matrix)")
            plt.plot(x_positions, o_vals, marker="o", linewidth=2.2, color="#6d28d9", label="Optimized DP (filter + rolling rows)")
            plt.xticks(x_positions, x_labels)
            plt.title(f"{title}\n{subtitle}", fontsize=11)
            plt.xlabel("Dictionary Size (words)")
            plt.ylabel(y_label)
            plt.grid(True, linestyle="--", alpha=0.4)
            plt.legend()
            plt.tight_layout()
            plt.savefig(out_path, dpi=150)
            plt.close()
            generated.append(str(out_path.relative_to(REPO_ROOT)))
    except ImportError:
        for filename, title, y_label, n_vals, o_vals in [
            (
                f"{stem}latency_vs_dictionary_size.svg",
                "Average Query Latency vs. Dictionary Size",
                "Average Latency (ms / query)",
                naive_latency,
                opt_latency,
            ),
            (
                f"{stem}dp_calculations_vs_dictionary_size.svg",
                "DP Calculations (Recurrence Cells) vs. Dictionary Size",
                "Average DP Recurrence Cells / Query",
                naive_cells,
                opt_cells,
            ),
        ]:
            out_path = GRAPHS_DIR / filename
            write_svg_line_chart(out_path, title, subtitle, y_label, sizes, n_vals, o_vals)
            generated.append(str(out_path.relative_to(REPO_ROOT)))

    return generated


def write_csv(path: Path, rows: Iterable[dict]) -> None:
    rows = list(rows)
    if not rows:
        return
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def get_environment_info() -> dict:
    return {
        "python_version": platform.python_version(),
        "os": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark Naive vs Optimized Levenshtein DP.")
    parser.add_argument(
        "--dictionary",
        type=Path,
        default=DEFAULT_DICTIONARY_PATH,
        help="Path to a real word,frequency CSV dictionary.",
    )
    parser.add_argument(
        "--dictionary-source",
        type=str,
        default="",
        help="Optional attribution note for the dictionary source.",
    )
    parser.add_argument(
        "--sizes",
        type=int,
        nargs="+",
        default=DEFAULT_SIZES,
        help="Dictionary sizes to evaluate.",
    )
    parser.add_argument(
        "--queries",
        type=int,
        default=100,
        help="Number of misspelling queries (insertion/deletion/substitution) per size.",
    )
    parser.add_argument(
        "--no-match",
        type=int,
        default=20,
        help="Number of verified no-valid-correction queries per size.",
    )
    parser.add_argument(
        "--reps",
        type=int,
        default=5,
        help="Number of repetitions per size and algorithm.",
    )
    parser.add_argument(
        "--threshold",
        type=int,
        default=2,
        help="Maximum Levenshtein edit distance threshold T.",
    )
    parser.add_argument(
        "--memory-sample",
        type=int,
        default=12,
        help="Number of stratified queries measured in the separate tracemalloc pass.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Random seed for query generation.")
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="Run a quick smoke test on the small sample dictionary (writes separate smoke_test_* files).",
    )
    parser.add_argument(
        "--prefix",
        type=str,
        default="",
        help="Optional filename prefix for output artifacts.",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Preserve previously completed dictionary sizes in the existing summary JSON/CSV.",
    )
    args = parser.parse_args()

    entries = load_dictionary(args.dictionary)
    # Verify uniqueness & positive frequencies strictly
    unique_words = {e.word for e in entries}
    if len(unique_words) != len(entries):
        raise SystemExit("Loaded dictionary contains duplicate words.")
    if any(e.frequency <= 0 for e in entries):
        raise SystemExit("Loaded dictionary contains non-positive frequencies.")

    # Sort descending by frequency so subsets keep the most common words
    entries.sort(key=lambda e: (-e.frequency, e.word))

    if args.smoke:
        target_sizes = [min(len(entries), max(args.sizes)) if args.sizes != DEFAULT_SIZES else len(entries)]
        num_misspellings = min(args.queries, 24)
        num_no_match = min(args.no_match, 6)
        reps = min(args.reps, 2)
        prefix = args.prefix or "smoke_test"
        dataset_kind = "smoke_test"
        status = "smoke_test"
    else:
        if args.queries < 100:
            raise SystemExit("Full benchmark requires at least 100 misspelling queries per size (--queries >= 100).")
        max_requested = max(args.sizes)
        if len(entries) < max_requested:
            raise SystemExit(
                f"Dictionary '{args.dictionary}' contains only {len(entries):,} unique real words, "
                f"but size {max_requested:,} was requested. Provide a genuine word-frequency CSV "
                f"with at least {max_requested:,} unique entries (no fake/duplicate words will be generated)."
            )
        target_sizes = args.sizes
        num_misspellings = args.queries
        num_no_match = args.no_match
        reps = args.reps
        prefix = args.prefix
        dataset_kind = "full" if set(DEFAULT_SIZES).issubset(set(target_sizes)) else "partial"
        status = "complete" if dataset_kind == "full" else "partial"

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    csv_name = f"{prefix}_results.csv" if prefix else "benchmark_results.csv"
    raw_csv_name = f"{prefix}_raw_repetitions.csv" if prefix else "benchmark_raw_repetitions.csv"
    json_name = f"{prefix}_summary.json" if prefix else "summary.json"
    csv_path = RESULTS_DIR / csv_name
    raw_csv_path = RESULTS_DIR / raw_csv_name
    json_path = RESULTS_DIR / json_name

    env_info = get_environment_info()
    source_note = args.dictionary_source or args.dictionary.name
    all_results: list[dict] = []
    all_raw_reps: list[dict] = []
    query_breakdown_by_size: dict[str, dict] = {}
    completed_sizes: set[int] = set()

    if args.resume and json_path.is_file():
        existing = json.loads(json_path.read_text(encoding="utf-8"))
        all_results = list(existing.get("results", []))
        query_breakdown_by_size = dict(existing.get("query_breakdown_by_size", {}))
        counts_by_size = Counter(row["dictionary_size"] for row in all_results)
        completed_sizes = {sz for sz, cnt in counts_by_size.items() if cnt == 2}
        if raw_csv_path.is_file():
            with raw_csv_path.open("r", encoding="utf-8", newline="") as rf:
                all_raw_reps = list(csv.DictReader(rf))
        print(f"Resuming: found completed sizes {sorted(completed_sizes)}", flush=True)

    print(
        f"Loaded {len(entries):,} unique words from {args.dictionary.name} | "
        f"sizes={target_sizes} | misspellings={num_misspellings} + no_match={num_no_match} | "
        f"reps={reps} | T={args.threshold}",
        flush=True,
    )

    for size in target_sizes:
        if size in completed_sizes:
            print(f"\nSkipping size={size:,} (already completed in {json_path.name})", flush=True)
            continue
        subset = entries[:size]
        engine = SuggestionEngine(subset)
        queries = generate_queries(
            engine,
            subset,
            num_misspellings=num_misspellings,
            num_no_match=num_no_match,
            threshold=args.threshold,
            seed=args.seed + size,
        )
        breakdown = dict(Counter(kind for _, _, kind in queries))
        query_breakdown_by_size[str(size)] = breakdown

        print(f"\nBenchmarking size={size:,} | queries={len(queries)} {breakdown} | reps={reps} | T={args.threshold}...", flush=True)

        naive_summary, naive_raw, naive_lists = measure_mode(
            engine,
            queries,
            mode="naive",
            threshold=args.threshold,
            repetitions=reps,
            max_memory_queries=args.memory_sample,
        )
        opt_summary, opt_raw, opt_lists = measure_mode(
            engine,
            queries,
            mode="optimized",
            threshold=args.threshold,
            repetitions=reps,
            max_memory_queries=args.memory_sample,
        )

        if naive_lists != opt_lists:
            raise RuntimeError(
                f"Consistency check failed at size {size}: Naive and Optimized returned different results!"
            )

        all_results.extend([naive_summary, opt_summary])
        all_results.sort(key=lambda r: (r["dictionary_size"], 0 if r["mode"] == "naive" else 1))
        all_raw_reps.extend(naive_raw + opt_raw)
        completed_sizes.add(size)
        is_full_complete = set(DEFAULT_SIZES).issubset(completed_sizes)
        dataset_kind = "smoke_test" if args.smoke else ("full" if is_full_complete else "partial")
        status = "smoke_test" if args.smoke else ("complete" if is_full_complete else "partial")

        # Incremental save after every size so progress is preserved
        write_csv(csv_path, all_results)
        write_csv(raw_csv_path, all_raw_reps)
        subtitle = (
            f"{num_misspellings} misspellings + {num_no_match} no-match queries/size | "
            f"{reps} reps | T={args.threshold} | {source_note}"
        )
        graph_paths = generate_graphs(all_results, subtitle=subtitle, prefix=prefix)
        payload = {
            "status": status if all(s in completed_sizes for s in target_sizes) else "in_progress",
            "dataset_kind": dataset_kind,
            "dictionary_file": args.dictionary.name,
            "dictionary_source": source_note,
            "dictionary_total_words": len(entries),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "environment": env_info,
            "threshold": args.threshold,
            "queries_per_size": num_misspellings + num_no_match,
            "misspelling_queries_per_size": num_misspellings,
            "no_match_queries_per_size": num_no_match,
            "query_breakdown_by_size": query_breakdown_by_size,
            "repetitions": reps,
            "timing_methodology": "perf_counter_ns without tracemalloc active; warm-up of 3 queries excluded",
            "memory_methodology": "separate tracemalloc pass on stratified query sample (peak bytes)",
            "precision_at_5_definition": "hit_rate_at_5 over misspelling queries (intended target word appears in top 5)",
            "consistency_verified": True,
            "graphs": graph_paths,
            "results": all_results,
        }
        json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

        print(
            f"  --> VERIFIED IDENTICAL | Naive={naive_summary['avg_latency_ms']:.2f} ms "
            f"(mem={naive_summary['peak_aux_memory_kb']:.2f} KB) | "
            f"Opt={opt_summary['avg_latency_ms']:.2f} ms "
            f"(mem={opt_summary['peak_aux_memory_kb']:.2f} KB, elim={opt_summary['eliminated_pct']:.1f}%) | "
            f"P@5={opt_summary['precision_at_5']:.3f} | no_match_empty={opt_summary['no_match_empty_rate']:.3f}",
            flush=True,
        )

    print(f"\nSaved CSV:     {csv_path.relative_to(REPO_ROOT)}")
    print(f"Saved Raw CSV: {raw_csv_path.relative_to(REPO_ROOT)}")
    print(f"Saved JSON:    {json_path.relative_to(REPO_ROOT)}")
    print(f"Saved graphs:  {', '.join(graph_paths)}")


if __name__ == "__main__":
    main()
