# Polar data acquisition deferred — 2026-12-11

WSO and HMI are optional candidates, not prerequisites for the first geomagnetic storm model.
- [HMI attempt 2](https://github.com/abdullahkilic-creator/gunes-tezi/actions/runs/48675610829): 2010 and 2011 DRMS queries timed out, 0/16 years retrieved, WSO unapproved. Only a diagnostic artifact (611 bytes compressed) was produced; no scientifically usable polar measurements.
- Retire the automatic polar-fields workflow. Preserve the acquisition script, prior commits and documented failure evidence; do not substitute zero values. Revisit via a verified source and calibration if necessary.
- Retain [CATCH repair run](https://github.com/abdullahkilic-creator/gunes-tezi/actions/runs/48672309154): its failure flag reflects WSO, but the artifact contains 707 CATCH rows.
- Retain [extended archives run 2](https://github.com/abdullahkilic-creator/gunes-tezi/actions/runs/48670394934): 45 annual OMNI files, 1536 DONKI responses and 35 core files already saved; report jobs still in progress or queued at inspection.
- Extended archives run 1 (48670204768) produced no jobs and no artifacts. The corrected run supersedes it.
No data, scientific result or original thesis source is deleted. Raw acquisition artifacts remain subject to their retention period.
