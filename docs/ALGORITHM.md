# Algorithms: AutoCorrect – Real-Time Search Suggestion and Spelling Correction System

This document describes the core algorithms and data structures planned for the system:

1. **Levenshtein Edit Distance (Dynamic Programming)**
2. **Naive DP Implementation** (Baseline)
3. **Optimized DP Implementation** (Length-Difference Pruning + Rolling Rows)
4. **Trie (Prefix Tree)** for prefix-based autocomplete

For asymptotic analysis, see [COMPLEXITY.md](./COMPLEXITY.md).

---

## 1. Levenshtein Edit Distance (Dynamic Programming)

### 1.1 Definition
Given two strings $a = a_1 a_2 \dots a_m$ (the **query**, of length $m$) and $b = b_1 b_2 \dots b_n$ (a **dictionary word**, of length $n$), the **Levenshtein Edit Distance** $d(a, b)$ is the minimum number of single-character edit operations needed to transform $a$ into $b$.

The three allowed operations (each with unit cost `1`) are:
- **Insertion:** Insert one character into $a$.
- **Deletion:** Delete one character from $a$.
- **Substitution:** Replace one character of $a$ with a different character (cost `0` if characters already match).

### 1.2 DP State
Let $dp[i][j]$ be the minimum edit distance required to transform the prefix $a[1..i]$ (first $i$ characters of $a$) into the prefix $b[1..j]$ (first $j$ characters of $b$), where $0 \le i \le m$ and $0 \le j \le n$.

### 1.3 Base Cases
Transforming a string into an empty string requires deleting all its characters; transforming an empty string into a string requires inserting all its characters:

$$
dp[i][0] = i \quad \text{for all } 0 \le i \le m
$$

$$
dp[0][j] = j \quad \text{for all } 0 \le j \le n
$$

### 1.4 Recurrence Relation
For every $1 \le i \le m$ and $1 \le j \le n$:

$$
cost(i, j) =
\begin{cases}
0 & \text{if } a[i] = b[j] \\
1 & \text{if } a[i] \neq b[j]
\end{cases}
$$

$$
dp[i][j] = \min
\begin{cases}
dp[i - 1][j] + 1 & \text{(Deletion)} \\
dp[i][j - 1] + 1 & \text{(Insertion)} \\
dp[i - 1][j - 1] + cost(i, j) & \text{(Match or Substitution)}
\end{cases}
$$

The final Levenshtein distance between $a$ and $b$ is stored at $dp[m][n]$.

---

## 2. Naive Implementation (Baseline)

### 2.1 Strategy
The Naive implementation serves as the unoptimized baseline for both correctness verification and performance benchmarking:

1. Iterate through **every** word $w$ in the dictionary $D$ ($|D| = N$).
2. For each word $w$, allocate a **complete** 2D matrix $dp$ of dimensions $(m + 1) \times (n + 1)$, where $m = |q|$ and $n = |w|$.
3. Fill the entire matrix using the base cases and recurrence relation above.
4. Read the exact distance $d(q, w) = dp[m][n]$.
5. Rank all evaluated candidates by lowest edit distance first, then highest word frequency first (filtering to threshold $T$ if requested for display consistency).

### 2.2 Conceptual Pseudocode

```text
function NAIVE_SUGGEST(query, dictionary, maxThreshold T, limit k):
    results = []
    for each (word, frequency) in dictionary:
        distance = LEVENSHTEIN_FULL_MATRIX(query, word)
        if distance <= T:
            results.append((word, distance, frequency))
    sort results by (distance ASC, frequency DESC, word ASC)
    return first k items of results

function LEVENSHTEIN_FULL_MATRIX(a, b):
    m = length(a), n = length(b)
    dp = new matrix[m + 1][n + 1]
    for i from 0 to m: dp[i][0] = i
    for j from 0 to n: dp[0][j] = j
    for i from 1 to m:
        for j from 1 to n:
            cost = 0 if a[i] == b[j] else 1
            dp[i][j] = min(
                dp[i - 1][j] + 1,
                dp[i][j - 1] + 1,
                dp[i - 1][j - 1] + cost
            )
    return dp[m][n]
```

### 2.3 Drawbacks
- Performs a full DP evaluation for every single word in the dictionary, even when lengths make it mathematically impossible for the word to be within threshold $T$.
- Allocates an $(m + 1) \times (n + 1)$ matrix per comparison, creating unnecessary auxiliary memory usage and allocation/garbage-collection overhead at large dictionary sizes (e.g., 100,000–500,000 words).

---

## 3. Optimized Implementation

The Optimized implementation retains **exact** edit distance results for all words within threshold $T$ while reducing both DP computations and auxiliary memory through two techniques:

### 3.1 Optimization 1: Length-Difference Filtering
Every insertion or deletion changes string length by 1, while a substitution leaves string length unchanged. Therefore, the length difference is a strict lower bound on the Levenshtein edit distance:

$$
d(q, w) \ge \big|\,|q| - |w|\,\big|
$$

Consequently, for a configured maximum edit distance threshold $T$:

$$
\text{If } \big|\,|q| - |w|\,\big| > T, \quad \text{then } d(q, w) > T
$$

Such words are **immediately excluded** without running Dynamic Programming.

- **Exactness guarantee:** Pruning never discards a valid match whose true edit distance is $\le T$.
- **Effectiveness:** Eliminates a large fraction of dictionary words in $O(1)$ per word, especially for short/medium thresholds (e.g., $T = 1$ or $T = 2$).

