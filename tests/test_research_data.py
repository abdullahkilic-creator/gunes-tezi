import unittest
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from build_research_dataset import storm_day_bounds, monthly_mean, legacy_snapshot, ROOT

class DataTests(unittest.TestCase):
    def test_missing_is_not_zero(self):
        t=pd.date_range("2000-01-01",periods=24*3,freq="h")
        x=pd.Series(0.0,index=t)
        x.iloc[24]=np.nan
        x.iloc[48]=np.nan
        x.iloc[49]=-120
        out=storm_day_bounds(x,-100)
        self.assertEqual(out.lower.tolist(),[0,0,1])
        self.assertEqual(out.upper.tolist(),[0,1,1])
        self.assertEqual(out.unknown.tolist(),[0,1,0])

    def test_exact_threshold(self):
        t=pd.date_range("2000-01-01",periods=24,freq="h")
        x=pd.Series(-100.0,index=t)
        out=storm_day_bounds(x,-100)
        self.assertEqual(out.lower.iloc[0],1)
        self.assertEqual(out.upper.iloc[0],1)

    def test_coverage(self):
        t=pd.date_range("2000-01-01",periods=24*31,freq="h")
        x=pd.Series(1.0,index=t)
        x.iloc[:100]=np.nan
        out=pd.DataFrame(index=pd.PeriodIndex(["2000-01"],freq="M"))
        monthly_mean(x,"value",out)
        self.assertTrue(pd.isna(out.value.iloc[0]))
        self.assertLess(out.value_coverage.iloc[0],0.9)

    def test_legacy(self):
        f=legacy_snapshot(ROOT/"data/tez_verisi.json")
        self.assertEqual(len(f),312)
        self.assertEqual(f.mx_legacy.sum(),6282)
        self.assertEqual(f.legacy_storm100_days.sum(),170)

if __name__=="__main__":
    unittest.main()
