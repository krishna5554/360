# Project 360 — guide for Claude Code

Lead-to-cash app for Sandhata: deal → PMO → SOW → PO → timesheets → reconciliation → invoice → P&L.
Release 1 (this code) covers reference data, uploads, the CTR / timelog import, monthly reconciliation and three-level sign-off.

## Stack
- `backend/` — Python 3.12, FastAPI, SQLAlchemy 2 (SQLite in `backend/data/p360.db`), openpyxl. Port 8000.
- `frontend/` — React 18 + Vite 5, react-router, recharts, plain CSS (`src/styles.css`). Port 5173, proxies `/api` to 8000.
- `samples/` — invented R1 test files, rebuilt by `python samples/make_samples.py`.

## Commands
- Start: `bash scripts/start-dev.sh` (add `--reset` for fresh demo data)
- Tests: `bash scripts/test.sh` (pytest; `-k r1_` for the acceptance suite)
- Reset demo data: `bash scripts/reset-demo.sh`
- Frontend build check: `npm --prefix frontend run build`

## How we work (agents)
1. **planner** turns a story / test case / bug into a plan.
2. **test-writer** adds the pytest cases first (expected results copied from `docs/r1-test-cases.md`).
3. Implement until `bash scripts/test.sh` is green.
4. **reviewer** reviews the diff against `REVIEW.md` before a PR.
5. **excel-analyst** handles new spreadsheet formats and sample files.

## Rules that must not break
- Roles: admin, management, sales, pmo, finance. Every write endpoint uses `require_roles(...)`; admin always passes. Refusal text is `Requires role: <roles>`.
- Sign-off order Draft → SOW Lead Reviewed → PMO Lead Reviewed → Approved, checked by **user title** (`SIGNOFF_TITLES` in `models.py`).
- A month past Draft is locked: CTR/timelog uploads touching it are refused whole ("… is signed off for … reopen it first. Nothing was uploaded."); job-code remaps hold those lines.
- Uploads: wrong headers → refuse, save nothing. Bad rows → skip and report **every** row with row number and reason. Re-upload of the same file → unchanged, never doubled.
- Every mutation writes an audit row via `audit()` in the same transaction.
- The UI shows upload results in a panel that stays open (no auto-closing toasts for results). After any mutation, refetch or use the response; never show stale figures.
- Demo data is invented only: SAN/TST/DEMO employee and job codes, RLS- work items, made-up clients (Vertex Telecom UK, Northbridge Bank …). Never commit real client files.

## Layout
- `backend/app/services/` — business logic (`uploads.py`, `ctr.py`, `recon.py`, `mapping.py`, `tabular.py`)
- `backend/app/routers/` — HTTP only; keep logic in services
- `frontend/src/pages/` — one file per area; shared bits in `components/ui.jsx` and `components/UploadButton.jsx`
