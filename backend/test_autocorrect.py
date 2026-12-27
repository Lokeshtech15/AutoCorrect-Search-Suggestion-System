"""Automated unit and API tests for the AutoCorrect backend."""

import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from algorithms import (  # noqa: E402
    levenshtein_distance_naive,
    levenshtein_distance_optimized,
    passes_length_filter,
)
from dictionary import (  # noqa: E402
    DictionaryEntry,
    SuggestionEngine,
    load_dictionary,
)
from main import _resolve_dictionary_path, _resolve_project_path, app  # noqa: E402
from products import DEFAULT_PRODUCTS_PATH, load_products  # noqa: E402


class TestLevenshteinAlgorithms(unittest.TestCase):
    def test_identical_words(self):
        for word in ["amazon", "python", "algorithm", "a"]:
            self.assertEqual(levenshtein_distance_naive(word, word), 0)
            self.assertEqual(levenshtein_distance_optimized(word, word), 0)

    def test_empty_strings(self):
        self.assertEqual(levenshtein_distance_naive("", ""), 0)
        self.assertEqual(levenshtein_distance_optimized("", ""), 0)
        self.assertEqual(levenshtein_distance_naive("", "abc"), 3)
        self.assertEqual(levenshtein_distance_optimized("", "abc"), 3)
        self.assertEqual(levenshtein_distance_naive("hello", ""), 5)
        self.assertEqual(levenshtein_distance_optimized("hello", ""), 5)

    def test_single_character_substitution(self):
        self.assertEqual(levenshtein_distance_naive("amazom", "amazon"), 1)
        self.assertEqual(levenshtein_distance_optimized("amazom", "amazon"), 1)
        self.assertEqual(levenshtein_distance_naive("cat", "bat"), 1)
        self.assertEqual(levenshtein_distance_optimized("cat", "bat"), 1)

    def test_insertion_and_deletion(self):
        # Insertion
        self.assertEqual(levenshtein_distance_naive("algoritm", "algorithm"), 1)
        self.assertEqual(levenshtein_distance_optimized("algoritm", "algorithm"), 1)
        # Deletion
        self.assertEqual(levenshtein_distance_naive("amazoon", "amazon"), 1)
        self.assertEqual(levenshtein_distance_optimized("amazoon", "amazon"), 1)

    def test_different_word_lengths_and_filter(self):
        self.assertEqual(levenshtein_distance_naive("hi", "search"), 6)
        self.assertEqual(levenshtein_distance_optimized("hi", "search"), 6)
        self.assertTrue(passes_length_filter("ama", "amazon", 3))
        self.assertFalse(passes_length_filter("ama", "amazon", 2))
        self.assertTrue(passes_length_filter("amazom", "amazon", 2))

    def test_naive_vs_optimized_consistency(self):
        pairs = [
            ("kitten", "sitting"),
            ("react", "recat"),
            ("fastapi", "fastap"),
            ("python", "pythn"),
            ("search", "serach"),
            ("distance", "distnce"),
            ("Amazon", "amazon"),
            ("   code  ", "node"),
            ("", "word"),
            ("a", "abcdef"),
        ]
        for w1, w2 in pairs:
            with self.subTest(w1=w1, w2=w2):
                self.assertEqual(
                    levenshtein_distance_naive(w1, w2),
                    levenshtein_distance_optimized(w1, w2),
                )


