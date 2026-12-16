# Release 1 test cases (R1-01 to R1-29)

Source: *Project360_R1_Manual_Upload_Test_Cases.docx* (run 15 Dec 2026). Each case is automated in
`backend/tests/test_r1_acceptance.py` as `test_r1_NN_*`, using the files in `samples/`.

**Invented names.** The demo uses made-up clients. Where the doc says the telecom client, read
**Vertex Telecom UK** (client names *Vertex Group*, *VXS*; SOWs `SOW-VRTX-2026-000x`; job codes `VX-…`).
Northbridge Bank is unchanged (`SOW-NBK-2026-0002`).

| Case | Test | Login | Expected (as automated) |
|---|---|---|---|
| R1-01 | Admin adds a user | admin | 8 demo users; Test User One saved as pmo, SOW Lead, Active |
| R1-02 | Menu follows role | sales | No Delivery & Billing; dashboard pipeline only (£945,300 open, 75% win rate) |
| R1-03 | Rate card, then again | finance | `12 rows read · 12 created · 0 updated · 0 unchanged · 0 skipped · 12 with no day cost yet`; second time 12 unchanged |
| R1-04 | Rate card bad rows | finance | 1 created, 9 skipped, each with row and reason |
| R1-05 | Wrong rate card | finance | Refused: needs Class, Role, Location, Currency and Day Rate … Missing: Role, Location, Currency, Day Rate. Nothing saved |
| R1-06 | FX rates | finance | Listed; Add FX rate works |
| R1-07 | Employees with day costs | sowlead | TST1001–TST1004 added; Deepa Shah Inactive |
| R1-08 | Client names; duplicate refused | sowlead | `'Vertex Group' is already a client name for Vertex Telecom UK` |
| R1-09 | Job-code map | sowlead | 6 rows · 5 new · 1 updated · 0 skipped; 1 held (Arjun Das, VX-INFRA-SUPPORT, 27 Nov) |
| R1-10 | Job-code bad rows | sowlead | 1 new, 7 skipped: no Job, unknown SOW, unknown client, other account's SOW, rate 'abc', rate −100, duplicate |
| R1-11 | Wrong job-code file | sowlead | Refused: `Missing column(s): SOW …`. Nothing saved |
| R1-12 | Holidays | sowlead | `5 rows · 4 new · 1 updated` |
| R1-13 | Holiday bad rows, wrong file | sowlead | 7 rows · 1 new · 6 skipped, **all six listed** (Bug 3 fixed); wrong file refused: `Expected columns Location, Date and Name.` |
| R1-14 | Leave | sowlead | `5 rows · 10 new · 0 updated` (half day, 4-day range, email match, range skipping 28 Dec) |
| R1-15 | Leave bad rows, wrong file, lists | sowlead | 13 rows · 1 new · 12 skipped, **all twelve listed**; wrong file refused; lists show 2027 holidays and December leave |
| R1-16 | CTR, one row per day | sowlead | `9 lines · 9 new · 0 updated · 1 with unknown staff (TST1099)` |
| R1-17 | CTR, one column per day | sowlead | `8 lines · 8 new · 0 updated · 0 with unknown staff` |
| R1-18 | Bad date, wrong CTR | sowlead | `Unrecognised date: 2026-12-32`; `No timesheet rows found. Expected columns like Staff Name, Employee ID …`. Nothing loaded |
| R1-19 | Zoho Analytics timelog | sowlead | 3 people · 5 job lines · 11.00 days (Approved 9.50, Pending 0.50, Not Submitted 1.00) · 07–11 Dec · both accounts · 1 row skipped (totals) |
| R1-20 | Timelog bad rows | sowlead | 2 people · 2 days · 5 skipped (no Status, 'x', no days, no Emp ID, totals) · 1 unknown staff; **all listed** |
| R1-21 | Hours instead of days | sowlead | Refused: `Row 2: TST1003 has 8 on 14-Dec-2026. The values look like hours, not days …` |
| R1-22 | Signed-off month; no day columns | sowlead | `November 2026 is signed off for Vertex Telecom UK (SOW Lead Reviewed); reopen it first. Nothing was uploaded.`; `The timelog file has no day columns (headers like 01-Dec-2026).` |
| R1-23 | December list | sowlead | Asha, Ben, Chitra listed; not-approved days in amber; mapped to SOWs |
| R1-24 | Finance cannot upload | finance | `Requires role: pmo`; job codes read-only |
| R1-25 | Build December | sowlead | Draft with forecast 108, actual, invoiceable, exceptions; **panel shows the new figures at once** (Bug 1 fixed) |
| R1-26 | Exceptions | sowlead | In CTR, not on roster: Asha Menon, Ben Carter, Dev Kapoor; Days not approved: Ben (Not Submitted 1), Asha (Pending 0.5). Known issue 6 fixed: job-code rates count |
| R1-27 | Three sign-off levels | sowlead, pmolead, pmohead | SOW Lead signs; SOW Lead refused at next level: `'PMO Lead Reviewed' must be done by: PMO Lead, PMO Head`; PMO Lead, then PMO Head → Approved |
| R1-28 | Approved month locked | pmohead | `December 2026 is signed off for Vertex Telecom UK (Approved); reopen it first. Nothing was uploaded.` |
| R1-29 | Audit log | admin | Newest first: logins, build, three sign-offs with status, uploads with file and counts, client names and employees added |

Exact figures differ from the doc's screenshots (those came from the team's own data); the rules and messages are the same.
