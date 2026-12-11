import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class ResearchCenterTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "docs/research-status.json").read_text(encoding="utf-8"))
        self.inv = json.loads((ROOT / self.data["inventory"]["source"]).read_text(encoding="utf-8"))

    def test_public_registry(self):
        phases = self.data["phases"]
        self.assertEqual(self.data["schema_version"], 1)
        self.assertEqual([p["id"] for p in phases], list(range(1, len(phases)+1)))
        for p in phases:
            self.assertRegex(p["sha256"], r"^[a-f0-9]{64}$")
            self.assertTrue(p["result"] and p["limitation"])
            self.assertEqual(p["approval"], "not_operationally_approved")
        public = json.dumps(self.data)
        self.assertNotIn("drive.google.com", public)
        self.assertNotIn("external-gdrive:", public)

    def test_inventory_fallback(self):
        v = self.data["inventory"]
        self.assertEqual(v["count"], self.inv["artifact_count"])
        self.assertEqual(v["verified"], self.inv["backup_reconciliation"]["complete_archive_sha256_matches"])
        self.assertEqual(v["bytes"], self.inv["total_compressed_bytes"])
        self.assertEqual(v["reassembled"], self.inv["backup_reconciliation"]["split_archive_reassembly_verified"])

    def test_comparison_and_links(self):
        c = self.data["comparison"]
        self.assertEqual([r[0] for r in c["rows"]], [1,3,6,9,12])
        self.assertTrue(all(len(r) == len(c["series"])+1 and all(x >= 0 for x in r) for r in c["rows"]))
        for name in ("index.html", "model-lab.html"):
            self.assertIn('href="research-center.html"', (ROOT / "docs" / name).read_text(encoding="utf-8"))
        self.assertTrue((ROOT / "docs/research-center.html").is_file())

if __name__ == "__main__":
    unittest.main()
