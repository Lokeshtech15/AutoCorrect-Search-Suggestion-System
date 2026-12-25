# Algorithms: Levenshtein Edit Distance (Dynamic Programming)

This document gives a simple, beginner-friendly explanation of the algorithms used in our AutoCorrect system:

1. **Levenshtein Edit Distance** (the core idea and DP recurrence)
2. **Naive Levenshtein DP** (complete 2D matrix baseline)
3. **Optimized Levenshtein DP** (length-based filtering + rolling rows)

For time and space complexity, see [COMPLEXITY.md](./COMPLEXITY.md).

---

## 1. What Is Levenshtein Edit Distance?

**Levenshtein Edit Distance** measures how different two words are by counting the **minimum number of single-character edits** needed to change one word (`a`) into another word (`b`).

There are three allowed edits (each costs `1`):
- **Insertion:** Add one letter (e.g., `cat` → `cart`).
- **Deletion:** Remove one letter (e.g., `cart` → `cat`).
- **Substitution:** Replace one letter with another (e.g., `cat` → `bat`).

If two letters are already the same, the cost is `0` (no edit needed).

**Simple example:** `kitten` → `sitting` takes **3** edits:
1. Substitute `k` → `s` (`sitten`)
2. Substitute `e` → `i` (`sittin`)
3. Insert `g` (`sitting`)

---

## 2. Dynamic Programming Formulation

Let `a` be the user's query (length `m`) and `b` be a dictionary word (length `n`).

### 2.1 DP State
Define `dp[i][j]` as the minimum edit distance needed to turn the first `i` letters of `a` into the first `j` letters of `b`, where `0 <= i <= m` and `0 <= j <= n`.

### 2.2 Base Cases
- Turning `i` letters into an empty string requires `i` deletions:
  $$dp[i][0] = i \quad (0 \le i \le m)$$
- Turning an empty string into `j` letters requires `j` insertions:
  $$dp[0][j] = j \quad (0 \le j \le n)$$

### 2.3 Recurrence Relation
For every `i` from `1` to `m` and `j` from `1` to `n`:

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

The final answer — the edit distance between the full words `a` and `b` — is stored at `dp[m][n]`.

---

## 3. Naive Levenshtein DP (Baseline)

### How It Works
1. Take the user's query `q` and maximum edit threshold `T`.
2. Loop through **every single word** in the dictionary (no words are skipped).
3. For each dictionary word `w`, create a **complete 2D matrix** of size `(m + 1) × (n + 1)`.
4. Fill in every cell of the matrix using the recurrence above.
5. Read the distance at `dp[m][n]`. Keep the word if `distance <= T`.
6. Sort kept words by **edit distance ascending**, then **word frequency descending**.

### Pseudocode

```text
function NAIVE_SUGGEST(query, dictionary, threshold T, limit k):
    results = []
    dp_calls = 0

    for each (word, frequency) in dictionary:
        distance = LEVENSHTEIN_FULL_MATRIX(query, word)
        dp_calls += 1
        if distance <= T:
            results.append((word, distance, frequency))

    sort results by (distance ASC, frequency DESC, word ASC)
    return first k items of results, dp_calls

function LEVENSHTEIN_FULL_MATRIX(a, b):
    m = length(a)
    n = length(b)
    dp = new 2D matrix with (m + 1) rows and (n + 1) columns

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

### Why It Is Slow / Memory-Heavy
- Runs the full DP calculation on **every** word in the dictionary, even words that are way too short or way too long to match within `T`.
- Allocates a full `(m + 1) × (n + 1)` matrix for every single word comparison.

---

## 4. Optimized Levenshtein DP

The Optimized version gives the **exact same answers** as Naive DP (for all words with edit distance ≤ `T`), but uses two simple improvements to run faster and use less memory.

### Improvement 1: Length-Based Candidate Filtering
Every insertion or deletion changes a word's length by `1`. A substitution does not change the length at all. That means the edit distance between `query` and `word` can **never** be smaller than the difference in their lengths:

$$d(q, w) \ge \big|\,|q| - |w|\,\big|$$

So if the maximum edit threshold is `T`:

> **Rule:** If `|len(query) - len(word)| > T`, skip the word immediately without running DP.

**Simple example:** If the user types `"apple"` (length 5) and `T = 2`, any word shorter than 3 letters or longer than 7 letters is guaranteed to have edit distance > 2, so we safely eliminate it in one simple subtraction.

### Improvement 2: Rolling Rows (Memory Optimization)
Look at the recurrence again: to compute row `i`, we only need values from:
- the **previous row** (`i - 1`), and
- the **current row** (`i`) so far.

We never look back at rows `i - 2`, `i - 3`, etc. So instead of keeping the whole 2D matrix, we only keep **two 1D arrays**: `prev` and `curr`. After finishing a row, we swap them and reuse the arrays for the next row.

Making the arrays the length of the shorter word keeps extra memory even smaller (`min(m, n) + 1`).

### Pseudocode

```text
function OPTIMIZED_SUGGEST(query, dictionary, threshold T, limit k):
    results = []
    dp_calls = 0
    eliminated = 0
    m = length(query)

    for each (word, frequency) in dictionary:
        n = length(word)
        if abs(m - n) > T:
            eliminated += 1
            continue

        distance = LEVENSHTEIN_ROLLING_ROWS(query, word)
        dp_calls += 1
        if distance <= T:
            results.append((word, distance, frequency))

    sort results by (distance ASC, frequency DESC, word ASC)
    return first k items of results, dp_calls, eliminated

function LEVENSHTEIN_ROLLING_ROWS(a, b):
    if length(a) < length(b):
        swap(a, b)             // keep row arrays sized to the shorter word
    m = length(a)
    n = length(b)

    prev = [0, 1, 2, ..., n]
    curr = new 1D array of size (n + 1)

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

*(When implementing in Python, `prev` and `curr` can also be reused across candidate comparisons to reduce repeated list creation.)*

---

## 5. Side-by-Side Summary

| Feature | Naive DP | Optimized DP |
| --- | --- | --- |
| Words checked | All `N` words | Only words where `\|len(query) - len(word)\| <= T` |
| DP memory layout | Full `(m + 1) × (n + 1)` matrix | Two 1D rolling rows of length `min(m, n) + 1` |
| DP calls per query | Always `N` | `K` (where `K <= N`) |
| Results for distance `<= T` | Exact | Exact (same words and distances) |

---

## 6. Ranking and User Input Rule

Both algorithms rank matching words (`distance <= T`) the same way:
1. **Edit distance ascending** (closest matches first).
2. **Word frequency descending** (more popular words win ties).
3. **Alphabetical order ascending** (optional tie-breaker if both distance and frequency are equal).

Suggestions are **never** inserted automatically — the user's input stays untouched until the user chooses a suggestion.
