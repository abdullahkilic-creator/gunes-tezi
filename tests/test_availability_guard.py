import sys
import unittest
from pathlib import Path
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from availability_guard import validate_availability, validate_feature_names

class AvailabilityTests(unittest.TestCase):
    def test_availability(self):
        self.assertTrue(validate_availability(pd.DataFrame({"origin":["2020-02-01"],"available_at":["2020-01-31"]})))
        for date in ["2020-02-02",None]:
            with self.assertRaises(ValueError):
                validate_availability(pd.DataFrame({"origin":["2020-02-01"],"available_at":[date]}))
    def test_names(self):
        self.assertTrue(validate_feature_names(["sn_raw","f107_lag1"]))
        with self.assertRaises(ValueError):
            validate_feature_names(["sn_centered"])

if __name__=="__main__":
    unittest.main()
