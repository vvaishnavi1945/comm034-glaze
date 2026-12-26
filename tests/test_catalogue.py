from concurrent.futures import ThreadPoolExecutor
from unittest import TestCase
from unittest.mock import patch
from catalogue import Local, examine, profile


class CatalogueTests(TestCase):
    def setUp(self):
        self.store = Local()

    def test_parallel_names(self):
        def enter(n):
            return examine(self.store, f"name-{n}.txt", b"Study the blue rim.")
        with patch("catalogue.profile", wraps=profile) as scan:
            with ThreadPoolExecutor(max_workers=8) as pool:
                batch = list(pool.map(enter, range(40)))
            self.assertEqual(scan.call_count, 1)
        self.assertEqual(sum(x[1]=="Cached" for x in batch), 39)
        self.assertEqual(len(self.store.keys()), 1)

    def test_newline_changes_identity(self):
        a, _, text = examine(self.store, "x.txt", b"Blue.")
        b, _, other = examine(self.store, "x.txt", b"Blue.\n")
        self.assertNotEqual(a, b)
        self.assertEqual(text, other)

    def test_error_releases(self):
        with patch("catalogue.profile", side_effect=ValueError):
            with self.assertRaises(ValueError):
                examine(self.store, "x.txt", b"Paint.")
        self.assertEqual(examine(self.store, "x.txt", b"Paint.")[1], "New")

    def test_azure_adapter_construction(self):
        from catalogue import Collection
        Collection("examplegallery", "test")
