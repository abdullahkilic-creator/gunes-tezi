"""Audit retrospective features against explicit availability timestamps."""
import pandas as pd

def validate_availability(frame, origin_col="origin", available_col="available_at"):
    origin = pd.to_datetime(frame[origin_col], utc=True, errors="raise")
    available = pd.to_datetime(frame[available_col], utc=True, errors="raise")
    if origin.isna().any() or available.isna().any():
        raise ValueError("Unknown release time: feature not approved for operational use")
    if (available > origin).any():
        raise ValueError("Look-ahead leakage")
    return True

def validate_feature_names(names):
    forbidden = ("centered", "centred", "duzlestirilmis", "smoothed")
    if any(any(token in str(name).lower() for token in forbidden) for name in names):
        raise ValueError("Centered/smoothed series requires a separate verified availability design")
    return True
