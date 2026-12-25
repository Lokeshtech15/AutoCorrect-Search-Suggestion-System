def levenshtein_distance_naive(word1: str, word2: str) -> int:
    # Convert words to lowercase
    word1 = word1.lower().strip()
    word2 = word2.lower().strip()

    m = len(word1)
    n = len(word2)

    # Create a DP matrix
    dp = [[0] * (n + 1) for _ in range(m + 1)]

    # Initialize first column
    for i in range(m + 1):
        dp[i][0] = i

    # Initialize first row
    for j in range(n + 1):
        dp[0][j] = j

    # Fill the DP matrix
    for i in range(1, m + 1):
        for j in range(1, n + 1):

            if word1[i - 1] == word2[j - 1]:
                cost = 0
            else:
                cost = 1

            dp[i][j] = min(
                dp[i - 1][j] + 1,        # Deletion
                dp[i][j - 1] + 1,        # Insertion
                dp[i - 1][j - 1] + cost # Substitution
            )

    return dp[m][n]
def levenshtein_distance_optimized(word1: str, word2: str) -> int:

    word1 = word1.lower().strip()
    word2 = word2.lower().strip()

    # Keep the shorter word as the column
    if len(word1) < len(word2):
        word1, word2 = word2, word1

    m = len(word1)
    n = len(word2)

    # Initialize the previous row
    previous_row = list(range(n + 1))

    for i in range(1, m + 1):

        current_row = [i]

        for j in range(1, n + 1):

            cost = 0 if word1[i - 1] == word2[j - 1] else 1

            current_row.append(min(
                previous_row[j] + 1,
                current_row[j - 1] + 1,
                previous_row[j - 1] + cost
            ))

        previous_row = current_row

    return previous_row[n]


def passes_length_filter(query: str, candidate: str, threshold: int) -> bool:

    return abs(len(query) - len(candidate)) <= threshold