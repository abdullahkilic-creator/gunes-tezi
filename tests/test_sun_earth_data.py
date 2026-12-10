import sys
import tempfile
import unittest
from pathlib import Path
import pandas as pd
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from build_sun_earth_dataset import parse_year, aggregate, FIELDS, FILL

class TestSunEarth(unittest.TestCase):
    def test_fill_and_coupling(self):
        rows=[]
        for hr,bz in [(0,-10),(1,999.9),(2,5)]:
            row=[0.0]*51
            row[:3]=[2000,1,hr]
            for i,k in FIELDS.items():
                if k in FILL:
                    row[i]=FILL[k]
            row[16]=bz
            row[24]=500
            row[40]=-120 if hr==0 else 0
            rows.append(row)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"omni.dat"
            pd.DataFrame(rows).to_csv(p,sep=" ",header=False,index=False)
            f=parse_year(p,2000)
        self.assertEqual(len(f),8784)
        self.assertEqual(f.vbs_mv_m.iloc[0],5)
        self.assertTrue(pd.isna(f.vbs_mv_m.iloc[1]))
        self.assertEqual(f.vbs_mv_m.iloc[2],0)
        self.assertTrue(pd.isna(f.south_bz5.iloc[1]))
        self.assertTrue(pd.isna(f.dst_nt.iloc[3]))
        d=aggregate(f.iloc[:48],"D")
        self.assertEqual(d.storm100_days_lower.tolist(),[1,0])
        self.assertEqual(d.storm100_days_upper.tolist(),[1,1])
        self.assertTrue(pd.isna(d.storm100_days.iloc[1]))
        self.assertTrue(pd.isna(d.speed_kms_mean.iloc[0]))

if __name__=="__main__":
    unittest.main()
