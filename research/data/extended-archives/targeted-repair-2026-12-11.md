# Targeted repair and documented source gaps — 2026-12-11

Existing raw artifacts must be preserved, including partial results. This repair is deliberately separate from active download jobs; it does not rerun full archives, delete failed runs, or modify their original manifests.

| Source | Verified observation | Disposition |
|---|---|---|
| CATCH | Prior provider returned 404; alternative VizieR archive recovered 707 candidate rows. Preserved artifact 16469268482 (run 48677225577). | Recheck complete original ZIP and extracted table SHA256; no duplicate download. |
| WSO polar fields | Repeated TLS errors; HMI alternative DRMS timed out. | Deferred, not recovered. No disabling TLS validation, no synthetic replacement. |
| NOAA SRS 1996–2005 | 3271/3272 attempted files retrieved. Montana State University mirror also lists 20040922SRS.txt as 0 bytes. | Retry original exact file and institutional mirror; unresolved date stays missing if both are empty. |
| NOAA geomag forecast | 866 retrieved of 883 attempted units. Units include absent months, not merely files. NCEI declares start 11/2022; Jan–Oct 2022 are outside that archive. Sep–Dec 2023 and Jan–Feb 2024 not listed; Sep 2024 directory empty at audit. | Recheck only seven post-start months. Do not mislabel other forecast products as the same series or treat missing forecasts as zero. |
| WIND/WAVES description | NASA directory lists a ~29 KiB description; previous script incorrectly required >=50 KB, appropriate for the full event table but not the description. | Validate as documentation. |
| SHARP | Provider advertises 6112 mixed shock records; previous strict comma parser failed. | Try delimiter-aware CSV with date and spacecraft checks, then provider XML. Do not approve all shock types as Earth-directed interplanetary events. |
| OMNI additional variables | v2 repair completed; 63 years, 552264 calendar hours, 756 months and per-year source hash checks. | Keep original and repair histories; scientific field validation pending. |

Sources:
- https://www.ncei.noaa.gov/products/space-weather/partners/swpc-products-and-data
- https://solar.physics.montana.edu/takeda/NOAA_reports/archive/2004/2004_SRS/
- https://www.ngdc.noaa.gov/stp/space-weather/swpc-products/daily_reports/geomag_forecast/2022/
- https://www.ngdc.noaa.gov/stp/space-weather/swpc-products/daily_reports/geomag_forecast/2023/
- https://www.ngdc.noaa.gov/stp/space-weather/swpc-products/daily_reports/geomag_forecast/2024/
- https://www.ngdc.noaa.gov/stp/space-weather/swpc-products/daily_reports/geomag_forecast/2024/09/
- https://stereo-ssc.nascom.nasa.gov/pub/ins_data/swaves/cdaw/
- https://sharp.fmi.fi/shock-database/

The targeted manifest distinguishes retrieved files, provider coverage gaps, invalid responses and deferred sources. A completed audit does not mean all missing scientific data were recovered. Preserve all original and repair artifacts before expiry.
