# Project 360 interactive UI prototype

A single-file, no-build prototype of the redesigned Project 360 UI. Open `index.html` in a browser. All clients, people, rates and figures are invented demo data.

## Pages

| Page | What you can do |
|---|---|
| Dashboard | Month-close pipeline (timesheets, rebuild, exceptions, sign-off, Fieldglass milestones, invoiced, paid), KPIs, forecast vs delivered chart, a work queue for the current role |
| SOWs and POs | PO utilisation bars (invoiced, delivered not invoiced, remaining) with a run-out warning; a drawer per SOW with lifecycle stage, milestones and invoices; submit a milestone (amount capped at milestone value) |
| Forecast editor | Class, role, location, FTE, per-month days from UK and India working-day tables, day rate, live totals, PO headroom, add/remove roles, undo; fixed-price milestone split (30/34/36) with 100% check |
| Reconciliation | Snapshot build with a stale banner whenever an input changes after the build; forecast vs timesheet vs leave per person and SOW; three-level sign-off (SOW Lead, PMO Lead, PMO Head) that locks the month; send back and admin unlock with reasons |
| Exceptions | Missing timesheets, unmapped job codes, missing SOW rates, over-forecast days, work without a PO; filters, owner per exception, one-click fixes |
| Uploads | Rate card, job-code map, holidays, leave, CTR, Zoho timelog. Real CSV parsing in the browser; every bad row listed with column, value and reason in a panel that stays until dismissed; search, filter, copy |
| Invoice register | Ageing by days past terms (30, 60, 90), status flow Draft, Submitted, Approved, Paid, overdue highlighting |
| Profit and loss | By client, service line, practice or employee; revenue = delivered days x rate; cost = salary or contractor day rate plus overheads |
| Audit log | Every action with who, role and detail, searchable |

A role switcher in the header (admin, sales, finance, sowlead, pmolead, pmohead) changes navigation access and which actions are enabled.

## Known bugs designed away

- Stale reconciliation figures after a rebuild: figures are an explicit snapshot with a build time, and any input change flags them as out of date and blocks sign-off until rebuilt.
- Upload messages that showed only three bad rows and then vanished: every error row is listed in a persistent panel.

## Next step

Port these screens into the React/Vite frontend and wire them to the FastAPI endpoints.
