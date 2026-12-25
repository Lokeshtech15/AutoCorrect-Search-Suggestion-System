"""Benchmark runner for AutoCorrect Naive vs. Optimized Levenshtein DP.

Full benchmark protocol (default):
    python benchmarks/run_benchmark.py --dictionary <path-to-real-dictionary.csv>

Dictionary sizes: 1,000, 10,000, 50,000, 100,000, 500,000
Queries per size: >= 100 (insertion, deletion, and substitution misspellings)
Repetitions: 5

Smoke test (uses the small sample dictionary without claiming full sizes):
    python benchmarks/run_benchmark.py --smoke
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import statistics
import sys
import tracemalloc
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

DEFAULT_SIZES = [1000, 10000, 50000, 100000, 500000]
ALPHABET = "abcdefghijklmnopqrstuvwxyz"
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


def generate_queries(
    entries: list[DictionaryEntry], num_queries: int, seed: int
) -> list[tuple[str, str, str]]:
    """Return list of (query, expected_target_word, mutation_kind)."""
    eligible = [entry.word for entry in entries if len(entry.word) >= 3]
    if not eligible:
        eligible = [entry.word for entry in entries]

    rng = random.Random(seed)
    mutation_kinds = ["insertion", "deletion", "substitution"]
    queries: list[tuple[str, str, str]] = []

    for idx in range(num_queries):
        target = eligible[rng.randrange(len(eligible))]
        kind = mutation_kinds[idx % len(mutation_kinds)]
        misspelled = mutate_word(target, kind, rng)
        if misspelled == target:
            misspelled = mutate_word(target, "substitution", rng)
            kind = "substitution"
        queries.append((misspelled, target, kind))

    return queries


def measure_mode(
    engine: SuggestionEngine,
    queries: list[tuple[str, str, str]],
    mode: str,
    threshold: int,
    repetitions: int,
    limit: int = 5,
) -> tuple[dict, list[list[dict]]]:
    """Run all repetitions for one mode and return aggregated metrics + last results."""
    rep_latencies: list[float] = []
    rep_dp_calls: list[float] = []
    rep_dp_cells: list[float] = []
    rep_eliminated: list[float] = []
    rep_peaks_bytes: list[int] = []
    rep_precision_at_5: list[float] = []
    last_suggestion_lists: list[list[dict]] = []

    # Warm-up (unmeasured)
    for query, _, _ in queries[: min(5, len(queries))]:
        engine.correct_typos(query, mode=mode, threshold=threshold, limit=limit)

    for _ in range(repetitions):
        total_latency = 0.0
        total_dp_calls = 0
        total_dp_cells = 0
        total_eliminated = 0
        hits_at_5 = 0
        peak_bytes_rep = 0
        suggestion_lists: list[list[dict]] = []

        for query, target, _ in queries:
            tracemalloc.start()
            result = engine.correct_typos(
                query, mode=mode, threshold=threshold, limit=limit
            )
            _, peak_bytes = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            metrics = result["metrics"]
            total_latency += metrics["latency_ms"]
            total_dp_calls += metrics["dp_calls"]
            total_dp_cells += metrics["dp_cells"]
            total_eliminated += metrics["candidates_eliminated"]
            if peak_bytes > peak_bytes_rep:
                peak_bytes_rep = peak_bytes

            returned_words = [item["word"] for item in result["suggestions"]]
            if target in returned_words:
                hits_at_5 += 1
            suggestion_lists.append(result["suggestions"])

        q_count = len(queries)
        rep_latencies.append(total_latency / q_count)
        rep_dp_calls.append(total_dp_calls / q_count)
        rep_dp_cells.append(total_dp_cells / q_count)
        rep_eliminated.append(total_eliminated / q_count)
        rep_peaks_bytes.append(peak_bytes_rep)
        rep_precision_at_5.append(hits_at_5 / q_count)
        last_suggestion_lists = suggestion_lists

    dict_size = engine.size
    avg_eliminated = statistics.mean(rep_eliminated)
    summary = {
        "dictionary_size": dict_size,
        "algorithm": "Naive DP" if mode == "naive" else "Optimized DP",
        "mode": mode,
        "queries": len(queries),
        "repetitions": repetitions,
        "threshold": threshold,
        "avg_latency_ms": round(statistics.mean(rep_latencies), 4),
        "latency_std_ms": round(statistics.pstdev(rep_latencies), 4),
        "avg_dp_calls": round(statistics.mean(rep_dp_calls), 2),
        "avg_dp_cells": round(statistics.mean(rep_dp_cells), 2),
        "avg_candidates_eliminated": round(avg_eliminated, 2),
        "eliminated_pct": round((avg_eliminated / dict_size) * 100, 2) if dict_size else 0.0,
        "peak_aux_memory_kb": round(max(rep_peaks_bytes) / 1024, 2),
        "precision_at_5": round(statistics.mean(rep_precision_at_5), 4),
    }
    return summary, last_suggestion_lists


def write_svg_line_chart(
    output_path: Path,
    title: str,
    y_label: str,
    sizes: list[int],
    naive_values: list[float],
    opt_values: list[float],
) -> None:
    """Write a clean standalone SVG comparison chart with zero external dependencies."""
    width, height = 760, 420
    pad_left, pad_right, pad_top, pad_bottom = 92, 40, 62, 68
    plot_w = width - pad_left - pad_right
    plot_h = height - pad_top - pad_bottom

    max_val = max(max(naive_values, default=1), max(opt_values, default=1), 1e-6) * 1.12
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
        f'<text x="{width / 2:.0f}" y="30" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="16" font-weight="700" fill="#1c1730">{title}</text>',
    ]

    # Grid lines and Y labels
    for step in range(5):
        frac = step / 4
        y = pad_top + plot_h - frac * plot_h
        val = frac * max_val
        label = f"{val:,.0f}" if max_val >= 100 else f"{val:.2f}"
        lines.append(f'<line x1="{pad_left}" y1="{y:.1f}" x2="{width - pad_right}" y2="{y:.1f}" stroke="#ece7f7" stroke-width="1"/>')
        lines.append(f'<text x="{pad_left - 10}" y="{y + 4:.1f}" text-anchor="end" font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#5c5473">{label}</text>')

    # Axes
    lines.append(f'<line x1="{pad_left}" y1="{pad_top}" x2="{pad_left}" y2="{pad_top + plot_h}" stroke="#b8a9dd" stroke-width="1.5"/>')
    lines.append(f'<line x1="{pad_left}" y1="{pad_top + plot_h}" x2="{width - pad_right}" y2="{pad_top + plot_h}" stroke="#b8a9dd" stroke-width="1.5"/>')

    # X labels
    for i, size in enumerate(sizes):
        x = x_pos(i)
        lines.append(f'<text x="{x:.1f}" y="{pad_top + plot_h + 22}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#5c5473">{size:,}</text>')

    lines.append(f'<text x="{pad_left + plot_w / 2:.0f}" y="{height - 16}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12" font-weight="600" fill="#1c1730">Dictionary Size (words)</text>')
    lines.append(f'<text x="20" y="{pad_top + plot_h / 2:.0f}" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif" font-size="12" font-weight="600" fill="#1c1730" transform="rotate(-90 20 {pad_top + plot_h / 2:.0f})">{y_label}</text>')

    # Data series
    if n_points > 1:
        lines.append(f'<polyline fill="none" stroke="#9ca3af" stroke-width="2.5" points="{polyline(naive_values)}"/>')
        lines.append(f'<polyline fill="none" stroke="#6d28d9" stroke-width="2.5" points="{polyline(opt_values)}"/>')

    for i, (nv, ov) in enumerate(zip(naive_values, opt_values)):
        x = x_pos(i)
        lines.append(f'<circle cx="{x:.1f}" cy="{y_pos(nv):.1f}" r="5" fill="#9ca3af"/>')
        lines.append(f'<circle cx="{x:.1f}" cy="{y_pos(ov):.1f}" r="5" fill="#6d28d9"/>')

    # Legend
    lx, ly = width - pad_right - 220, 44
    lines.append(f'<circle cx="{lx}" cy="{ly}" r="5" fill="#9ca3af"/><text x="{lx + 12}" y="{ly + 4}" font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#374151">Naive DP</text>')
    lines.append(f'<circle cx="{lx + 96}" cy="{ly}" r="5" fill="#6d28d9"/><text x="{lx + 108}" y="{ly + 4}" font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#374151">Optimized DP</text>')
    lines.append("</svg>")

    output_path.write_text("\n".join(lines), encoding="utf-8")


def generate_graphs(results: list[dict], prefix: str = "") -> list[str]:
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

        for filename, title, y_label, n_vals, o_vals in [
            (
                f"{stem}latency_vs_dictionary_size.png",
                "Average Query Latency vs. Dictionary Size",
                "Average Latency (ms)",
                naive_latency,
                opt_latency,
            ),
            (
                f"{stem}dp_calculations_vs_dictionary_size.png",
                "DP Calculations (Cells) vs. Dictionary Size",
                "Average DP Recurrence Cells / Query",
                naive_cells,
                opt_cells,
            ),
        ]:
            out_path = GRAPHS_DIR / filename
            plt.figure(figsize=(8, 4.8))
            plt.plot(sizes, n_vals, marker="o", color="#9ca3af", label="Naive DP")
            plt.plot(sizes, o_vals, marker="o", color="#6d28d9", label="Optimized DP")
            plt.title(title)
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
                "Average Latency (ms)",
                naive_latency,
                opt_latency,
            ),
            (
                f"{stem}dp_calculations_vs_dictionary_size.svg",
                "DP Calculations (Cells) vs. Dictionary Size",
                "Average DP Recurrence Cells / Query",
                naive_cells,
                opt_cells,
            ),
        ]:
            out_path = GRAPHS_DIR / filename
            write_svg_line_chart(out_path, title, y_label, sizes, n_vals, o_vals)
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark Naive vs Optimized Levenshtein DP.")
    parser.add_argument(
        "--dictionary",
        type=Path,
        default=DEFAULT_DICTIONARY_PATH,
        help="Path to a real word,frequency CSV dictionary.",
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
        help="Number of misspelling queries per dictionary size.",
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
    parser.add_argument("--seed", type=int, default=42, help="Random seed for query generation.")
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="Run a quick smoke test on the small sample dictionary (writes separate smoke_test_* files).",
    )
    args = parser.parse_args()

    entries = load_dictionary(args.dictionary)
    # Sort descending by frequency so subsets keep the most common words
    entries.sort(key=lambda e: (-e.frequency, e.word))

    if args.smoke:
        target_sizes = [len(entries)]
        num_queries = min(args.queries, 25)
        reps = min(args.reps, 2)
        prefix = "smoke_test"
        dataset_kind = "smoke_test"
        status = "smoke_test"
    else:
        if args.queries < 100:
            raise SystemExit("Full benchmark requires at least 100 queries per size (--queries >= 100).")
        max_requested = max(args.sizes)
        if len(entries) < max_requested:
            raise SystemExit(
                f"Dictionary '{args.dictionary}' contains only {len(entries):,} real words, "
                f"but size {max_requested:,} was requested. Provide a real word-frequency CSV "
                f"with at least {max_requested:,} entries (no fake words will be generated)."
            )
        target_sizes = args.sizes
        num_queries = args.queries
        reps = args.reps
        prefix = ""
        dataset_kind = "full"
        status = "complete"

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    all_results: list[dict] = []

    for size in target_sizes:
        subset = entries[:size]
        engine = SuggestionEngine(subset)
        queries = generate_queries(subset, num_queries, seed=args.seed + size)

        print(f"Benchmarking size={size:,}, queries={len(queries)}, reps={reps}, T={args.threshold}...")
        naive_summary, naive_lists = measure_mode(
            engine, queries, mode="naive", threshold=args.threshold, repetitions=reps
        )
        opt_summary, opt_lists = measure_mode(
            engine, queries, mode="optimized", threshold=args.threshold, repetitions=reps
        )

        if naive_lists != opt_lists:
            raise RuntimeError(
                f"Consistency check failed at size {size}: Naive and Optimized returned different results!"
            )

        all_results.extend([naive_summary, opt_summary])
        print(
            f"  Naive:     {naive_summary['avg_latency_ms']:.3f} ms | "
            f"cells={naive_summary['avg_dp_cells']:,.0f} | P@5={naive_summary['precision_at_5']:.3f}"
        )
        print(
            f"  Optimized: {opt_summary['avg_latency_ms']:.3f} ms | "
            f"cells={opt_summary['avg_dp_cells']:,.0f} | "
            f"elim={opt_summary['eliminated_pct']:.1f}% | P@5={opt_summary['precision_at_5']:.3f}"
        )

    csv_name = f"{prefix}_results.csv" if prefix else "benchmark_results.csv"
    json_name = f"{prefix}_summary.json" if prefix else "summary.json"
    csv_path = RESULTS_DIR / csv_name
    json_path = RESULTS_DIR / json_name

    write_csv(csv_path, all_results)
    graph_paths = generate_graphs(all_results, prefix=prefix)

    payload = {
        "status": status,
        "dataset_kind": dataset_kind,
        "dictionary_file": args.dictionary.name,
        "dictionary_total_words": len(entries),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "threshold": args.threshold,
        "queries_per_size": num_queries,
        "repetitions": reps,
        "precision_at_5_definition": "hit_rate_at_5 (intended target word appears in top 5 suggestions)",
        "consistency_verified": True,
        "graphs": graph_paths,
        "results": all_results,
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print(f"\nSaved CSV:    {csv_path.relative_to(REPO_ROOT)}")
    print(f"Saved JSON:   {json_path.relative_to(REPO_ROOT)}")
    print(f"Saved graphs: {', '.join(graph_paths)}")


if __name__ == "__main__":
    main()
