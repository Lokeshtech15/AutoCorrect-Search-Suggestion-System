# Complexity Analysis: AutoCorrect – Real-Time Search Suggestion and Spelling Correction System

This document analyzes the theoretical time and space complexity of each planned algorithm and data structure.

---

## 1. Notation

| Symbol | Meaning |
| --- | --- |
| $N$ | Number of words in the dictionary |
| $m$ | Length of the query string |
| $n$ | Length of a single candidate dictionary word |
| $L$ | Maximum (or upper-bound) word length in the dictionary |
| $S$ | Total number of characters across all dictionary words ($S = \sum_{w \in D} |w|$) |
| $T$ | Maximum allowed Levenshtein edit distance threshold |
| $K$ | Number of candidate words surviving the length-difference filter ($\|\|q\| - \|w\|\| \le T$), where $0 \le K \le N$ |
| $K'$ | Number of dictionary words whose true edit distance is $\le T$, where $0 \le K' \le K$ |
| $k$ | Maximum number of suggestions returned (e.g., $k = 5$) |
| $p$ | Length of the prefix passed to the Trie |
| $C$ | Number of dictionary words matching the prefix in the Trie |
| $M$ | Total number of nodes visited in the Trie subtree under the prefix |
| $\|\Sigma\|$ | Alphabet size (e.g., 26 for lowercase English letters) |

---

## 2. Single-Pair Edit Distance Complexity

Comparing one query of length $m$ against one candidate word of length $n$:

| Variant | Time Complexity | Auxiliary Space Complexity | Notes |
| --- | --- | --- | --- |
| **Full DP Matrix** | $O(m \cdot n)$ | $O(m \cdot n)$ | Stores the complete $(m + 1) \times (n + 1)$ matrix |
| **Rolling Rows** | $O(m \cdot n)$ | $O(\min(m, n))$ | Maintains only two 1D rows (`prev` and `curr`), sized to the shorter string |

> Note: Rolling rows reduce **space** complexity from quadratic ($O(m \cdot n)$) to linear ($O(\min(m, n))$), while the per-pair **time** complexity remains $O(m \cdot n)$ because all cell transitions are still computed.

---

## 3. Dictionary-Wide Search Complexity (Per Query)

Assuming the dictionary of $N$ words and their frequencies is already loaded in memory ($O(S)$ base dictionary storage):

### 3.1 Naive Levenshtein DP (Full Matrix)
- **DP Evaluations:** Executes on **all** $N$ words in the dictionary (0 candidates eliminated).
- **Time Complexity:**
  - Distance computation: $O(N \cdot m \cdot L)$
  - Ranking (sorting all matches): $O(N \log N)$ worst case (or $O(N \log k)$ if using a bounded min-heap of size $k$)
  - **Total:** $O(N \cdot m \cdot L + N \log N)$ with full sort, or $O(N \cdot m \cdot L + N \log k)$ with a top-$k$ heap.
- **Auxiliary Space Complexity (per query):**
  - Peak DP working memory: $O(m \cdot L)$ (for a single matrix allocated/reused per word; if all $N$ matrices were retained simultaneously, memory would be $O(N \cdot m \cdot L)$).
  - Match storage: $O(N)$ if all words are collected before sorting, or $O(k)$ with a top-$k$ heap.

### 3.2 Optimized Levenshtein DP (Length Filter + Rolling Rows)
- **Length-Difference Filter:** Checks $|m - n| \le T$ in $O(1)$ per word $\implies O(N)$ total filtering cost.
- **DP Evaluations:** Executes only on the $K$ surviving candidates. Every surviving candidate satisfies $n \le m + T$, so the per-candidate DP time is bounded by $O(m \cdot (m + T))$ instead of $O(m \cdot L)$.
- **Time Complexity:**
  - Filtering: $O(N)$
  - Distance computation: $O(K \cdot m \cdot (m + T))$
  - Ranking: $O(K' \log K')$ with full sort, or $O(K' \log k)$ with a top-$k$ heap.
  - **Total:** $O(N + K \cdot m \cdot (m + T) + K' \log k)$ (with a top-$k$ heap).
  - **Worst case:** If every word in the dictionary has length within $[m - T, m + T]$, then $K = N$, and worst-case time approaches $O(N \cdot m \cdot L)$.
  - **Typical case:** For small $T$ (e.g., $T = 1$ or $2$) and natural-language length distributions, $K \ll N$, dramatically reducing DP calculations and latency.
- **Auxiliary Space Complexity (per query):**
  - Peak DP working memory: $O(\min(m, m + T)) = O(m)$ (two rolling 1D rows, reusable across candidates).
  - Match storage: $O(K')$ if all valid matches are collected before sorting, or $O(k)$ with a top-$k$ heap.

---

## 4. Trie (Prefix Autocomplete) Complexity

### 4.1 Construction & Storage
| Operation | Time Complexity | Space Complexity |
| --- | --- | --- |
| **Insert single word** (length $L$) | $O(L)$ | $O(L)$ worst case (new nodes) |
| **Build full Trie** ($N$ words, total chars $S$) | $O(S)$ | $O(S \cdot |\Sigma|)$ with fixed arrays, or $O(S)$ with hash/compact maps (plus node object overhead) |

### 4.2 Prefix Query (Per Query)
- **Locate prefix node:** $O(p)$ (returns immediately if the prefix does not exist).
- **Enumerate matching subtree:** $O(M)$, where $M$ is the number of nodes in the subtree under the prefix (bounded by the total length of all $C$ matching words when no additional pruning is used).
- **Rank completions:** $O(C \log C)$ with full sort, or $O(C \log k)$ with a bounded min-heap of size $k$.
- **Total Query Time:** $O(p + M + C \log k)$ (with a top-$k$ heap).
- **Auxiliary Space (per query):** $O(h + C)$ with full collection (where $h$ is recursion/stack depth, bounded by maximum remaining word length), or $O(h + k)$ with a top-$k$ heap.

> **Trade-off Note:** Fixed-size child arrays give faster $O(1)$ worst-case character indexing at higher memory cost ($O(S \cdot |\Sigma|)$), whereas map-based children reduce memory on sparse branches at slightly higher lookup constant factor.

---

## 5. Summary Comparison Table

| Algorithm / Structure | Build Time | Query Time (with top-$k$ heap) | Base Storage | Peak Query Auxiliary Space (DP / Traversal) | Primary Role |
| --- | --- | --- | --- | --- | --- |
| **Naive Levenshtein DP** | $O(1)$ (uses word list) | $O(N \cdot m \cdot L + N \log k)$ | $O(S)$ | $O(m \cdot L)$ (+ $O(k)$ heap) | Baseline typo correction |
| **Optimized Levenshtein DP** | $O(1)$ (uses word list) | $O(N + K \cdot m \cdot (m + T) + K' \log k)$ | $O(S)$ | $O(m)$ (+ $O(k)$ heap) | Fast exact typo correction ($d \le T$) |
| **Trie** | $O(S)$ | $O(p + M + C \log k)$ | $O(S \cdot |\Sigma|)$ or $O(S)$ | $O(h)$ (+ $O(k)$ heap) | Prefix autocomplete (incomplete words) |

---

## 6. Theoretical Expectations vs. Empirical Measurements

The bounds above describe asymptotic scaling only. Actual runtime latency, memory footprint (including JVM object overhead and GC behavior), candidate elimination ratio $\frac{N - K}{N}$, and Precision@5 depend on the dictionary's word-length distribution, the chosen threshold $T$, and the query workload. These must be measured empirically according to [BENCHMARKS.md](./BENCHMARKS.md) — **no theoretical estimate should be presented as a benchmark result.**
