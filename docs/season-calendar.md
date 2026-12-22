# 2027 S1 / S2 separation

- S1: `2027-s1-mon-sun-v1` — 2026-09-26 through 2026-11-15 (observed S1 range; verify any later official corrections before expanding it).
- S2: `2027-s2-mon-sun-v1` — 2026-12-04 through 2027-01-16, official calendar: https://www.pokemon-card.com/event/championshipseries/?information=city.
- S2 W01 is 2026-11-30–12-06; W07 is 2027-01-11–01-17. Only dates inside the season enter either week. The previous week is computed separately within the same calendar.
- The collector still publishes a cumulative mixed feed with a legacy season label. We validate its original counts and hashes before constructing read-only date-scoped city/ledger views; linked deck rows and classification rules are reused by the existing engine. Do not delete raw records or treat the index count as a season total. Physical collector separation is a separate migration.
- S1 FINAL, existing report paths, legacy calendar outputs and forecast logs are immutable. S2 deliveries are INTERIM only; this change does not authorize FINAL or create S2 forecasts.
- Scheduled weekly workflow selects S2; run manually for historical S1 with its explicit calendar and valid closed week. The current pointer is scoped to each calendar and cannot be rolled back to an older week. Existing answer_index/current.json is untouched.

```sh
python -m analysis.weekly_delivery --calendar 2027-s2-mon-sun-v1 --week W03 --publish-current
```

Use `data/analysis/weekly_deliveries/2027-s2-mon-sun-v1/current.json` then summary/report JSON rather than downloading the full large deck database. If nationwide official coverage is unverified, output stays INTERIM/WARN. The classifier is unchanged; S2 card-pool taxonomy gaps are to be reviewed, not filled by guessing.
