from unittest import TestCase
from reading import profile, sentence_lengths, sentence_openings, word_frequency, OMIT


class ReadingTests(TestCase):
    def test_hand_count(self):
        f = "labels/01-Jug.txt"
        self.assertEqual(len(OMIT), 127)
        self.assertEqual(word_frequency(f)[0], ["lines", 2])
        self.assertNotIn(["the", 4], word_frequency(f))
        self.assertEqual(sentence_openings(f)[0], ["the", 2])
        levels = sentence_lengths(f)
        self.assertEqual(levels["bins"], [[4, 1], [5, 1], [6, 1], [8, 1]])
        self.assertEqual(levels["median"], 5.5)
        self.assertAlmostEqual(levels["deviation"], 1.47901995)

    def test_boundaries(self):
        result = profile("\ufeffDr. João’s blue-green pot... 3.2 cm? Last".encode())
        self.assertEqual(result["sentences"], 3)
        self.assertEqual(result["total"], 7)
        self.assertIn(["joão's", 1], result["words"])

    def test_reject(self):
        for raw in [b"   ", b"!!!", b"\xff"]:
            with self.assertRaises(ValueError):
                profile(raw)

    def test_ties_and_limits(self):
        r = profile(" ".join(f"z{i:02d}." for i in reversed(range(78))).encode())
        self.assertEqual(r["words"][0], ["z00", 1])
        self.assertEqual(len(r["words"]), 50)
        self.assertEqual(len(r["openings"]), 30)
