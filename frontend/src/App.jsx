import { useCallback, useEffect, useState } from "react";
import "./App.css";
import {
  compareAlgorithms,
  fetchBenchmarks,
  fetchHealth,
  fetchProducts,
  fetchSuggestions,
} from "./api/autocorrectApi.js";
import HowItWorks from "./components/HowItWorks.jsx";
import PerformanceSection from "./components/PerformanceSection.jsx";
import SearchSection from "./components/SearchSection.jsx";

const CATEGORIES = [
  "All",
  "Smartphones",
  "Laptops",
  "Headphones",
  "Smart Watches",
  "Accessories",
  "Home & Kitchen",
];

const QUICK_SEARCH_TERMS = ["ama", "iphnoe", "headphnes", "samsng"];

const HERO_PREVIEW_ITEMS = [
  { name: "Smartphones", image: "/images/p01.svg" },
  { name: "Laptops", image: "/images/p05.svg" },
  { name: "Headphones", image: "/images/p09.svg" },
  { name: "Smart Watches", image: "/images/p13.svg" },
];

function formatInr(amount) {
  return `₹${Number(amount).toLocaleString("en-IN")}`;
}

export default function App() {
  const [searchInput, setSearchInput] = useState("");
  const [appliedQuery, setAppliedQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("All");
  const [sortOrder, setSortOrder] = useState("featured");

  const [products, setProducts] = useState([]);
  const [isLoadingProducts, setIsLoadingProducts] = useState(true);
  const [productsError, setProductsError] = useState("");

  const [apiStatus, setApiStatus] = useState("checking");
  const [dictionarySize, setDictionarySize] = useState(null);
  const [benchmarkData, setBenchmarkData] = useState(null);
  const [benchmarkError, setBenchmarkError] = useState("");

  const [cartItems, setCartItems] = useState([]);
  const [isCartOpen, setIsCartOpen] = useState(false);
  const [recentlyAddedId, setRecentlyAddedId] = useState(null);

  // Initial health & benchmark status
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

  // Load products whenever appliedQuery, category, or sort changes
  useEffect(() => {
    let active = true;

    async function loadProducts() {
      setIsLoadingProducts(true);
      setProductsError("");
      try {
        const data = await fetchProducts(
          appliedQuery,
          selectedCategory,
          sortOrder
        );
        if (!active) return;
        setProducts(data.products || []);
      } catch (err) {
        if (!active) return;
        setProducts([]);
        setProductsError(
          err instanceof Error
            ? `Could not load products: ${err.message}`
            : "Could not load products."
        );
      } finally {
        if (active) setIsLoadingProducts(false);
      }
    }

    loadProducts();
    return () => {
      active = false;
    };
  }, [appliedQuery, selectedCategory, sortOrder]);

  const handleFetchSuggestions = useCallback(
    (query) => fetchSuggestions(query, "optimized", 2, 5),
    []
  );

  const handleCompare = useCallback(
    (query) => compareAlgorithms(query, 2, 5),
    []
  );

  function applySearchAndScroll(term) {
    setAppliedQuery(term);
    if (term) {
      setSelectedCategory("All");
    }
    const section = document.getElementById("products");
    if (section) {
      section.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  function handleClearAll() {
    setSearchInput("");
    setAppliedQuery("");
  }

  function handleAddToCart(product) {
    setCartItems((prev) => {
      const existing = prev.find((item) => item.product.id === product.id);
      if (existing) {
        return prev.map((item) =>
          item.product.id === product.id
            ? { ...item, quantity: item.quantity + 1 }
            : item
        );
      }
      return [...prev, { product, quantity: 1 }];
    });
    setRecentlyAddedId(product.id);
    setTimeout(() => {
      setRecentlyAddedId((current) =>
        current === product.id ? null : current
      );
    }, 900);
  }

  function updateQuantity(productId, delta) {
    setCartItems((prev) =>
      prev
        .map((item) =>
          item.product.id === productId
            ? { ...item, quantity: item.quantity + delta }
            : item
        )
        .filter((item) => item.quantity > 0)
    );
  }

  function removeFromCart(productId) {
    setCartItems((prev) =>
      prev.filter((item) => item.product.id !== productId)
    );
  }

  const cartCount = cartItems.reduce((sum, item) => sum + item.quantity, 0);
  const cartSubtotal = cartItems.reduce(
    (sum, item) => sum + item.product.price * item.quantity,
    0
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
      <header className="store-header">
        <div className="container">
          <div className="header-main">
            <a
              href="#top"
              className="brand-link"
              onClick={() => {
                setSelectedCategory("All");
                handleClearAll();
              }}
            >
              <span className="brand-mark" aria-hidden="true">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
                  <path
                    d="M6 8h12l-1 12H7L6 8Z"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinejoin="round"
                  />
                  <path
                    d="M9 8V6a3 3 0 0 1 6 0v2"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                  />
                </svg>
              </span>
              <span className="brand-text">
                <span className="brand-name">ShopSmart</span>
                <span className="brand-sub">Powered by AutoCorrect</span>
              </span>
            </a>

            <SearchSection
              query={searchInput}
              onQueryChange={setSearchInput}
              fetchSuggestions={handleFetchSuggestions}
              onSelectSuggestion={(word) => applySearchAndScroll(word)}
              onSearchSubmit={(word) => applySearchAndScroll(word)}
              onClearSearch={() => setAppliedQuery("")}
            />

            <div className="header-actions">
              <nav className="header-nav" aria-label="Main navigation">
                <a href="#products">Products</a>
                <a href="#how-it-works">AutoCorrect</a>
                <a href="#performance">Performance</a>
              </nav>

              <span className={`status-pill ${apiStatus}`}>
                <span className="status-dot" aria-hidden="true" />
                {statusLabel}
              </span>

              <button
                type="button"
                className="cart-btn"
                onClick={() => setIsCartOpen(true)}
                aria-label={`Open cart (${cartCount} items)`}
              >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
                  <path
                    d="M3 4h2l2.4 10.5a2 2 0 0 0 2 1.5h7.8a2 2 0 0 0 1.9-1.4L21 7H6"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                  <circle cx="10" cy="20" r="1.4" fill="currentColor" />
                  <circle cx="18" cy="20" r="1.4" fill="currentColor" />
                </svg>
                <span>Cart</span>
                <span className="cart-count">{cartCount}</span>
              </button>
            </div>
          </div>
        </div>

        <nav className="category-bar" aria-label="Product categories">
          <div className="container">
            <div className="category-list">
              {CATEGORIES.map((category) => (
                <button
                  key={category}
                  type="button"
                  className={`category-pill${
                    selectedCategory === category ? " active" : ""
                  }`}
                  onClick={() => setSelectedCategory(category)}
                >
                  {category}
                </button>
              ))}
            </div>
          </div>
        </nav>
      </header>

      <main id="top">
        <section className="hero-banner-wrap">
          <div className="container">
            <div className="hero-banner">
              <div>
                <span className="hero-eyebrow">
                  ShopSmart • Real-Time DP Search
                </span>
                <h1>Everything you need, all in one place.</h1>
                <p>
                  Find your favourite products with smarter search powered by
                  Levenshtein edit distance suggestions.
                </p>
                <div className="hero-actions">
                  <a href="#products" className="hero-cta">
                    Explore Products
                  </a>
                  <div className="hero-chips">
                    <span>Try in search:</span>
                    {QUICK_SEARCH_TERMS.map((term) => (
                      <button
                        key={term}
                        type="button"
                        className="hero-chip"
                        onClick={() => {
                          setSearchInput(term);
                          window.scrollTo({ top: 0, behavior: "smooth" });
                        }}
                      >
                        {term}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              <div className="hero-visual" aria-hidden="true">
                {HERO_PREVIEW_ITEMS.map((item) => (
                  <div key={item.name} className="hero-mini-card">
                    <img src={item.image} alt="" />
                    <span>{item.name}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>

        <section id="products" className="catalog-section">
          <div className="container">
            <div className="catalog-toolbar">
              <div>
                <div className="catalog-title-row">
                  <h2>
                    {selectedCategory === "All"
                      ? "Featured Products"
                      : selectedCategory}
                  </h2>
                  <span className="demo-badge">
                    Demo catalogue • Sample prices
                  </span>
                </div>
                <p className="catalog-subtitle">
                  {isLoadingProducts
                    ? "Loading products..."
                    : `${products.length} product${
                        products.length === 1 ? "" : "s"
                      } shown`}
                  {appliedQuery ? ` for “${appliedQuery}”` : ""}
                </p>
              </div>

              <div className="toolbar-controls">
                {appliedQuery && (
                  <span className="active-query-chip">
                    Search: {appliedQuery}
                    <button
                      type="button"
                      onClick={handleClearAll}
                      aria-label="Clear active search filter"
                    >
                      ×
                    </button>
                  </span>
                )}

                <select
                  className="sort-select"
                  value={sortOrder}
                  onChange={(event) => setSortOrder(event.target.value)}
                  aria-label="Sort products by price"
                >
                  <option value="featured">Sort: Featured</option>
                  <option value="price_asc">Price: Low to High</option>
                  <option value="price_desc">Price: High to Low</option>
                </select>
              </div>
            </div>

            {productsError && (
              <div className="inline-error" role="alert">
                {productsError}
              </div>
            )}

            {isLoadingProducts ? (
              <div className="empty-catalog">
                <p style={{ margin: 0 }}>Loading ShopSmart catalogue...</p>
              </div>
            ) : products.length > 0 ? (
              <div className="product-grid">
                {products.map((product) => (
                  <article key={product.id} className="product-card">
                    <div className="product-img-wrap">
                      <img
                        src={product.image_url}
                        alt={product.name}
                        loading="lazy"
                      />
                    </div>
                    <div className="product-body">
                      <span className="product-category">
                        {product.category}
                      </span>
                      <h3 className="product-name">{product.name}</h3>
                      <p className="product-desc">{product.description}</p>
                      <div className="product-footer">
                        <span className="product-price">
                          {formatInr(product.price)}
                        </span>
                        <button
                          type="button"
                          className={`add-cart-btn${
                            recentlyAddedId === product.id ? " added" : ""
                          }`}
                          onClick={() => handleAddToCart(product)}
                        >
                          {recentlyAddedId === product.id
                            ? "Added"
                            : "Add to Cart"}
                        </button>
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            ) : (
              <div className="empty-catalog">
                <h3>No matching products found</h3>
                <p>
                  Select a search suggestion from the AutoCorrect dropdown above
                  or browse all categories.
                </p>
                <button
                  type="button"
                  className="secondary-btn"
                  onClick={() => {
                    setSelectedCategory("All");
                    handleClearAll();
                  }}
                >
                  Show All Products
                </button>
              </div>
            )}
          </div>
        </section>

        <HowItWorks />
        <PerformanceSection
          defaultQuery={appliedQuery || "iphnoe"}
          compareAlgorithms={handleCompare}
          benchmarkData={benchmarkData}
          benchmarkError={benchmarkError}
        />
      </main>

      <footer className="footer">
        <div className="container footer-inner">
          <span>
            ShopSmart — Powered by{" "}
            <strong>
              AutoCorrect: Real-Time Search Suggestion &amp; Spelling Correction
              System
            </strong>
          </span>
          <span>Demo catalogue only • React + CSS • Python + FastAPI</span>
        </div>
      </footer>

      {isCartOpen && (
        <div
          className="cart-backdrop"
          onClick={() => setIsCartOpen(false)}
          role="dialog"
          aria-modal="true"
          aria-label="Shopping cart"
        >
          <div
            className="cart-drawer"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="cart-header">
              <h3>Your Cart ({cartCount})</h3>
              <button
                type="button"
                className="cart-close-btn"
                onClick={() => setIsCartOpen(false)}
                aria-label="Close cart"
              >
                ×
              </button>
            </div>

            <div className="cart-items">
              {cartItems.length === 0 ? (
                <p
                  style={{
                    color: "var(--text-muted)",
                    fontSize: "0.9rem",
                    textAlign: "center",
                    marginTop: "24px",
                  }}
                >
                  Your demo cart is empty. Add products to try it out.
                </p>
              ) : (
                cartItems.map(({ product, quantity }) => (
                  <div key={product.id} className="cart-item">
                    <img src={product.image_url} alt={product.name} />
                    <div className="cart-item-info">
                      <p className="cart-item-name">{product.name}</p>
                      <span className="cart-item-price">
                        {formatInr(product.price)}
                      </span>
                      <div className="cart-item-actions">
                        <div className="qty-control">
                          <button
                            type="button"
                            onClick={() => updateQuantity(product.id, -1)}
                            aria-label={`Decrease quantity of ${product.name}`}
                          >
                            −
                          </button>
                          <span>{quantity}</span>
                          <button
                            type="button"
                            onClick={() => updateQuantity(product.id, 1)}
                            aria-label={`Increase quantity of ${product.name}`}
                          >
                            +
                          </button>
                        </div>
                        <button
                          type="button"
                          className="remove-btn"
                          onClick={() => removeFromCart(product.id)}
                        >
                          Remove
                        </button>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="cart-footer">
              <div className="cart-subtotal">
                <span>Subtotal</span>
                <span>{formatInr(cartSubtotal)}</span>
              </div>
              <p className="cart-demo-note">
                Demonstration cart using local frontend state only. No payments,
                accounts, or real order processing.
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