### 3.2 Optimization 2: Rolling Rows (Space-Optimized DP)
In the recurrence relation, computing row $i$ depends **only** on:
- The previous row $i - 1$ (`prev[j]` and `prev[j - 1]`), and
- The current row $i$ (`curr[j - 1]`).

Earlier rows ($0, \dots, i - 2$) are never needed again. Therefore, instead of maintaining all $m + 1$ rows simultaneously, we maintain only **two 1D arrays** (`prev` and `curr`) and swap their references after each row completes.

To minimize auxiliary memory even further, we can iterate so that the row width matches the shorter string, keeping working memory proportional to $\min(m, n) + 1$.

### 3.3 Conceptual Pseudocode

```text
function OPTIMIZED_SUGGEST(query, dictionary, maxThreshold T, limit k):
    results = []
    eliminatedCount = 0
    dpCalculations = 0
    m = length(query)

    for each (word, frequency) in dictionary:
        n = length(word)
        if abs(m - n) > T:
            eliminatedCount += 1
            continue

        distance = LEVENSHTEIN_ROLLING_ROWS(query, word)
        dpCalculations += 1
        if distance <= T:
            results.append((word, distance, frequency))

    sort results by (distance ASC, frequency DESC, word ASC)
    return first k items of results, plus metrics

function LEVENSHTEIN_ROLLING_ROWS(a, b):
    if length(a) < length(b):
        swap(a, b)           // ensure row arrays use the shorter string length
    m = length(a), n = length(b)
    prev = [0, 1, 2, ..., n]
    curr = new array[n + 1]

    for i from 1 to m:
        curr[0] = i
        for j from 1 to n:
            cost = 0 if a[i] == b[j] else 1
            curr[j] = min(
                prev[j] + 1,          // Deletion
                curr[j - 1] + 1,      // Insertion
                prev[j - 1] + cost    // Match or Substitution
            )
        swap(prev, curr)

    return prev[n]
```

*(In implementation, `prev` and `curr` can also be pre-allocated/reused across candidate comparisons within a query to avoid repeated per-word allocations.)*

### 3.4 Key Difference Summary
| Aspect | Naive DP | Optimized DP |
| --- | --- | --- |
| Candidate filtering | None (evaluates all $N$ words) | Excludes words with $\|\|q\| - \|w\|\| > T$ |
| DP matrix layout | Full $(m + 1) \times (n + 1)$ matrix | Two rolling 1D rows of length $\min(m, n) + 1$ |
| Exactness for $d \le T$ | Exact | Exact (mathematically lossless pruning) |
| DP calculations per query | $N$ | $K \le N$ (surviving candidates only) |

---

## 4. Trie (Prefix Tree) for Autocomplete

### 4.1 Role in This System
The Trie provides **prefix-based autocomplete** for incomplete words (for example, typing `"prog"` surfaces `"program"`, `"programming"`, `"progress"`).

> **Important architectural rule:** The Trie is an **additional feature**, **not** a replacement for the Levenshtein DP spelling correction engine. If a user misspells a word early in the string (e.g., `"prgogram"` or `"accomodate"`), a strict Trie prefix traversal fails or navigates into the wrong subtree; the DP engine handles those typo-correction cases.

### 4.2 Data Structure
Each node in the Trie represents a prefix of one or more dictionary words and typically stores:
- `children`: mapping from character to child node (e.g., fixed array of size $|\Sigma|$ or hash/compact map).
- `isEndOfWord`: boolean indicating whether the prefix forms a valid dictionary word.
- `frequency`: word frequency (meaningful when `isEndOfWord` is true).

### 4.3 Operations
1. **Insert `(word, frequency)`:**
   - Start at the root. For each character $c$ in `word`, follow the child edge for $c$ (creating a new node if absent).
   - At the final character's node, mark `isEndOfWord = true` and store `frequency`.
2. **Prefix Lookup `(prefix)`:**
   - Start at the root and traverse character by character along `prefix`.
   - If any character edge is missing, return an empty suggestion list immediately.
3. **Collect Completions (Subtree Traversal):**
   - From the node corresponding to `prefix`, perform DFS/BFS to collect all descendant nodes where `isEndOfWord == true` along with their words and frequencies.
   - Rank collected completions by highest word frequency first (with alphabetical order as a deterministic tie-breaker) and return the top $k$ results.

### 4.4 Conceptual Pseudocode

```text
function TRIE_AUTOCOMPLETE(root, prefix, limit k):
    node = root
    for each char c in prefix:
        if c not in node.children:
            return []
        node = node.children[c]

    matches = []
    DFS_COLLECT(node, prefix, matches)
    sort matches by (frequency DESC, word ASC)
    return first k items of matches

function DFS_COLLECT(node, currentWord, matches):
    if node.isEndOfWord:
        matches.append((currentWord, node.frequency))
    for each (c, child) in node.children:
        DFS_COLLECT(child, currentWord + c, matches)
```

---

## 5. Suggestion Ranking

For typo-correction results returned by either Naive DP or Optimized DP:
1. **Lowest edit distance first** (`distance` ascending).
2. **Highest word frequency first** (`frequency` descending) when edit distances tie.
3. **Alphabetical order** (`word` ascending) if both distance and frequency tie.

Ranking is strictly read-only with respect to the user's input: suggestions are displayed for selection and never overwrite the input box automatically.
