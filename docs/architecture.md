# Architecture

```
Browser ──> Vite dev server :5173 ──/api──> FastAPI :8000 ──> SQLite (backend/data/p360.db)
            (React UI)                       routers → services → models
```

In Docker the API also serves the built UI, so only port 8000 is used.

## Backend
| Module | Job |
|---|---|
| `app/models.py` | Tables: users, audit log, accounts, client names, deals, employees, rate card, billing entities, FX, budgets, SOWs, roster, job-code map, holidays, leave, timesheet lines, reconciliations, reviews |
| `app/security.py` | PBKDF2 password hashes, JWT bearer tokens (12 h), `require_roles()` |
| `app/services/tabular.py` | Reads CSV/XLSX with spreadsheet row numbers; date and number parsing |
| `app/services/uploads.py` | Rate card, job-code map, holidays, leave uploads |
| `app/services/ctr.py` | Client CTR (long or wide, hours) and Zoho Analytics timelog (days) |
| `app/services/mapping.py` | Matches timesheet lines to SOWs through the job-code map; holds lines in locked months |
| `app/services/recon.py` | Builds the monthly snapshot (forecast, actual, invoiceable, six exception lists) and sign-off |
| `app/seed.py` | Invented demo data, loaded on first start or by reset |

## Reconciliation
For one account and month:
- **Forecast mandays** = roster forecast days for the account's SOWs.
- **Actual mandays** = days of timesheet lines mapped to those SOWs (any status).
- **Invoiceable** = approved days × day rate (job-code rate, else the person's roster rate).
- **Exceptions**: timesheet defaulters, unmapped job codes, days not approved, on roster but missing from the CTR, in the CTR but not on the roster, days with no SOW rate.

The snapshot is stored on the reconciliation, so a signed-off month keeps the figures that were signed. Rebuilding is allowed only in Draft and returns the new snapshot, which the UI shows straight away (Bug 1).

## Frontend
- `src/nav.js` — menu groups and which roles see them.
- `src/auth.jsx` — sign-in state and `can(user, action)`.
- `src/components/UploadButton.jsx` — upload + persistent result panel listing every bad row (Bug 3).
- `src/pages/Timesheets.jsx` — reconciliation, CTR, roster, job codes, holidays and leave.
