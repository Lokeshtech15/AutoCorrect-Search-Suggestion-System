# Complexity Analysis

This document explains the time and space complexity of both Levenshtein Edit Distance implementations in simple terms.

---

## 1. Symbols Used

| Symbol | Meaning |
| --- | --- |
| `N` | Number of words in the dictionary |
| `m` | Length of the user's query word |
| `n` | Length of a single dictionary word |
| `L` | Maximum (longest) word length in the dictionary |
| `S` | Total number of characters across all dictionary words |
| `T` | Maximum edit-distance threshold |
| `K` | Number of words that pass the length filter (`\|m - n\| <= T`), so `0 <= K <= N` |
| `K'` | Number of matching words whose actual edit distance is `<= T` (`0 <= K' <= K`) |
| `k` | Number of suggestions shown to the user (e.g., `k = 5`) |

---

## 2. Comparing One Pair of Words

When calculating the edit distance between one query (length `m`) and one dictionary word (length `n`):

| Approach | Time Complexity | Extra (Auxiliary) Space | Why |
| --- | --- | --- | --- |
| **Full DP Matrix** | $O(m \cdot n)$ | $O(m \cdot n)$ | Stores every cell of an `(m + 1) × (n + 1)` table |
| **Rolling Rows** | $O(m \cdot n)$ | $O(\min(m, n))$ | Stores only two 1D rows (`prev` and `curr`), sized to the shorter word |

> **Key idea:** Rolling rows cut the **memory** needed for each comparison from 2D ($m \cdot n$) down to 1D ($\min(m, n)$). The time for one pair is still $O(m \cdot n)$ because the same cells are still calculated.

---

## 3. Searching the Whole Dictionary (Per Query)

Both algorithms keep the dictionary of `N` words and frequencies in memory, which uses $O(S)$ base storage.

### 3.1 Naive Levenshtein DP (Full Matrix)
- **DP calculations:** Runs on **all `N` words** (0 candidates eliminated).
- **Time complexity:**
  - Computing distances for all `N` words: $O(N \cdot m \cdot L)$
  - Ranking matches: $O(K' \log K')$ when sorting matches (up to $O(N \log N)$ if sorting all `N` words), or $O(K' \log k)$ with a top-`k` heap
  - **Overall (with full sort):** $O(N \cdot m \cdot L + N \log N)$
  - **Overall (with top-`k` heap):** $O(N \cdot m \cdot L + N \log k)$
- **Peak auxiliary space (per query):**
  - DP matrix (created/reused one word at a time): $O(m \cdot L)$
  - Storing results: $O(K')$ if collecting matches before sorting (up to $O(N)$), or $O(k)$ with a top-`k` heap

### 3.2 Optimized Levenshtein DP (Length Filter + Rolling Rows)
- **Length filter:** Checks `|m - n| <= T` in $O(1)$ per word, which takes $O(N)$ total time.
- **DP calculations:** Runs only on the `K` surviving candidates. Because every surviving candidate has `n <= m + T`, each DP run is bounded by $O(m \cdot (m + T))$ instead of $O(m \cdot L)$.
- **Time complexity:**
  - Length filtering: $O(N)$
  - Computing distances for `K` survivors: $O(K \cdot m \cdot (m + T))$
  - Ranking matches: $O(K' \log K')$ with full sort, or $O(K' \log k)$ with a top-`k` heap
  - **Overall (with top-`k` heap):** $O(N + K \cdot m \cdot (m + T) + K' \log k)$
  - **Best/typical case:** For small thresholds (like `T = 1` or `2`), `K` is much smaller than `N`, so most words are skipped without running DP.
  - **Worst case:** If every word in the dictionary happens to have length within `[m - T, m + T]`, then `K = N`, and time approaches the Naive bound.
- **Peak auxiliary space (per query):**
  - Rolling rows: $O(\min(m, m + T)) = O(m)$ (just two 1D lists)
  - Storing results: $O(K')$ if collecting matches before sorting, or $O(k)$ with a top-`k` heap

---

## 4. Summary Table

| Algorithm | DP Calls / Query | Query Time (with top-`k` heap) | Dictionary Storage | Peak Extra Space (DP) |
| --- | --- | --- | --- | --- |
| **Naive DP** | `N` (every word) | $O(N \cdot m \cdot L + N \log k)$ | $O(S)$ | $O(m \cdot L)$ |
| **Optimized DP** | `K` (`<= N`) | $O(N + K \cdot m \cdot (m + T) + K' \log k)$ | $O(S)$ | $O(m)$ |

---

## 5. Theory vs. Real Benchmarks

Big-O notation explains how the algorithms scale, not the exact number of milliseconds or kilobytes in Python. Real query latency, candidate elimination percentage, memory usage, and Precision@5 depend on the dictionary, word lengths, threshold `T`, and machine hardware. See [BENCHMARKS.md](./BENCHMARKS.md) for how we will measure them.
