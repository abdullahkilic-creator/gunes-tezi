import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import extract_omni_additional_v2 as omni  # noqa: E402


def build_year(year: int, width: int = 55, hours: int = 744, flag: int = 0) -> bytes:
    """Synthetic OMNI2 annual file with a complete January."""
    rows = []
    for hour_index in range(hours):
        day = hour_index // 24 + 1
        hour = hour_index % 24
        values = ["0.000"] * width
        values[0] = str(year)
        values[1] = str(day)
        values[2] = str(hour)
        values[41] = "12.0"  # word 42, AE
        values[45] = "3.5"  # word 46, proton >10 MeV
        values[48] = str(flag)  # word 49, proton quality flag
        if width > 55:
            values[55] = "0.5"  # word 56, Lyman-alpha
        rows.append(" ".join(values))
    return ("\n".join(rows) + "\n").encode()


def build_zip(path: Path, year: int, raw: bytes) -> None:
    manifest = {"sources": {f"omni2_{year}.dat": {"sha256": hashlib.sha256(raw).hexdigest()}}}
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("manifest.json", json.dumps(manifest))
        z.writestr(f"raw/omni2_{year}.dat", raw)


class ParseYearTest(unittest.TestCase):
    def test_short_records_keep_missing_appended_words_null(self):
        frame = omni.parse_year(build_year(2000), 2000)
        self.assertEqual(len(frame), 8784)
        self.assertTrue(frame["lyman_alpha_w_m2"].isna().all())
        self.assertEqual(float(frame["ae_nt"].iloc[0]), 12.0)

    def test_full_width_records_parse_appended_words(self):
        frame = omni.parse_year(build_year(2000, width=57), 2000)
        self.assertEqual(float(frame["lyman_alpha_w_m2"].iloc[0]), 0.5)

    def test_proton_channels_require_quality_flag_six(self):
        contaminated = omni.parse_year(build_year(2000, flag=0), 2000)
        clean = omni.parse_year(build_year(2000, flag=6), 2000)
        self.assertTrue(contaminated["proton_gt10_mev"].isna().all())
        self.assertEqual(float(clean["proton_gt10_mev"].iloc[0]), 3.5)

    def test_unexpected_record_width_is_rejected(self):
        with self.assertRaises(ValueError):
            omni.parse_year(build_year(2000, width=54), 2000)


class ExtractTest(unittest.TestCase):
    def test_single_year_extraction_writes_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            archive = tmp_path / "omni.zip"
            build_zip(archive, 2000, build_year(2000))
            out = tmp_path / "out"
            record = omni.extract(archive, out, years=range(2000, 2001))

            self.assertTrue((out / "monthly_additional.csv").exists())
            self.assertTrue((out / "hourly_additional.csv.gz").exists())
            self.assertEqual(record["source_years"], 1)
            self.assertEqual(record["calendar_hours"], 8784)

            monthly = pd.read_csv(out / "monthly_additional.csv")
            self.assertEqual(len(monthly), 12)
            january = monthly[monthly["month"] == "2000-01"].iloc[0]
            self.assertTrue(np.isfinite(january["ae_nt_mean"]))
            self.assertTrue(np.isnan(january["proton_gt10_mev_mean"]))
            self.assertEqual(float(january["lyman_alpha_w_m2_coverage"]), 0.0)

    def test_source_hash_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            archive = tmp_path / "omni.zip"
            manifest = {"sources": {"omni2_2000.dat": {"sha256": hashlib.sha256(b"other").hexdigest()}}}
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("manifest.json", json.dumps(manifest))
                z.writestr("raw/omni2_2000.dat", build_year(2000))
            with self.assertRaises(ValueError):
                omni.extract(archive, tmp_path / "out", years=range(2000, 2001))


if __name__ == "__main__":
    unittest.main()
