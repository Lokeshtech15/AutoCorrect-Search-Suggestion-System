import { useState } from "react";

export default function PerformanceSection({
  defaultQuery,
  compareAlgorithms,
  benchmarkData,
  benchmarkError,
}) {
  const [compareInput, setCompareInput] = useState(defaultQuery || "iphnoe");
  const [comparison, setComparison] = useState(null);
  const [isComparing, setIsComparing] = useState(false);
  const [compareError, setCompareError] = useState("");

  async function handleCompare(event) {
    event.preventDefault();
    const trimmed = compareInput.trim();
    if (!trimmed) return;

    setIsComparing(true);
    setCompareError("");
    try {
      const result = await compareAlgorithms(trimmed);
      setComparison(result);
    } catch (err) {
      setComparison(null);
      setCompareError(
        err instanceof Error
          ? err.message
          : "Unable to compare algorithms right now."
      );
    } finally {
      setIsComparing(false);
    }
  }

  const sameResults =
    comparison &&
    JSON.stringify(comparison.naive.suggestions) ===
      JSON.stringify(comparison.optimized.suggestions);

  const cellsSaved =
    comparison && comparison.naive.metrics.dp_cells > 0
      ? Math.round(
          ((comparison.naive.metrics.dp_cells -
            comparison.optimized.metrics.dp_cells) /
            comparison.naive.metrics.dp_cells) *
            100
        )
      : 0;

  const hasBenchmarkResults =
    benchmarkData &&
    Array.isArray(benchmarkData.results) &&
    benchmarkData.results.length > 0;

  return (
    <section id="performance" className="info-section alt">
      <div className="container">
        <div className="section-heading">
          <h2>Algorithm Performance</h2>
          <p>
            Compare Naive DP (full matrix) against Optimized DP (length
            filtering + rolling rows) using live queries and real benchmark
            status.
          </p>
        </div>

        <div className="comparison-panel">
          <div className="comparison-toolbar">
            <div>
              <h3>Live Naive vs. Optimized comparison</h3>
              <p>
                Executes both DP implementations on the exact same query (T = 2).
              </p>
            </div>
            <form className="compare-controls" onSubmit={handleCompare}>
              <input
                type="text"
                className="compare-input"
                value={compareInput}
                onChange={(event) => setCompareInput(event.target.value)}
                placeholder="e.g. iphnoe"
                aria-label="Query to compare"
              />
              <button
                type="submit"
                className="secondary-btn"
                disabled={isComparing || !compareInput.trim()}
              >
                {isComparing ? "Comparing..." : "Compare"}
              </button>
            </form>
          </div>

          {compareError && (
            <div className="inline-error" role="alert">
              {compareError}
            </div>
          )}

          {comparison ? (
            <>
              <div className="comparison-grid">
                <div className="algo-card">
                  <div className="algo-card-header">
                    <h4>Naive Levenshtein DP</h4>
                    <span className="algo-tag">Full Matrix</span>
                  </div>
                  <div className="algo-stat-list">
                    <div className="algo-stat">
                      <span>Latency</span>
                      <strong>
                        {comparison.naive.metrics.latency_ms.toFixed(2)} ms
                      </strong>
                    </div>
                    <div className="algo-stat">
                      <span>DP Calls</span>
                      <strong>
                        {comparison.naive.metrics.dp_calls.toLocaleString()}
                      </strong>
                    </div>
                    <div className="algo-stat">
                      <span>DP Cells</span>
                      <strong>
                        {comparison.naive.metrics.dp_cells.toLocaleString()}
                      </strong>
                    </div>
                    <div className="algo-stat">
                      <span>Eliminated</span>
                      <strong>
                        {comparison.naive.metrics.candidates_eliminated.toLocaleString()}
                      </strong>
                    </div>
                  </div>
                </div>

                <div className="algo-card optimized">
                  <div className="algo-card-header">
                    <h4>Optimized Levenshtein DP</h4>
                    <span className="algo-tag">Filter + Rolling Rows</span>
                  </div>
                  <div className="algo-stat-list">
                    <div className="algo-stat">
                      <span>Latency</span>
                      <strong>
                        {comparison.optimized.metrics.latency_ms.toFixed(2)} ms
                      </strong>
                    </div>
                    <div className="algo-stat">
                      <span>DP Calls</span>
                      <strong>
                        {comparison.optimized.metrics.dp_calls.toLocaleString()}
                      </strong>
                    </div>
                    <div className="algo-stat">
                      <span>DP Cells</span>
                      <strong>
                        {comparison.optimized.metrics.dp_cells.toLocaleString()}
                      </strong>
                    </div>
                    <div className="algo-stat">
                      <span>Eliminated</span>
                      <strong>
                        {comparison.optimized.metrics.candidates_eliminated.toLocaleString()}
                      </strong>
                    </div>
                  </div>
                </div>
              </div>

              <div className="comparison-note">
                <span>
                  DP recurrence cells reduced by <strong>{cellsSaved}%</strong>{" "}
                  for <code>{comparison.optimized.query}</code> (dictionary:{" "}
                  {comparison.optimized.dictionary_size.toLocaleString()} words).
                </span>
                {sameResults && (
                  <span className="match-badge">
                    Identical suggestions verified
                  </span>
                )}
              </div>
            </>
          ) : (
            <p
              style={{
                margin: 0,
                fontSize: "0.88rem",
                color: "var(--text-muted)",
              }}
            >
              Try comparing <code>iphnoe</code>, <code>headphnes</code>, or{" "}
              <code>samsng</code> to inspect live DP cell reduction.
            </p>
          )}
        </div>

        <div className="comparison-panel" style={{ marginBottom: 0 }}>
          <div className="comparison-toolbar">
            <div>
              <h3>Benchmark suite status</h3>
              <p>
                Planned dictionary sizes: 1,000, 10,000, 50,000, 100,000, and
                500,000 words (100+ queries, 5 repetitions).
              </p>
            </div>
          </div>

          {benchmarkError ? (
            <div className="inline-error" role="alert">
              {benchmarkError}
            </div>
          ) : hasBenchmarkResults ? (
            <div className="table-wrap">
              <table className="benchmark-table">
                <thead>
                  <tr>
                    <th>Dictionary Size</th>
                    <th>Algorithm</th>
                    <th>Avg Latency (ms)</th>
                    <th>Avg DP Cells</th>
                    <th>Eliminated (%)</th>
                    <th>Peak Aux Memory (KB)</th>
                    <th>Precision@5</th>
                  </tr>
                </thead>
                <tbody>
                  {benchmarkData.results.map((row) => (
                    <tr key={`${row.dictionary_size}-${row.algorithm}`}>
                      <td>{row.dictionary_size.toLocaleString()}</td>
                      <td>{row.algorithm}</td>
                      <td>{row.avg_latency_ms}</td>
                      <td>{row.avg_dp_cells.toLocaleString()}</td>
                      <td>{row.eliminated_pct}%</td>
                      <td>{row.peak_aux_memory_kb}</td>
                      <td>{row.precision_at_5}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="pending-card">
              <h4>Full benchmark results pending</h4>
              <p>
                No benchmark measurements are fabricated or displayed as final
                until the full suite is executed on a real large dictionary:
              </p>
              <pre>
                {benchmarkData?.command ||
                  "python benchmarks/run_benchmark.py --dictionary <path-to-real-dictionary.csv>"}
              </pre>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
