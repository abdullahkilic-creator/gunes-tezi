# Phase 16 — Original GOES event catalog reconciliation (2026-12-11)

Original thesis: Tunahan İnci. This is a retrospective data audit, not a forecast experiment.

## Reproducibility and preservation
- Original `flare_final_1996.parquet`: 6,762,687 bytes; SHA-256 `8869c61ae839b87a57d0a2e6dc92d836376792cd992deaac63082271cb6c0e95`.
- Separate rebuild Actions artifact 16472933935: SHA-256 `06bb690f28602a424999684b70d35409f9d24a764e22f649047cd1b8509f2d74`; reference commit fd6b51826b2ece481329c9aa3d89713b167ec023.
- Original calibration CSV SHA-256 `6eb5f1895da246450f16dd2c06be43c49d06039f7e962427cc0d330ba313437f`.
- Private durable archive: `16 - Orijinal GOES Katalog Denetimi/quality_phase16_original_goes_audit.zip` (17,842 bytes, SHA-256 `66ca11c841c204ced198418bce6fb4ac49f5c1a93d5290e996d0ac100e684d41`, Drive readback verified). Contains reader, audit script, run log, summary JSON, monthly counts, column differences, source-vintage comparison, original source metadata checks and package manifest. No private Drive IDs or raw event records published.
- The available runtime lacked a standard Parquet engine and installation failed. A narrow independent decoder for flat optional Snappy Parquet v1 pages was used; it rejects unsupported encodings/layouts. 41/41 assertion checks passed, including three synthetic encoding checks. Full independent standard-engine cross-check remains open.

## Results
| Check | Result |
|---|---:|
| Original and rebuilt rows | 77,789 each |
| Matched representative groups, satellite, UTC peak time and class | 77,789 |
| Peak flux | Exact match |
| Calibrated peak flux and factors | All match, relative tolerance 1e-10, zero absolute tolerance |
| Monthly all/M+X/X catalog detections | 360/360 matched |
| Legacy 2000–2025 M+X/X overlap | 312/312 matched |
| Original raw NOAA Drive size/hash metadata versus original manifest | 12/12 matched |
| Candidate raw member bytes/hash versus its manifest | 12/12 matched |
| Rebuild source bytes versus original manifest | 8/12 identical |
| 1996–1999 all/M+X/X detections | 10,323 / 717 / 46 |
| 1996–2025 M/X detections | 6,553 / 446 |
| Original/candidate location-known rows | 46,035 / 0 |

## Differences and open scientific gates
- GOES-16 and GOES-17 have the same source filenames but different bytes/digests. GOES-18 and GOES-19 have newer end dates and different digests. Preserve both source vintages. Actual historical publication dates remain unverified.
- Two event IDs and start times differ; one end time and integrated flux differ. Background flux differs in 1,200 rows; net flux differs beyond relative tolerance 1e-10 in 1,044 rows. The catalogs are not interchangeable.
- 106 repeated peak timestamps beyond the first, zero duplicate representative group IDs and zero duplicate satellite/event-ID keys. Timestamp collisions are not automatically duplicate physical events; review group-merging rules.
- 10,256 missing end times and integrated flux values in each catalog. Original coordinates must be retained; candidate coordinates are missing.
- There are 15 early months with zero M+X catalog detections and 31 with zero X detections; catalog counts cannot prove continuous valid observation coverage.
- Keep the existing training candidate's 48 missing early months unchanged until coverage and label approval. Retrospective S4 calibration is not historical-as-of operational calibration. No new model training, independent held-out scores or site changes; standard-reader cross-check remains open.

## Next gate
Use verified original source vintages, independently inspect the Parquet schema/records with a standard engine, review event grouping and compare continuous XRS observation coverage and historical issue timestamps before approving operational training features. The archived retrospective counts may be inspected separately but must not silently replace missing labels.
