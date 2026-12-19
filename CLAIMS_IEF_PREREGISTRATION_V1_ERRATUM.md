# Claims to IEF V1 | Digest-only erratum

Recorded 18 December 2026 at 22:55:55 Singapore time (14:55:55 UTC).

The owner authorized this execution-only correction. The original preregistration remains unchanged and must verify as `91a978327ac5b17fa508a94e8181c5ebb388b678580e8b966b23920e07a18958`.

- Calendar input: `development_cache/dol_claims_archive_calendar_2019warmup_2026-07.csv`.
- Incorrect digest exactly as printed: `3dd1bf707973a1b3a30597252b64c3b867e341c4293fea62753fe4d02f71753e5d47`.
- Correct, owner-approved digest: `3dd1bf707973a1b3a30597252b64c3b867e341c4293fe15be4d02f71753e5d47`.

The initial calendar audit's PowerShell Get-FileHash output recorded the corrected digest at calendar creation, before the preregistration was written. The preflight decision log independently records the same digest and the stopped run. A fresh byte hash matched it again before this erratum was recorded.

No strategy results or performance metrics had been generated or inspected before the correction. The previous preflight stopped on the malformed digest and produced no result file.

No hypothesis, signal, frequency, threshold, execution rule, benchmark, cost assumption, development period, robustness test or success criterion changed.
