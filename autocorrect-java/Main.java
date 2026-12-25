import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;

public class Main {

    // Step 2: Calculate Levenshtein Edit Distance between two strings
    public static int editDistance(String a, String b) {
        int m = a.length();
        int n = b.length();
        int[][] dp = new int[m + 1][n + 1];

        // Base cases: turning a string into an empty string takes length edits
        for (int i = 0; i <= m; i++) {
            dp[i][0] = i;
        }
        for (int j = 0; j <= n; j++) {
            dp[0][j] = j;
        }

        // Fill the DP table
        for (int i = 1; i <= m; i++) {
            for (int j = 1; j <= n; j++) {
                if (a.charAt(i - 1) == b.charAt(j - 1)) {
                    // Characters match, no extra edit needed
                    dp[i][j] = dp[i - 1][j - 1];
                } else {
                    int insert = dp[i][j - 1];
                    int delete = dp[i - 1][j];
                    int replace = dp[i - 1][j - 1];
                    dp[i][j] = 1 + Math.min(insert, Math.min(delete, replace));
                }
            }
        }
        return dp[m][n];
    }
    // Step 3a: Read all words from words.txt into a List
    public static List<String> loadDictionary(String filePath) throws IOException {
        List<String> words = new ArrayList<>();
        for (String line : Files.readAllLines(Paths.get(filePath))) {
            String clean = line.trim().toLowerCase();
            if (!clean.isEmpty()) {
                words.add(clean);
            }
        }
        return words;
    }

    // Step 3b: Scan every word in the dictionary and return close matches
    public static List<String> getSuggestionsNaive(String input, List<String> dictionary, int maxDistance) {
        List<String> suggestions = new ArrayList<>();
        String target = input.trim().toLowerCase();

        for (String word : dictionary) {
            int dist = editDistance(target, word);
            if (dist <= maxDistance) {
                suggestions.add(word);
            }
        }
        return suggestions;
    }

    // Step 3c: Run and test it
    public static void main(String[] args) throws IOException {
        List<String> dictionary = loadDictionary("words.txt");
        String userInput = "aple"; // Intentional typo

        long startTime = System.nanoTime();
        List<String> results = getSuggestionsNaive(userInput, dictionary, 2);
        long endTime = System.nanoTime();

        System.out.println("Input: " + userInput);
        System.out.println("Suggestions: " + results);
        System.out.println("Time taken: " + (endTime - startTime) + " ns");
    }
} 