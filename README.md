# Project 360

Internal web app that replaces Excel for the client lead-to-cash cycle: deal, SOW, client approval, PO, timesheets, monthly reconciliation and sign-off, invoices and P&L.

- **Backend:** Python, FastAPI (port 8000)
- **Frontend:** React with Vite (port 5173)
- **Release 1** is built and covered by 29 automated acceptance tests (R1-01 to R1-29). Later releases (R2 to R5) appear as navigable preview pages; Zoho and accounting run in mock mode.
- All data is invented.

---

## Run it in a GitHub Codespace (no installs on your computer)

A Codespace is a computer in the cloud that opens VS Code in your browser with this repository already in it.

1. **Open the repository on GitHub**: https://github.com/krishna5554/360
2. Click the green **Code** button, choose the **Codespaces** tab, then **Create codespace on main**.
   (To try a branch before it is merged, switch to that branch first with the branch picker at the top left, then do the same.)
3. Wait while it builds, about 2 to 4 minutes the first time. It installs Python and Node packages for you.
   When the **TERMINAL** panel at the bottom shows a prompt (`$`), it is ready.
   No terminal? Use the menu **☰ → Terminal → New Terminal**.
4. In the terminal, type this and press Enter:

   ```bash
   bash scripts/start-dev.sh --reset
   ```

   `--reset` loads fresh demo data. Leave it out next time to keep your changes.
5. A pop-up says *Your application running on port 5173 is available*. Click **Open in Browser**.
   Missed it? Open the **PORTS** tab next to TERMINAL, find port **5173**, and click the globe icon.
6. Sign in. Click any demo user chip under the form (it fills in the email and password), then **Sign in**.

To stop the app, click in the terminal and press **Ctrl + C**. To start it again, repeat step 4.
Codespaces stop by themselves after about 30 minutes idle; your files are kept. Reopen it from **Code → Codespaces**.

### Demo users

Password for everyone: `Project360!`

| Quick-login chip | Email | Role · title | Can do |
|---|---|---|---|
| CFO (management) | cfo@sandhata.com | management · CFO | Dashboards, P&L, audit log |
| Account Head (sales) | accounthead@sandhata.com | sales · Account Head | Deals and pipeline (no Delivery & Billing) |
| SOW Lead (PMO) | sowlead@sandhata.com | pmo · SOW Lead | Uploads, job codes, employees, build reconciliation, first sign-off |
| PMO Lead | pmolead@sandhata.com | pmo · PMO Lead | Second sign-off |
| PMO Head | pmohead@sandhata.com | pmo · PMO Head | Final approval, reopen a month |
| Finance | finance@sandhata.com | finance · Finance Manager | Rate card, FX rates, read-only timesheets |
| Admin | admin@sandhata.com | admin · Administrator | Users, audit log, reset demo data |

Also: sales@sandhata.com (Sales Director).

### Reset the demo data

- In the terminal: `bash scripts/reset-demo.sh` (or start with `bash scripts/start-dev.sh --reset`), or
- In the app as Admin: **Setup → Integrations → Reset demo data**.

### Try the R1 test cases by hand

The test files are in `samples/` (in the Codespace, right-click a file in the Explorer and choose **Download…** to get it onto your computer for the upload buttons).
Follow `docs/r1-test-cases.md` in order; it lists the login and the expected result for each case.

---

## Run the tests

```bash
bash scripts/test.sh          # all backend tests
bash scripts/test.sh -k r1_ -v  # just the 29 R1 acceptance cases, one line each
```

## Run on your own computer

Needs Python 3.11+ and Node 20+.

```bash
bash scripts/setup.sh
bash scripts/start-dev.sh --reset
```

Then open http://localhost:5173.

Or with Docker: `docker compose up --build`, then open http://localhost:8000.

---

## How it is built with agents

Claude Code sub-agents do the development, review and testing work. Their definitions are in `.claude/`:

| Piece | What it does |
|---|---|
| `.claude/agents/planner.md` | Turns a story, test case or bug into a short plan |
| `.claude/agents/test-writer.md` | Writes pytest acceptance tests from the test-case doc and runs them |
| `.claude/agents/reviewer.md` | Reviews a diff against `REVIEW.md` and gives a verdict |
| `.claude/agents/excel-analyst.md` | Works out spreadsheet layouts and keeps `samples/` in step |
| `.claude/settings.json` | Permissions and hooks |
| `.claude/hooks/` | Format files after edits, block pushes to main, run tests when Claude finishes |
| `.claude/skills/` | `r1-acceptance` (run the R1 suite) and `reset-demo` |
| `CLAUDE.md` | Project rules every agent reads first |
| `REVIEW.md` | The review checklist |

The loop is: **planner → test-writer → implement → tests green → reviewer → PR**.

## Repository layout

```
backend/     FastAPI app (app/), tests (tests/), requirements.txt
frontend/    React app (src/pages, src/components), Vite config
samples/     Invented R1 upload files + generator
scripts/     setup.sh, start-dev.sh, reset-demo.sh, test.sh
docs/        architecture, R1 test cases, release roadmap
.devcontainer/  Codespaces setup
.claude/     agents, hooks, skills, settings
```

## Release roadmap

| Release | Scope |
|---|---|
| R1 | Uploads, CTR and timelog import, reconciliation, three-level sign-off, reference data, audit log (**built**) |
| R2 | SOW tracker, SOW templates and review, PO control (preview pages) |
| R3 | Billing queue, client invoice numbers, invoice register (preview page) |
| R4 | Zoho People and Zoho CRM sync (mock mode) |
| R5 | Zoho Books / Xero posting, payments, Zoho Analytics (mock mode) |
