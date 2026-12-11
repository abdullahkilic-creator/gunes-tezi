"""Forecast interval utilities for the preregistered historical protocol."""
import math
import numpy as np

def radius(y, prediction, alpha=.2):
    """Split-calibration radius; no exchangeability guarantee for time series."""
    y, prediction = np.asarray(y, float), np.asarray(prediction, float)
    if y.ndim != 1 or y.shape != prediction.shape or not len(y):
        raise ValueError("Calibration arrays must be nonempty, aligned vectors")
    if not 0 < alpha < 1 or not np.isfinite(y).all() or not np.isfinite(prediction).all():
        raise ValueError("Invalid calibration inputs")
    n = len(y)
    k = math.ceil((n + 1) * (1 - alpha))
    if k > n:
        raise ValueError("Insufficient calibration observations")
    return float(np.sort(np.abs(y - prediction))[k-1]), n, k

def count_interval(prediction, q):
    p = np.asarray(prediction, float)
    if not np.isfinite(p).all() or np.any(p < 0) or not np.isfinite(q) or q < 0:
        raise ValueError("Invalid count forecasts")
    return np.maximum(0, np.floor(p-q)), np.ceil(p+q)

def interval_metrics(y, lower, upper, alpha=.2):
    y, lower, upper = (np.asarray(x, float) for x in (y, lower, upper))
    if y.ndim != 1 or y.shape != lower.shape or y.shape != upper.shape or not len(y):
        raise ValueError("Evaluation arrays must be nonempty and aligned")
    if not 0 < alpha < 1 or not all(np.isfinite(x).all() for x in (y, lower, upper)) or np.any(upper < lower):
        raise ValueError("Invalid intervals")
    width = upper-lower
    score = width + 2/alpha*(np.maximum(lower-y,0)+np.maximum(y-upper,0))
    return {"n":len(y), "coverage":float(np.mean((y>=lower)&(y<=upper))),
            "mean_width":float(np.mean(width)), "interval_score":float(np.mean(score))}

def assert_nested_counts(mx, x, x10, storm100, storm250):
    arrays = [np.asarray(a, float) for a in (mx,x,x10,storm100,storm250)]
    if any(a.shape != arrays[0].shape or not np.isfinite(a).all() or np.any(a<0) or np.any(a!=np.floor(a)) for a in arrays):
        raise ValueError("Invalid simulated counts")
    mx,x,x10,s100,s250=arrays
    if np.any(x10>x) or np.any(x>mx) or np.any(s250>s100):
        raise ValueError("Nested event counts violated")
