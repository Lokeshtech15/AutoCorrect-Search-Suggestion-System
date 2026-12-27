import { useEffect, useRef, useState } from "react";

const DEBOUNCE_MS = 200;

export default function SearchSection({
  query,
  onQueryChange,
  fetchSuggestions,
  onSelectSuggestion,
  onSearchSubmit,
  onClearSearch,
}) {
  const [suggestions, setSuggestions] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const [isOpen, setIsOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);

  const wrapperRef = useRef(null);
  const requestIdRef = useRef(0);
  const skipNextFetchRef = useRef(false);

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

  useEffect(() => {
    if (skipNextFetchRef.current) {
      skipNextFetchRef.current = false;
      return;
    }

    const trimmed = query.trim();
    if (!trimmed) {
      setSuggestions([]);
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
        const data = await fetchSuggestions(trimmed);
        if (currentRequestId !== requestIdRef.current) return;
        setSuggestions((data.suggestions || []).slice(0, 5));
        setIsOpen(true);
        setActiveIndex(-1);
      } catch (err) {
        if (currentRequestId !== requestIdRef.current) return;
        setSuggestions([]);
        setIsOpen(false);
        setError(
          err instanceof Error
            ? `Search suggestions unavailable: ${err.message}`
            : "Search suggestions unavailable."
        );
      } finally {
        if (currentRequestId === requestIdRef.current) {
          setIsLoading(false);
        }
      }
    }, DEBOUNCE_MS);

    return () => clearTimeout(timer);
  }, [query, fetchSuggestions]);

  function applySuggestion(word) {
    skipNextFetchRef.current = true;
    onQueryChange(word);
    setIsOpen(false);
    setActiveIndex(-1);
    onSelectSuggestion(word);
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
      applySuggestion(suggestions[activeIndex].word);
    } else if (event.key === "Escape") {
      event.preventDefault();
      setIsOpen(false);
      setActiveIndex(-1);
    }
  }

  function handleSubmit(event) {
    event.preventDefault();
    const trimmed = query.trim();
    setIsOpen(false);
    setActiveIndex(-1);
    onSearchSubmit(trimmed);
  }

  function handleClear() {
    skipNextFetchRef.current = true;
    onQueryChange("");
    setSuggestions([]);
    setError("");
    setIsOpen(false);
    setActiveIndex(-1);
    onClearSearch();
  }

  return (
    <div className="header-search-wrap" ref={wrapperRef}>
      <form className="search-form" onSubmit={handleSubmit} role="search">
        <span className="search-icon" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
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
          placeholder="Search phones, laptops, headphones..."
          aria-label="Search products"
          aria-autocomplete="list"
          aria-expanded={isOpen}
          aria-controls="search-suggestions-list"
          autoComplete="off"
          spellCheck="false"
        />

        {isLoading && <span className="search-spinner" aria-label="Loading" />}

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
          id="search-suggestions-list"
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
                  applySuggestion(item.word);
                }}
                onMouseEnter={() => setActiveIndex(index)}
              >
                <div className="suggestion-main">
                  <span className="suggestion-search-icon" aria-hidden="true">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none">
                      <circle
                        cx="11"
                        cy="11"
                        r="7"
                        stroke="currentColor"
                        strokeWidth="2"
                      />
                      <path
                        d="M20 20L16.5 16.5"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                      />
                    </svg>
                  </span>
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
            <li className="suggestions-note">
              No matching suggestions for “{query.trim()}”.
            </li>
          )}
        </ul>
      )}

      {error && (
        <div className="search-error-note" role="status">
          {error}
        </div>
      )}
    </div>
  );
}
