# Additional science archives — data acquisition (2026-12-11)

This is an acquisition pass; nothing is merged or trained automatically. A green acquisition job means the collector ran, not that every source was retrieved. Inspect each incrementally written manifest for per-file status, hashes, actual coverage and gaps. Preserve raw artifacts before their 30-day expiry. Historical cutoff remains 2025-12-31; later record revisions are marked retrospective, not historical as-issued inputs.

| Package | Verified provider reference | Intended acquisition/use |
|---|---|---|
| NASA MSAFE | https://www.nasa.gov/solar-cycle-progression-and-forecast/archived-forecast/ | Provider-listed forecast text tables since March 1999 (SSN/Ap and F10.7/Ap); retain forecast origin and version; no use as observed outcomes. Some source file naming/coverage may differ. |
| RGO/USAF/NOAA | https://solarscience.msfc.nasa.gov/greenwch.shtml | 1874–2013 raw ZIP and derived daily/monthly/north/south area files. Raw series is not homogeneous after 1976; derived series applies 1.4 correction. Missing daily values marked -1. |
| McIntosh | https://www.ncei.noaa.gov/products/space-weather/legacy-data/solar-chromosphere ; DOI 10.7289/V5765CCQ | All provider-listed Level3 FITS in classic/CH-only directories, not duplicate GIFs. Completed classic maps 1954–2017, selected later maps; no claim every rotation exists. Map composition uses entire rotation; release availability matters. |
| Mount Wilson polar faculae | https://uksolphys.org/general-news/a-century-of-calibrated-and-original-mount-wilson-polar-faculae-data-available-for-download/ | 1906–2007 proxy; authors' data page access attempted. Pending if inaccessible or only binary format. |
| WIND/WAVES | https://stereo-ssc.nascom.nasa.gov/pub/ins_data/swaves/cdaw/ ; DOI 10.48322/x37m-hj35 | Type II burst/CME catalog and definitions. |
| CfA and SHARP | https://lweb.cfa.harvard.edu/shocks/ ; https://sharp.fmi.fi/shock-database/ | CfA direct data link discovery; SHARP entire CSV (all spacecraft; not all near Earth). SHARP required acknowledgment: "The shock parameters were obtained from https://sharp.fmi.fi/shock-database/ and developed in the SHARP project, funded by the European Union under grant agreement number 101004131." |
| Yermolaev SW types | https://doi.org/10.1029/2021JA029618 | 1976–2020 paper-described catalog, attempt official IKI host; no insecure substitution or fabricated download. |
| HELIO4CAST ARRCAT | https://www.helioforecast.space/arrcat ; DOI 10.6084/m9.figshare.12271292 | Model-derived arrival times/speeds, not actual arrivals; retain version and contact authors regarding publication. |
| NOAA RSTN | https://www.ncei.noaa.gov/products/space-weather/legacy-data/solar-radio-datasets | Historical fixed-frequency, type II and spectral reports (text only); actual listed files. |
| Solar Orbiter IRFU | https://doi.org/10.5281/zenodo.14001054 | Version 2 shock list, published MD5 checked. Observations at spacecraft location, not Earth storm labels. |
| OMNI2 enrichment | https://omniweb.gsfc.nasa.gov/html/ow_data.html | Extract AE/AL/AU/PCN, magnetic variability, alpha ratio, beta, Mach numbers, proton flux, Lyman-alpha from original 63-year artifact. Do not fetch again. Check every raw annual SHA against original manifest. Proton flux requires flag 6; missing periods remain missing. |

The collector bounds directory traversal to explicit provider listings, avoids bulk raw image duplications and preserves partial acquisitions. Mount Wilson/CfA/IKI may need separate provider access or permission; binary source links not selected in this pass are recorded for review. Raw catalog counts do not establish independent event count, causal availability, or model accuracy. 

## Verified run — 2026-12-11 (v2 extractor)

The v2 extractor was executed end to end against artifact 16466001421: exit 0, 63 years, 552,264 hours, 756 months, annual SHA-256 verified. Field coverage is uneven and is not a uniform product; see [audit verification](../audit-verification-2026-12-11.md#1-omni2-additional-variable-extractor-v2). Proton channels are effectively empty under the current flag-6 policy because no acquired hour carries flag 6, and Lyman-alpha is absent from the 55-column files. Treat both as open decisions before any use of these columns.
