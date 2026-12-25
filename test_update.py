"""python3 -m unittest"""
import unittest
import update as u


class Rows(unittest.TestCase):
    item = {"exchange": "Gate", "assets": ["FAR", "BATCH"], "moreAssets": 2, "market": "spot", "effectiveAt": None, "publishedAt": "2026-12-23T04:27:00.000Z", "title": "Gate to Delist | [x] <b>", "url": "https://g/1", "page": "https://c/1"}

    def test_a_known_day_is_never_lost(self):
        old = [{**u.row(self.item), "trading_ends_utc": "2027-01-06T03:00Z"}]
        self.assertEqual(u.merge(old, [u.row(self.item)])[0]["trading_ends_utc"], "2027-01-06T03:00Z")
        self.assertEqual(len(u.merge(old, [u.row(self.item)])), 1)

    def test_table(self):
        line = u.table([u.row({**self.item, "effectiveAt": "2027-01-06T03:00:00.000Z"})])[-1]
        self.assertIn("| Jan 6, 2027, 03:00 UTC | Gate | FAR, BATCH and 2 more | spot |", line)
        self.assertIn("Gate to Delist \\| \\[x\\] &lt;b>", line)

    def test_names(self):
        self.assertEqual(u.slug("2027-01"), "january-2027")
        self.assertEqual(u.day("2027-01-06"), "Jan 6, 2027")


if __name__ == "__main__":
    unittest.main()
