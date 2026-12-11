import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "docs" / "index.html"
DATA = ROOT / "data" / "tez_verisi.json"


def embedded_dataset(html: str):
    match = re.search(
        r'<script type="application/json" id="veriJson">(.*?)</script>', html, re.S
    )
    if match is None:
        raise AssertionError("veriJson block not found in docs/index.html")
    return json.loads(match.group(1))


class SiteDataSyncTest(unittest.TestCase):
    """The published page must not drift from the canonical dataset."""

    def test_embedded_matches_canonical_json(self):
        if not HTML.exists() or not DATA.exists():
            self.skipTest("site or dataset not present")
        embedded = embedded_dataset(HTML.read_text(encoding="utf-8"))
        canonical = json.loads(DATA.read_text(encoding="utf-8"))
        self.assertEqual(
            sorted(embedded), sorted(canonical), "top-level keys differ"
        )
        self.assertEqual(
            embedded, canonical, "embedded dataset differs from data/tez_verisi.json"
        )


if __name__ == "__main__":
    unittest.main()
