# Audit verification — 2026-12-11

Read-only checks performed against branch `research/audit-remediation` (9e3a8e1). Nothing in the original thesis results, notebooks, data candidates or published site was modified. This note records what was executed, what the output was, and what remains a decision rather than a fix.

## 1. OMNI2 additional-variable extractor (v2)

Command: `python scripts/extract_omni_additional_v2.py --zip <artifact 16466001421>.zip --out omni-extra`

- Result: exit 0, 33 s wall clock, output `hourly_additional.csv.gz`, `monthly_additional.csv`, `manifest.json`.
- 63 source years, 552,264 calendar hours, 756 months, `raw_annual_sha256_verified: true`.
- The original failure (`ValueError: Usecols do not match columns, columns expected but not found: [55]`) is resolved: v2 reads the full record, accepts width 55/56/57 and reindexes missing appended words to null instead of raising.
- The extractor was split into `parse_year` and `extract` with an optional `--years` range so it can be tested. Re-running the refactored script on the same artifact produced byte-identical `monthly_additional.csv`, `hourly_additional.csv.gz` (decompressed) and `manifest.json`; behaviour is unchanged.

### Coverage caveat found during verification

Effective monthly coverage of the new fields is uneven and must not be read as uniform:

| Field group | Months with a value (of 756) |
|---|---|
| sigma_bmag_nt, sigma_bvec_nt | 417, 429 |
| alpha_proton_ratio, plasma_beta, alfven_mach | 299, 366, 382 |
| ae_nt | 715 |
| pcn, al_nt, au_nt | 599, 679, 679 |
| proton_gt1..gt60_mev | 3 (each) |
| lyman_alpha_w_m2 | 0 |

Cause of the proton result: the extractor keeps only hours whose word-49 flag equals 6 ("no channel contaminated"). In the acquired 55-column archive no hour carries flag 6; valid >10 MeV flux hours carry flag -1 ("not checked"), e.g. 6,984 h in 1996, 8,783 h in 2012. Following the documented policy therefore discards nearly all real proton measurements. This is a policy decision, not a crash: either accept the empty series and document it, or admit flag -1 with an explicit limitation. Lyman-alpha is absent because the acquired files end at word 55.

## 2. Site data chain

`docs/index.html` embeds the full dataset in `<script type="application/json" id="veriJson">`. Compared element by element with `data/tez_verisi.json`: 16 top-level keys, 0 differences. The duplication is a maintenance risk, not a current divergence; `tests/test_site_data_sync.py` now fails if the two drift apart.

## 3. 1996–1999 flare gap

`research/data/candidate/monthly_candidate.csv`: `mx_legacy` and `x_legacy` are null for all 48 months of 1996-01…1999-12, with no zeros, and complete from 2000-01. The "do not replace with zero" gate is being respected.

## 4. Test suite

`python -m unittest discover -s tests`: all pass on Python 3.13 with numpy 2.5.5 / pandas 3.1.2 (newer than the pinned versions). `tests/test_extract_omni_additional.py` now covers the v2 extractor: short-record nulls, full-width Lyman-alpha parsing, the flag-6 proton gate, width rejection, a single-year end-to-end run and source-hash mismatch. The default 1963–2025 calendar assertion is still exact; only subset runs use a computed hour count.

## 5. Notebook 12 static check

The joint-sampling cell was reviewed rather than executed: running it needs the Drive parquet inputs. Its dependencies (`fl`, `gun`, `sep`, `SEP_SON`, `oran`, `YOL`, `rng`) are all defined in earlier cells, every code cell compiles, and the conditional-child counts use the same units as their parents. The `nadir` dictionary rebuilt with `None` values was replaced by a plain list of rare-event names, which is what the reporting loops actually iterate over.

## Open decisions (not fixed here)

1. Proton flag policy for the OMNI extraction (see 1).
2. Whether the v2 extractor should run on a branch once, since `additional-science.yml` still triggers only on `main`.
3. Interval coverage, the 2027 count discrepancy and the 48-month flare gap require data and model runs; no numbers were produced here.