class TestSuggestionEngine(unittest.TestCase):
    def setUp(self):
        self.entries = [
            DictionaryEntry("amazon", 45000),
            DictionaryEntry("amazing", 24000),
            DictionaryEntry("amaze", 8200),
            DictionaryEntry("cat", 1000),
            DictionaryEntry("bat", 5000),
            DictionaryEntry("car", 3000),
            DictionaryEntry("cart", 2500),
            DictionaryEntry("caterpillar", 900),
            DictionaryEntry("apple", 43000),
        ]
        self.engine = SuggestionEngine(self.entries)

    def test_threshold_filtering(self):
        result = self.engine.correct_typos("cat", mode="optimized", threshold=1, limit=10)
        words = {item["word"] for item in result["suggestions"]}
        self.assertIn("cat", words)
        self.assertIn("bat", words)
        self.assertIn("car", words)
        self.assertIn("cart", words)
        self.assertNotIn("apple", words)
        self.assertNotIn("caterpillar", words)
        self.assertGreater(result["metrics"]["candidates_eliminated"], 0)

    def test_naive_and_optimized_correction_results_match(self):
        for query in ["amazom", "cat", "aple", "caterpilar", "zzz"]:
            with self.subTest(query=query):
                naive = self.engine.correct_typos(query, mode="naive", threshold=2, limit=5)
                opt = self.engine.correct_typos(query, mode="optimized", threshold=2, limit=5)
                self.assertEqual(naive["suggestions"], opt["suggestions"])
                self.assertGreaterEqual(
                    naive["metrics"]["dp_calls"], opt["metrics"]["dp_calls"]
                )

    def test_ranking_distance_then_frequency(self):
        result = self.engine.correct_typos("cat", mode="optimized", threshold=1, limit=5)
        ranked = [(item["word"], item["edit_distance"], item["frequency"]) for item in result["suggestions"]]
        # Distance 0 first, then distance 1 sorted by frequency descending: bat (5000), car (3000), cart (2500)
        self.assertEqual(ranked[0], ("cat", 0, 1000))
        self.assertEqual(ranked[1], ("bat", 1, 5000))
        self.assertEqual(ranked[2], ("car", 1, 3000))
        self.assertEqual(ranked[3], ("cart", 1, 2500))

    def test_prefix_suggestions_ranked_by_frequency(self):
        results = self.engine.prefix_suggestions("ama", limit=5)
        self.assertEqual([item["word"] for item in results], ["amazon", "amazing", "amaze"])
        self.assertTrue(all(item["type"] == "prefix" for item in results))

    def test_empty_input_returns_empty(self):
        self.assertEqual(self.engine.prefix_suggestions("   "), [])
        correction = self.engine.correct_typos("   ")
        self.assertEqual(correction["suggestions"], [])
        self.assertEqual(correction["metrics"]["dp_calls"], 0)

    def test_expanded_dictionary_has_10000_unique_words(self):
        entries = load_dictionary()
        self.assertEqual(len(entries), 10000)

        words = [entry.word for entry in entries]
        self.assertEqual(len(set(words)), 10000)
        self.assertTrue(all(bool(word.strip()) for word in words))
        self.assertTrue(all(entry.frequency > 0 for entry in entries))

        sample_path = (
            Path(__file__).resolve().parent.parent
            / "data"
            / "dictionary"
            / "sample_dictionary.csv"
        )
        sample_entries = load_dictionary(sample_path)
        self.assertEqual(len(sample_entries), 262)
        self.assertTrue({e.word for e in sample_entries}.issubset(set(words)))

    def test_deployed_dictionary_path_resolution(self):
        render_path = _resolve_dictionary_path("../data/dictionary/dictionary_10000.csv")
        self.assertTrue(render_path.is_file())
        self.assertEqual(len(load_dictionary(render_path)), 10000)

        repo_rel_path = _resolve_dictionary_path("data/dictionary/dictionary_10000.csv")
        self.assertTrue(repo_rel_path.is_file())
        self.assertEqual(len(load_dictionary(repo_rel_path)), 10000)


class TestAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_root_and_health(self):
        root = self.client.get("/")
        self.assertEqual(root.status_code, 200)
        self.assertEqual(root.json()["status"], "Backend is running")

        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        body = health.json()
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["dictionary_size"], 10000)
        self.assertEqual(body["dictionary_file"], "dictionary_10000.csv")
        self.assertEqual(body["dictionary_kind"], "ecommerce_expanded")

    def test_suggest_prefix(self):
        res = self.client.get("/api/suggest", params={"query": "ama"})
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["query"], "ama")
        self.assertEqual(body["dictionary_size"], 10000)
        self.assertLessEqual(len(body["suggestions"]), 5)
        words = [item["word"] for item in body["suggestions"]]
        self.assertIn("amazon", words)
        self.assertIn("amazing", words)
        self.assertEqual(body["suggestions"][0]["type"], "prefix")

        # Verify 'amaze' is present and returned when typing its more specific prefix
        amaze_res = self.client.get("/api/suggest", params={"query": "amaz"})
        self.assertEqual(amaze_res.status_code, 200)
        amaze_words = [item["word"] for item in amaze_res.json()["suggestions"]]
        self.assertIn("amazon", amaze_words)
        self.assertIn("amazing", amaze_words)
        self.assertIn("amaze", amaze_words)

    def test_suggest_typo_correction(self):
        res = self.client.get("/api/suggest", params={"query": "amazom"})
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["query"], "amazom")
        self.assertEqual(body["dictionary_size"], 10000)
        self.assertGreaterEqual(len(body["suggestions"]), 1)
        first = body["suggestions"][0]
        self.assertEqual(first["word"], "amazon")
        self.assertEqual(first["edit_distance"], 1)
        self.assertEqual(first["type"], "correction")
        self.assertGreater(first["frequency"], 0)
        self.assertGreater(body["metrics"]["candidates_eliminated"], 0)

    def test_suggest_naive_vs_optimized_consistency(self):
        naive = self.client.get("/api/suggest", params={"query": "algoritm", "mode": "naive"})
        opt = self.client.get("/api/suggest", params={"query": "algoritm", "mode": "optimized"})
        self.assertEqual(naive.status_code, 200)
        self.assertEqual(opt.status_code, 200)
        self.assertEqual(naive.json()["suggestions"], opt.json()["suggestions"])
        self.assertEqual(naive.json()["metrics"]["candidates_eliminated"], 0)
        self.assertGreater(opt.json()["metrics"]["candidates_eliminated"], 0)

    def test_suggest_empty_and_invalid_inputs(self):
        empty = self.client.get("/api/suggest", params={"query": "   "})
        self.assertEqual(empty.status_code, 200)
        self.assertEqual(empty.json()["suggestions"], [])

        invalid_mode = self.client.get("/api/suggest", params={"query": "amazon", "mode": "invalid"})
        self.assertEqual(invalid_mode.status_code, 400)

        invalid_threshold = self.client.get("/api/suggest", params={"query": "amazon", "threshold": 99})
        self.assertEqual(invalid_threshold.status_code, 422)

    def test_benchmarks_endpoint(self):
        res = self.client.get("/api/benchmarks")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertIn("status", body)
        self.assertIn("results", body)

    def test_product_catalogue_loads_and_resolves_for_render(self):
        products = load_products(DEFAULT_PRODUCTS_PATH)
        self.assertEqual(len(products), 24)
        categories = {p.category for p in products}
        self.assertEqual(
            categories,
            {
                "Smartphones",
                "Laptops",
                "Headphones",
                "Smart Watches",
                "Accessories",
                "Home & Kitchen",
            },
        )
        render_products_path = _resolve_project_path(
            "../data/products/products.csv", DEFAULT_PRODUCTS_PATH
        )
        self.assertTrue(render_products_path.is_file())
        self.assertEqual(len(load_products(render_products_path)), 24)

    def test_products_endpoint_search_filter_and_sort(self):
        all_res = self.client.get("/api/products")
        self.assertEqual(all_res.status_code, 200)
        all_body = all_res.json()
        self.assertEqual(all_body["total"], 24)
        self.assertTrue(all_body["is_demo_catalogue"])

        iphone_res = self.client.get("/api/products", params={"query": "iphone"})
        self.assertEqual(iphone_res.status_code, 200)
        self.assertGreaterEqual(iphone_res.json()["total"], 1)
        self.assertIn("iPhone", iphone_res.json()["products"][0]["name"])

        cat_res = self.client.get(
            "/api/products",
            params={"category": "Laptops", "sort": "price_asc"},
        )
        self.assertEqual(cat_res.status_code, 200)
        laptops = cat_res.json()["products"]
        self.assertEqual(len(laptops), 4)
        prices = [p["price"] for p in laptops]
        self.assertEqual(prices, sorted(prices))

        desc_res = self.client.get("/api/products", params={"sort": "price_desc"})
        self.assertEqual(desc_res.status_code, 200)
        all_prices = [p["price"] for p in desc_res.json()["products"]]
        self.assertEqual(all_prices, sorted(all_prices, reverse=True))

        invalid_sort = self.client.get("/api/products", params={"sort": "unknown"})
        self.assertEqual(invalid_sort.status_code, 400)

    def test_ecommerce_typo_corrections_and_consistency(self):
        expected = {
            "iphnoe": ("iphone", 2),
            "headphnes": ("headphones", 1),
            "samsng": ("samsung", 1),
            "lapotp": ("laptop", 2),
            "keybord": ("keyboard", 1),
            "smatwatch": ("smartwatch", 1),
            "earbads": ("earbuds", 1),
            "amazom": ("amazon", 1),
        }
        for typo, (word, dist) in expected.items():
            with self.subTest(typo=typo):
                opt = self.client.get("/api/suggest", params={"query": typo, "mode": "optimized"})
                naive = self.client.get("/api/suggest", params={"query": typo, "mode": "naive"})
                self.assertEqual(opt.status_code, 200)
                self.assertEqual(naive.status_code, 200)
                self.assertEqual(opt.json()["dictionary_size"], 10000)
                self.assertEqual(opt.json()["suggestions"], naive.json()["suggestions"])
                first = opt.json()["suggestions"][0]
                self.assertEqual(first["word"], word)
                self.assertEqual(first["edit_distance"], dist)
                self.assertEqual(first["type"], "correction")

                # Suggested term returns relevant product catalogue matches
                products_res = self.client.get("/api/products", params={"query": first["word"]})
                self.assertEqual(products_res.status_code, 200)
                self.assertGreaterEqual(products_res.json()["total"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
