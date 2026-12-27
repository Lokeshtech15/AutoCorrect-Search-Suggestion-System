const RAW_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const API_BASE_URL = RAW_BASE_URL.replace(/\/+$/, "");

async function requestJson(path) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { Accept: "application/json" },
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const errorBody = await response.json();
      if (errorBody?.detail) {
        detail =
          typeof errorBody.detail === "string"
            ? errorBody.detail
            : JSON.stringify(errorBody.detail);
      }
    } catch {
      // Keep default status message
    }
    throw new Error(detail);
  }

  return response.json();
}

export function fetchHealth() {
  return requestJson("/health");
}

export function fetchSuggestions(query, mode = "optimized", threshold = 2, limit = 5) {
  const params = new URLSearchParams({
    query,
    mode,
    threshold: String(threshold),
    limit: String(limit),
  });
  return requestJson(`/api/suggest?${params.toString()}`);
}

export async function compareAlgorithms(query, threshold = 2, limit = 5) {
  const [naive, optimized] = await Promise.all([
    fetchSuggestions(query, "naive", threshold, limit),
    fetchSuggestions(query, "optimized", threshold, limit),
  ]);
  return { naive, optimized };
}

export function fetchProducts(query = "", category = "All", sort = "featured") {
  const params = new URLSearchParams();
  if (query.trim()) params.set("query", query.trim());
  if (category && category !== "All") params.set("category", category);
  if (sort) params.set("sort", sort);
  const qs = params.toString();
  return requestJson(qs ? `/api/products?${qs}` : "/api/products");
}

export function fetchBenchmarks() {
  return requestJson("/api/benchmarks");
}
