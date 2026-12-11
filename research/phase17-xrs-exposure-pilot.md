# Phase 17 — XRS-B valid-minute exposure pilot (2026-12-11)

Retrospective source audit, not a forecast experiment. Original archive: Tunahan İnci; source: NOAA NCEI GOES science-quality XRS avg1m. See the [NOAA GOES 8–15 XRS readme](https://data.ngdc.noaa.gov/instruments/solar-space-observing/particle-detectors/sem/goes/access/science/xrs/GOES_1-15_XRS_Science-Quality_Data_Readme.pdf), 28 October 2025, sections 5 and 7 and Table 10. [NOAA data landing page](https://www.ncei.noaa.gov/products/goes-1-15/space-weather-instruments).

## Scope and reproducibility

The original private avg1m folder contains 74 GOES-10 daily files and 12 GOES-14 daily files. All 12 paired dates (2009-09-19–29 and 2009-12-01) were selected, not a random sample. The 24 input NetCDF files were downloaded and independently hashed; their exact byte sizes and SHA-256 values match Drive metadata (24/24). The archive includes unchanged source files, source manifest, Python code, daily results, summary, run log and package manifest. ZIP CRC and member hashes were checked; Drive readback verified 349,117 bytes and SHA-256 `bbb3a018e0a124310c17ad09a4385205e0e6e22e4c63d28fd0b5d8db0d1f8534`. Private archive: `17 - XRS Dakika Gozlem Kapsami/quality_phase17_xrs_exposure_pilot.zip`. No raw records or private links published.

## Method

Read the HDF5/NetCDF arrays with h5py, validate satellite ID, file date and exact 1440-slot UTC grid (different time origins for GOES-10 and -14). Read per-file flag metadata, require the conservative all-zero quality flag, finite in-range non-fill XRS-B irradiance, positive contributing sample count within the expected range or the documented unknown count fill. Report strict sensitivity requiring known positive counts, and at least 80% of expected high-cadence samples (20 per minute for GOES-10, 30 for GOES-14). Union the valid-minute masks at identical UTC timestamps; never double count overlapping observations. Count longest missing run within each sampled day; no claim about unobserved dates. The first metadata check rejected an unpadded date string in a GOES-10 file; it was normalized with a timestamp parser, while the numeric UTC time-grid assertion remained exact.

## Results

| Metric | Valid minutes | Fraction of 17,280 expected |
|---|---:|---:|
| GOES-10 | 15,324 | 88.68% |
| GOES-14 | 17,170 | 99.36% |
| Both valid | 15,315 | 88.63% |
| At least one valid | 17,179 | 99.42% |
| Neither valid | 101 | 0.58% |
| At least one with known positive contributing samples | 17,174 | 99.39% |
| At least one with ≥80% expected contributing samples | 17,164 | 99.33% |

Eleven sampled days have complete combined coverage under the conservative flag/flux definition. On 2009-12-01, 1,339 minutes have at least one valid observation; the longest missing run is 93 minutes and 101 minutes are missing in total. 337 valid satellite-minute records have unknown contributing-sample count; the strict sensitivity excludes those without known positive counts. This is a valid-minute exposure diagnostic, not validated flare detection sensitivity. It cannot establish the coverage of 1996–1999, any complete month, or the entire 1996–2025 interval.

## Historical availability

File creation metadata in these samples ranges from September 2023 to August 2025. NOAA's 2025-10-28 documentation lists GOES-8–12 science-quality v1.0.0 initial release on 2025-01-08, and GOES-13–15 avg1m v2.2.1 release on 2025-08-28. These exact reprocessed product versions were unavailable at historical 2009 forecast origins. Creation dates are not operational publication timestamps. Historical-as-of validation requires the actual vintages and issue times of operational products or explicitly retrospective labeling. No historical claim can be inferred solely from the physical observation timestamp.

## Decision

The exposure pilot is complete and archived; the observation coverage gate and publication-vintage gate remain open. The existing 48 missing early training labels remain null. The next step is to obtain and audit GOES-8/9/10 minute observations across 1996–1999, respecting documented coverage and satellite overlap, then extend the same method to later satellites and validate detection sensitivity separately. No new model training, forecasts, scientific approval or modification of the original thesis results.
