# Public research center

The independent [Ar-Ge page](../docs/research-center.html) reads `docs/research-status.json` and displays the last reviewed stage summaries. It refreshes archive totals from the public GitHub inventory when available, otherwise labels the reviewed snapshot. Private Drive IDs, URLs, raw records and personal information must not be added.

For every reviewed new stage, update the public registry in the same commit as the research report. Append a unique stage ID with archive SHA-256, result, limitation and approval status (optional report: a relative public research/*.md path), set the update date, refresh the inventory fallback and gates if they changed. Do not copy unreviewed experiment output directly onto the public site. GitHub Pages redeploys site commits. No model retraining is required for UI or summary-only changes; Model Lab triggers remain on notebook, experiment script, dependency, data and workflow changes. Scientific approval and technical checks remain separate.

Validation: run `python -m unittest discover -s tests -p 'test_research_center.py'`. Research status reflects the published registry rather than scanning private Drive automatically.
