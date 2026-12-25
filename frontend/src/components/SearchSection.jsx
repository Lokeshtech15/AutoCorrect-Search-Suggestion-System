import { useEffect, useRef, useState } from "react";

const SAMPLE_QUERIES = ["ama", "amazom", "algoritm", "pytohn", "recat", "serach"];
const DEBOUNCE_MS = 200;

export default function SearchSection({
  query,
  onQueryChange,
  mode,
  onModeChange,
  fetchSuggestions,
  onSearchSubmit,
}) {
  const [suggestions, setSuggestions] = useState([]);
  const [metrics, setMetrics] = useState(null);
  const [dictionarySize, setDictionarySize] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const [isOpen, setIsOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const [submittedQuery, setSubmittedQuery] = useState("");

  const wrapperRef = useRef(null);
  const requestIdRef = useRef(0);
  const skipNextFetchRef = useRef(false);

  // Close suggestion dropdown when clicking outside
  useEffect(() => {
    function handleOutsideClick(event) {
      if (wrapperRef.current && !wrapperRef.current.contains(event.target)) {
        setIsOpen(false);
        setActiveIndex(-1);
      }
    }
    document.addEventListener("mousedown", handleOutsideClick);
    return () => document.removeEventListener("mousedown", handleOutsideClick);
  }, []);

  // Debounced live suggestion lookup (~200 ms)
  useEffect(() => {
    if (skipNextFetchRef.current) {
      skipNextFetchRef.current = false;
      return;
    }

    const trimmed = query.trim();
    if (!trimmed) {
      setSuggestions([]);
      setMetrics(null);
      setError("");
      setIsLoading(false);
      setIsOpen(false);
      setActiveIndex(-1);
      return;
    }

    const currentRequestId = ++requestIdRef.current;
    const timer = setTimeout(async () => {
      setIsLoading(true);
      setError("");
      try {
        const data = await fetchSuggestions(trimmed, mode);
        if (currentRequestId !== requestIdRef.current) return;

        setSuggestions(data.suggestions || []);
        setMetrics(data.metrics || null);
        setDictionarySize(data.dictionary_size ?? null);
        setIsOpen(true);
        setActiveIndex(-1);
      } catch (err) {
        if (currentRequestId !== requestIdRef.current) return;
        setSuggestions([]);
        setMetrics(null);
        setIsOpen(false);
        setError(
          err instanceof Error
            ? err.message
            : "Unable to reach the AutoCorrect API."
        );
      } finally {
        if (currentRequestId === requestIdRef.current) {
          setIsLoading(false);
        }
      }
    }, DEBOUNCE_MS);

    return () => clearTimeout(timer);
  }, [query, mode, fetchSuggestions]);

  function selectSuggestion(word) {
    skipNextFetchRef.current = true;
    onQueryChange(word);
    setSubmittedQuery(word);
    setIsOpen(false);
    setActiveIndex(-1);
    onSearchSubmit?.(word);
  }

  function handleKeyDown(event) {
    if (!isOpen || suggestions.length === 0) {
      if (event.key === "Escape") {
        setIsOpen(false);
      }
      return;
    }

    if (event.key === "ArrowDown") {
      event.preventDefault();
      setActiveIndex((prev) => (prev + 1) % suggestions.length);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActiveIndex((prev) =>
        prev <= 0 ? suggestions.length - 1 : prev - 1
      );
    } else if (event.key === "Enter" && activeIndex >= 0) {
      event.preventDefault();
      selectSuggestion(suggestions[activeIndex].word);
    } else if (event.key === "Escape") {
      event.preventDefault();
      setIsOpen(false);
      setActiveIndex(-1);
    }
  }

  function handleSubmit(event) {
    event.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;
    setSubmittedQuery(trimmed);
    setIsOpen(false);
    setActiveIndex(-1);
    onSearchSubmit?.(trimmed);
  }

  function handleClear() {
    onQueryChange("");
    setSuggestions([]);
    setMetrics(null);
    setError("");
    setSubmittedQuery("");
    setIsOpen(false);
    setActiveIndex(-1);
  }

  return (
    <section id="search" className="hero-section">
      <div className="container">
        <div className="hero-header">
          <div className="hero-badge">Levenshtein DP • Real-Time Suggestions</div>
          <h1>Search smarter as you type</h1>
          <p>
            Type a partial or misspelled word to see instant suggestions powered
            by prefix matching and dynamic programming.
          </p>
        </div>

        <div className="search-container" ref={wrapperRef}>
          <form className="search-form" onSubmit={handleSubmit} role="search">
            <span className="search-icon" aria-hidden="true">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
                <circle
                  cx="11"
                  cy="11"
                  r="7"
                  stroke="currentColor"
                  strokeWidth="2.2"
                />
                <path
                  d="M20 20L16.5 16.5"
                  stroke="currentColor"
                  strokeWidth="2.2"
                  strokeLinecap="round"
                />
              </svg>
            </span>

            <input
              type="text"
              className="search-input"
              value={query}
              onChange={(event) => onQueryChange(event.target.value)}
              onFocus={() => {
                if (query.trim() && suggestions.length > 0) {
                  setIsOpen(true);
                }
              }}
              onKeyDown={handleKeyDown}
              placeholder="Try typing 'ama' or 'amazom'..."
              aria-label="Search words"
              aria-autocomplete="list"
              aria-expanded={isOpen}
              aria-controls="suggestions-list"
              autoComplete="off"
              spellCheck="false"
            />

            {isLoading && <span className="spinner" aria-label="Loading" />}

            {query && !isLoading && (
              <button
                type="button"
                className="clear-btn"
                onClick={handleClear}
                aria-label="Clear search"
              >
                ×
              </button>
            )}

            <button type="submit" className="search-submit-btn">
              Search
            </button>
          </form>

          {isOpen && query.trim() && !error && (
            <ul
              id="suggestions-list"
              className="suggestions-dropdown"
              role="listbox"
              aria-label="Search suggestions"
            >
              {suggestions.length > 0 ? (
                suggestions.map((item, index) => (
                  <li
                    key={`${item.type}-${item.word}`}
                    role="option"
                    aria-selected={index === activeIndex}
                    className={`suggestion-item${
                      index === activeIndex ? " active" : ""
                    }`}
                    onMouseDown={(event) => {
                      event.preventDefault();
                      selectSuggestion(item.word);
                    }}
                    onMouseEnter={() => setActiveIndex(index)}
                  >
                    <div className="suggestion-main">
                      <span className="suggestion-word">{item.word}</span>
                      <span className={`type-badge ${item.type}`}>
                        {item.type}
                      </span>
                    </div>
                    <div className="suggestion-meta">
                      {item.edit_distance !== null &&
                        item.edit_distance !== undefined && (
                          <span className="distance-tag">
                            d = {item.edit_distance}
                          </span>
                        )}
                      <span>{item.frequency.toLocaleString()}</span>
                    </div>
                  </li>
                ))
              ) : (
                <li className="suggestions-empty">
                  No matches found within edit distance threshold 2.
                </li>
              )}
            </ul>
          )}

          {error && (
            <div className="error-banner" role="alert">
              <span>{error}</span>
            </div>
          )}

          <div className="search-controls">
            <div className="mode-toggle" role="group" aria-label="DP algorithm mode">
              <button
                type="button"
                className={`mode-btn${mode === "optimized" ? " active" : ""}`}
                onClick={() => onModeChange("optimized")}
              >
                Optimized DP
              </button>
              <button
                type="button"
                className={`mode-btn${mode === "naive" ? " active" : ""}`}
                onClick={() => onModeChange("naive")}
              >
                Naive DP
              </button>
            </div>

            <div className="sample-queries">
              <span>Try:</span>
              {SAMPLE_QUERIES.map((sample) => (
                <button
                  key={sample}
                  type="button"
                  className="sample-chip"
                  onClick={() => onQueryChange(sample)}
                >
                  {sample}
                </button>
              ))}
            </div>
          </div>

          {submittedQuery && (
            <div className="submitted-notice">
              <span>
                Selected query: <strong>{submittedQuery}</strong>
              </span>
              <span>Threshold T = 2 • Top 5 suggestions</span>
            </div>
          )}

          {metrics && (
            <div className="live-metrics" aria-label="Latest query metrics">
              <div className="metric-chip">
                <span className="metric-chip-label">Latency</span>
                <span className="metric-chip-value">
                  {metrics.latency_ms.toFixed(2)} ms
                </span>
              </div>
              <div className="metric-chip">
                <span className="metric-chip-label">DP Calls</span>
                <span className="metric-chip-value">
                  {metrics.dp_calls.toLocaleString()}
                </span>
              </div>
              <div className="metric-chip">
                <span className="metric-chip-label">DP Cells</span>
                <span className="metric-chip-value">
                  {metrics.dp_cells.toLocaleString()}
                </span>
              </div>
              <div className="metric-chip">
                <span className="metric-chip-label">Eliminated</span>
                <span className="metric-chip-value">
                  {metrics.candidates_eliminated.toLocaleString()}
                </span>
              </div>
              <div className="metric-chip">
                <span className="metric-chip-label">Dictionary</span>
                <span className="metric-chip-value">
                  {dictionarySize !== null
                    ? dictionarySize.toLocaleString()
                    : "—"}
                </span>
              </div>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
