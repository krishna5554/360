# R1 test data pack (invented)

Rebuild with `python samples/make_samples.py`. Run the cases in order on fresh demo data
(`bash scripts/start-dev.sh --reset`). Expected results are in `docs/r1-test-cases.md`.

| File | Used in | Upload from |
|---|---|---|
| 00_employees_to_add.csv | R1-07 (typed in) | Admin → Employees → Add employee |
| 01_rate_card_*.{xlsx,csv} | R1-03 to R1-05 | Admin → Rate card → Upload rate card (finance) |
| 02_client_aliases_to_add.csv | R1-08 (typed in) | Admin → Client names |
| 03_job_code_map_*.{xlsx,csv} | R1-09 to R1-11 | Timesheets & recon → Job code mapping |
| 04_holidays_*.{csv,xlsx} | R1-12, R1-13 | Timesheets (CTR) → Upload holidays |
| 05_leaves_*.{xlsx,csv} | R1-14, R1-15 | Timesheets (CTR) → Upload leave |
| 07_ctr_hours_*.{csv,xlsx} | R1-16 to R1-18, R1-24 | Timesheets (CTR) → Upload timesheets |
| 08_timelog_*.csv | R1-19 to R1-22, R1-28 | Timesheets (CTR) → Upload timesheets |
