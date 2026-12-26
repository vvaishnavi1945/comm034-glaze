from unittest import TestCase
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from catalogue import Local, examine
from editions import overview, publish


class Editions(TestCase):
    def setUp(self):
        self.store = Local()

    def test_disconnected_and_incremental(self):
        a = self.store
        examine(a, "A", b"Stone. Stone in the room.")
        self.assertEqual(overview(a)["summary"]["labels"], 0)
        self.assertEqual(publish(a, "Manual"), 1)
        examine(a, "Renamed", b"Stone. Stone in the room.")
        examine(a, "B", b"Stone in blue?")
        self.assertEqual(publish(a, "Timer"), 1)
        report = overview(a)
        self.assertEqual(report["summary"]["mean"], 2.67)
        self.assertEqual(report["summary"]["questioning"], 1)
        self.assertEqual(report["openings"][0]["uses"], 3)
        self.assertEqual(report["openings"][0]["coverage"], 2)
        self.assertEqual(publish(a, "Timer"), 0)

    def test_two_publishers(self):
        examine(self.store, "Tile", b"Blue tile.")
        with ThreadPoolExecutor(2) as pool:
            jobs = list(pool.map(lambda t:publish(self.store, t), ("Timer","Manual")))
        self.assertEqual(sorted(jobs), [0,1])

    def test_interrupted_publication(self):
        publish(self.store, "Timer")
        original = self.store.snapshot
        examine(self.store, "Vase", b"Silver and green.")
        with patch.object(self.store, "save", side_effect=OSError):
            with self.assertRaises(OSError):
                publish(self.store, "Manual")
        self.assertEqual(self.store.snapshot, original)
        self.assertEqual(publish(self.store, "Timer"), 1)
