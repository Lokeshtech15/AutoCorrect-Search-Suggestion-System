import { useCallback, useEffect, useState } from "react";
import "./App.css";
import {
  compareAlgorithms,
  fetchBenchmarks,
  fetchHealth,
  fetchSuggestions,
} from "./api/autocorrectApi.js";
import HowItWorks from "./components/HowItWorks.jsx";
import PerformanceSection from "./components/PerformanceSection.jsx";
import SearchSection from "./components/SearchSection.jsx";

export default function App() {
  const [query, setQuery] = useState("");
  const [mode, setMode] = useState("optimized");
  const [apiStatus, setApiStatus] = useState("checking");
  const [dictionarySize, setDictionarySize] = useState(null);
  const [benchmarkData, setBenchmarkData] = useState(null);
  const [benchmarkError, setBenchmarkError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadInitialStatus() {
      try {
        const health = await fetchHealth();
        if (!active) return;
        setApiStatus("online");
        setDictionarySize(health.dictionary_size ?? null);
      } catch {
        if (!active) return;
        setApiStatus("offline");
      }

      try {
        const benchmarks = await fetchBenchmarks();
        if (!active) return;
        setBenchmarkData(benchmarks);
      } catch (err) {
        if (!active) return;
        setBenchmarkError(
          err instanceof Error
            ? `Could not load benchmark status: ${err.message}`
            : "Could not load benchmark status."
        );
      }
    }

    loadInitialStatus();
    return () => {
      active = false;
    };
  }, []);

  const handleFetchSuggestions = useCallback(
    (searchQuery, searchMode) => fetchSuggestions(searchQuery, searchMode, 2, 5),
    []
  );

  const handleCompare = useCallback(
    (searchQuery) => compareAlgorithms(searchQuery, 2, 5),
    []
  );

  const statusLabel =
    apiStatus === "online"
      ? dictionarySize !== null
        ? `API Online • ${dictionarySize.toLocaleString()} words`
        : "API Online"
      : apiStatus === "offline"
      ? "API Offline"
      : "Checking API...";

  return (
    <div className="app-shell">
      <header className="navbar">
        <div className="container navbar-inner">
          <a href="#search" className="brand">
            <span className="brand-icon" aria-hidden="true">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
                <circle
                  cx="11"
                  cy="11"
                  r="6.5"
                  stroke="currentColor"
                  strokeWidth="2.3"
                />
                <path
                  d="M19.5 19.5L16 16"
                  stroke="currentColor"
                  strokeWidth="2.3"
                  strokeLinecap="round"
                />
              </svg>
            </span>
            <span>AutoCorrect</span>
          </a>

          <nav className="nav-links" aria-label="Main navigation">
            <a href="#search">Search</a>
            <a href="#how-it-works">How It Works</a>
            <a href="#performance">Performance</a>
          </nav>

          <span className={`status-pill ${apiStatus}`}>
            <span className="status-dot" aria-hidden="true" />
            {statusLabel}
          </span>
        </div>
      </header>

      <main>
        <SearchSection
          query={query}
          onQueryChange={setQuery}
          mode={mode}
          onModeChange={setMode}
          fetchSuggestions={handleFetchSuggestions}
        />
        <HowItWorks />
        <PerformanceSection
          defaultQuery={query || "amazom"}
          compareAlgorithms={handleCompare}
          benchmarkData={benchmarkData}
          benchmarkError={benchmarkError}
        />
      </main>

      <footer className="footer">
        <div className="container footer-inner">
          <span>
            AutoCorrect – Real-Time Search Suggestion and Spelling Correction
            System
          </span>
          <span>React + CSS • Python + FastAPI</span>
        </div>
      </footer>
    </div>
  );
}
