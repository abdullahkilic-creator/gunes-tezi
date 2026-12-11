import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from forecast_validation import radius, count_interval, interval_metrics, assert_nested_counts

class ForecastValidationTests(unittest.TestCase):
    def test_finite_sample_radius(self):
        self.assertEqual(radius([0,1,2,3,4], [0]*5), (4.,5,5))
        with self.assertRaises(ValueError):
            radius([1], [0])

    def test_count_bounds(self):
        lo, hi = count_interval([1.2, 5.5], 2)
        np.testing.assert_array_equal(lo,[0,3])
        np.testing.assert_array_equal(hi,[4,8])

    def test_metrics(self):
        self.assertEqual(interval_metrics([1,5],[0,0],[2,2]), 
                         {"n":2,"coverage":.5,"mean_width":2.,"interval_score":17.})

    def test_nested(self):
        assert_nested_counts([4],[2],[1],[3],[1])
        with self.assertRaises(ValueError):
            assert_nested_counts([1],[2],[0],[3],[1])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            radius([np.nan],[1])
        with self.assertRaises(ValueError):
            interval_metrics([1],[2],[0])
        with self.assertRaises(ValueError):
            assert_nested_counts([1.5],[1],[0],[3],[1])

if __name__ == "__main__":
    unittest.main()
