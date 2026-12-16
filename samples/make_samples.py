"""Build the R1 test data pack in samples/. All data is invented.

    python samples/make_samples.py

Expected upload results are listed in samples/README.md.
"""

import csv
from pathlib import Path

from openpyxl import Workbook

OUT = Path(__file__).resolve().parent


def write_csv(name, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)


def write_xlsx(name, rows):
    wb = Workbook()
    ws = wb.active
    for r in rows:
        ws.append(r)
    wb.save(OUT / name)


# 00 employees (typed into the Add employee form)
write_csv("00_employees_to_add.csv", [
    ["Code", "Name", "Designation", "Location", "Cost per day", "Currency", "Email", "Active"],
    ["TST1001", "Asha Menon", "Integration Developer", "India", 90, "GBP", "asha.menon@sandhata.com", "Yes"],
    ["TST1002", "Ben Carter", "Integration Architect", "UK", 480, "GBP", "ben.carter@sandhata.com", "Yes"],
    ["TST1003", "Chitra Rao", "Test Engineer", "India", 70, "GBP", "chitra.rao@sandhata.com", "Yes"],
    ["TST1004", "Deepa Shah", "Release Coordinator", "India", 75, "GBP", "deepa.shah@sandhata.com", "No"],
])

# 01 rate card
RC = ["Class", "Role", "Location", "Currency", "Day Rate", "Valid From", "Valid To"]
rows = [RC]
for klass, role, loc, r1, r2 in [
    ("C1", "Engagement Manager", "UK", 950, 990),
    ("C2", "Integration Architect", "UK", 780, 810),
    ("C3", "Integration Developer", "India", 300, 320),
    ("C5", "Release Coordinator", "India", 280, 290),
    ("C6", "Service Analyst", "India", 200, 210),
    ("C7", "Data Analyst", "India", 240, 250),
]:
    rows.append([klass, role, loc, "GBP", r1, "2026-04-01", "2027-03-31"])
    rows.append([klass, role, loc, "GBP", r2, "2027-04-01", "2028-03-31"])
write_xlsx("01_rate_card_valid.xlsx", rows)
write_csv("01_rate_card_bad_rows.csv", [
    RC,
    ["", "Integration Developer", "India", "GBP", 300, "2026-04-01", "2027-03-31"],          # 2 class empty
    ["C3", "", "India", "GBP", 300, "2026-04-01", "2027-03-31"],                              # 3 role empty
    ["C3", "Integration Developer", "India", "POUNDS", 300, "2026-04-01", "2027-03-31"],      # 4 currency
    ["C3", "Integration Developer", "India", "GBP", 0, "2026-04-01", "2027-03-31"],           # 5 rate 0
    ["C3", "Integration Developer", "India", "GBP", -50, "2026-04-01", "2027-03-31"],         # 6 rate < 0
    ["C3", "Integration Developer", "India", "GBP", 300, "31/13/2026", "2027-03-31"],         # 7 bad date
    ["C3", "Integration Developer", "India", "GBP", 300, "2027-04-01", "2026-03-31"],         # 8 to < from
    ["C7", "Data Engineer", "India", "GBP", 260, "2026-04-01", "2027-03-31"],                 # 9 valid
    ["C7", "Data Engineer", "India", "GBP", 270, "2026-04-01", "2027-03-31"],                 # 10 duplicate
    ["C7", "Data Engineer", "Bengaluru Whitefield Campus", "GBP", 260, "2026-04-01", ""],     # 11 location long
])
write_xlsx("01_rate_card_wrong_header.xlsx", [
    ["Class", "Grade", "Country", "Rate"],
    ["C1", "Senior", "UK", 950],
])

# 02 client names (typed into Admin -> Client names)
write_csv("02_client_aliases_to_add.csv", [
    ["Client name", "Account"],
    ["Vertex Group", "Vertex Telecom UK"],
    ["VXS", "Vertex Telecom UK"],
    ["Northbridge", "Northbridge Bank"],
    ["vertex group", "Northbridge Bank"],
])

# 03 job-code map
JM = ["Job", "Project", "Client", "SOW", "Work item code", "Budget group", "Description", "WBS", "CC", "AUC", "Day rate"]
write_xlsx("03_job_code_map_valid.xlsx", [
    JM,
    ["DEMO-RD-DEP", "", "", "SOW-VRTX-2026-0004", "RLS-1102", "Release Domain", "Release and Deployment", "", "", "", 450],
    ["DEMO-RD-LEAD", "", "", "SOW-VRTX-2026-0004", "RLS-1201", "Release Domain", "Release and Deployment", "", "", "", 600],
    ["DEMO-RD-REL", "", "", "SOW-VRTX-2026-0004", "RLS-1101", "Release Domain", "Release and Deployment", "", "", "", 450],
    ["DEMO-RD-SUPPORT", "", "", "SOW-VRTX-2026-0004", "RLS-1301", "Release Domain", "Release and Deployment", "", "", "", 450],
    ["DEMO-RD-TEST", "", "", "SOW-VRTX-2026-0004", "RLS-1103", "Release Domain", "Test Management", "", "", "", 450],
    ["VX-INFRA-SUPPORT", "", "", "SOW-VRTX-2026-0001", "", "Integration Core", "Infrastructure support", "", "", "", 400],
])
write_xlsx("03_job_code_map_bad_rows.xlsx", [
    JM,
    ["", "", "", "SOW-VRTX-2026-0001", "", "", "", "", "", "", 400],                                     # 2 no job
    ["VX-API-P2-UAT", "", "", "SOW-XXXX-2026-9999", "", "", "", "", "", "", 400],                         # 3 unknown SOW
    ["VX-API-P2-UAT", "", "Acme Widgets", "SOW-VRTX-2026-0001", "", "", "", "", "", "", 400],             # 4 unknown client
    ["VX-API-P2-UAT", "", "Northbridge Bank", "SOW-VRTX-2026-0001", "", "", "", "", "", "", 400],         # 5 other account
    ["VX-API-P2-UAT", "", "", "SOW-VRTX-2026-0001", "", "", "", "", "", "", "abc"],                       # 6 rate abc
    ["VX-API-P2-UAT", "", "", "SOW-VRTX-2026-0001", "", "", "", "", "", "", -100],                        # 7 rate -100
    ["VX-API-P2-PERF", "", "", "SOW-VRTX-2026-0001", "", "Integration Core", "Performance testing", "", "", "", 420],  # 8 valid
    ["VX-API-P2-PERF", "", "", "SOW-VRTX-2026-0001", "", "Integration Core", "Performance testing", "", "", "", 430],  # 9 duplicate
])
write_csv("03_job_code_map_wrong_header.csv", [
    ["Job", "Project", "Client", "Statement of Work", "Rate"],
    ["VX-API-P2-UAT", "", "", "SOW-VRTX-2026-0001", 400],
])

# 04 holidays
write_csv("04_holidays_valid.csv", [
    ["Location", "Date", "Name"],
    ["India", "25/12/2026", "Christmas"],
    ["India", "01/01/2027", "New Year (India office)"],
    ["UK", "01/01/2027", "New Year's Day"],
    ["India", "26/01/2027", "Republic Day"],
    ["UK", "02/04/2027", "Good Friday"],
])
write_xlsx("04_holidays_bad_rows.xlsx", [
    ["Location", "Date", "Name"],
    ["USA", "04/07/2027", "Independence Day"],
    ["", "02/04/2027", "Good Friday"],
    ["India", "", "Holi"],
    ["India", "31/02/2027", "Not a real day"],
    ["India", "15/08/2027", "Independence Day"],
    ["India", "15/08/2027", "Independence Day (again)"],
    ["India", "02/10/2027", "Gandhi Jayanti " + "x" * 100],
])
write_csv("04_holidays_wrong_header.csv", [
    ["Country", "Holiday Date", "Description"],
    ["India", "26/01/2027", "Republic Day"],
])

# 05 leave
LV = ["Employee ID", "Email", "Date", "From", "To", "Days", "Leave Type"]
write_xlsx("05_leaves_valid.xlsx", [
    LV,
    ["TST1002", "", "15/12/2026", "", "", 1, "Annual"],
    ["TST1001", "", "16/12/2026", "", "", 1, "Annual"],
    ["", "asha.menon@sandhata.com", "17/12/2026", "", "", 0.5, "Sick"],
    ["TST1003", "", "", "21/12/2026", "24/12/2026", 4, "Annual"],
    ["TST1002", "", "", "28/12/2026", "31/12/2026", 3, "Annual"],
])
write_csv("05_leaves_bad_rows.csv", [
    ["Employee ID", "Date", "From", "To", "Days", "Leave Type"],
    ["TST1001", "19/12/2026", "", "", 1, "Annual"],                 # 2 weekend
    ["TST1001", "25/12/2026", "", "", 1, "Annual"],                 # 3 public holiday
    ["TST1098", "07/12/2026", "", "", 1, "Annual"],                 # 4 unknown employee
    ["TST1004", "07/12/2026", "", "", 1, "Annual"],                 # 5 inactive employee
    ["TST1001", "07/12/2026", "", "", 2, "Annual"],                 # 6 more than a day
    ["TST1003", "", "10/12/2026", "08/12/2026", "", "Annual"],      # 7 To before From
    ["TST1003", "", "01/01/2027", "15/02/2027", "", "Annual"],      # 8 over 31 days
    ["TST1003", "", "04/01/2027", "08/01/2027", 3, "Annual"],       # 9 days not matching
    ["TST1001", "08/12/2026", "", "", "half", "Annual"],            # 10 not a number
    ["TST1001", "11/01/2027", "", "", 1, "Annual"],                 # 11 valid
    ["TST1001", "11/01/2027", "", "", 1, "Annual"],                 # 12 duplicate
    ["TST1003", "", "", "", 1, "Annual"],                           # 13 no date
    ["TST1001", "12/01/2027", "", "", 1, "Annual leave for a family wedding abroad"],  # 14 long type
])
write_csv("05_leaves_wrong_header.csv", [
    ["Staff", "Start", "End"],
    ["TST1001", "16/12/2026", "16/12/2026"],
])

# 07 client CTR
CTR = ["Staff Name", "Employee ID", "Job Code", "Project Description", "Approving Manager", "Date", "Hours"]
long_rows = [CTR]
for name, code, job, proj, days in [
    ("Asha Menon", "TST1001", "DEMO-RD-SUPPORT", "Release support", (1, 2, 3)),
    ("Ben Carter", "TST1002", "VX-INFRA-SUPPORT", "Infrastructure support", (1, 2, 3)),
    ("Chitra Rao", "TST1003", "NB-IPM-002", "Integration platform support", (1, 2)),
    ("Dev Kapoor", "TST1099", "DEMO-RD-SUPPORT", "Release support", (2,)),
]:
    for d in days:
        long_rows.append([name, code, job, proj, "Hannah Wright", f"2026-12-{d:02d}", 8])
write_csv("07_ctr_hours_long_valid.csv", long_rows)
write_xlsx("07_ctr_hours_wide_valid.xlsx", [
    ["Staff Name", "Employee ID", "Job Code", "Project Description", "04-Dec-2026", "14-Dec-2026", "15-Dec-2026"],
    ["Asha Menon", "TST1001", "DEMO-RD-SUPPORT", "Release support", 8, 8, 8],
    ["Ben Carter", "TST1002", "VX-INFRA-SUPPORT", "Infrastructure support", 8, 8, None],
    ["Chitra Rao", "TST1003", "NB-IPM-002", "Integration platform support", 8, 8, 8],
])
write_csv("07_ctr_hours_bad_date.csv", [
    CTR,
    ["Asha Menon", "TST1001", "DEMO-RD-SUPPORT", "Release support", "Hannah Wright", "2026-12-30", 8],
    ["Asha Menon", "TST1001", "DEMO-RD-SUPPORT", "Release support", "Hannah Wright", "2026-12-32", 8],
])
write_csv("07_ctr_hours_wrong_header.csv", [
    ["Name", "Code", "Effort"],
    ["Asha Menon", "TST1001", 8],
])

# 08 Zoho Analytics timelog (values in days)
TL_DAYS = ["07-Dec-2026", "08-Dec-2026", "09-Dec-2026", "10-Dec-2026", "11-Dec-2026"]
TL = ["Emp ID", "Emp Name", "Job Name", "Project Name", "Client Name", "Status", *TL_DAYS, "Total Divided Hours"]


def tl_row(code, name, job, proj, client, status, vals):
    vals = list(vals)
    return [code, name, job, proj, client, status, *vals, sum(v or 0 for v in vals) * 8]


write_csv("08_timelog_valid.csv", [
    TL,
    tl_row("TST1001", "Asha Menon", "DEMO-RD-SUPPORT", "", "Vertex Group", "Approved", [1, 1, None, None, None]),
    tl_row("TST1001", "Asha Menon", "Development", "Release Domain", "Vertex Group", "Pending", [None, None, 0.5, None, None]),
    tl_row("TST1002", "Ben Carter", "VX-INFRA-SUPPORT", "", "", "Approved", [1, 1, 1, 1, None]),
    tl_row("TST1002", "Ben Carter", "VX-INFRA-SUPPORT", "", "", "Not Submitted", [None, None, None, None, 1]),
    tl_row("TST1003", "Chitra Rao", "NB-IPM-002", "", "Northbridge", "Approved", [1, 1, None, None, None]),
    tl_row("TST1003", "Chitra Rao", "Development", "Integration platform", "Northbridge", "Approved", [None, None, 1, 0.5, None]),
    ["", "Total", "", "", "", "", 3, 3, 2.5, 1.5, 1, 88],
])
TLB = ["Emp ID", "Emp Name", "Job Name", "Project Name", "Client Name", "Status", "10-Dec-2026", "Total Divided Hours"]
write_csv("08_timelog_bad_rows.csv", [
    TLB,
    ["TST1001", "Asha Menon", "DEMO-RD-SUPPORT", "", "Vertex Group", "Approved", 1, 8],
    ["TST1099", "Dev Kapoor", "DEMO-RD-SUPPORT", "", "Vertex Group", "Approved", 1, 8],
    ["TST1003", "Chitra Rao", "NB-IPM-002", "", "Northbridge", "", 1, 8],
    ["TST1003", "Chitra Rao", "NB-IPM-002", "", "Northbridge", "Approved", "x", 8],
    ["TST1002", "Ben Carter", "VX-INFRA-SUPPORT", "", "", "Approved", "", 0],
    ["", "Unknown person", "NB-IPM-002", "", "Northbridge", "Approved", 1, 8],
    ["", "Total", "", "", "", "", 3, 24],
])
write_csv("08_timelog_hours_not_days.csv", [
    ["Emp ID", "Emp Name", "Job Name", "Project Name", "Client Name", "Status", "14-Dec-2026", "15-Dec-2026", "Total Divided Hours"],
    ["TST1003", "Chitra Rao", "NB-IPM-002", "", "Northbridge", "Approved", 8, 8, 16],
])
write_csv("08_timelog_signed_off_month.csv", [
    ["Emp ID", "Emp Name", "Job Name", "Project Name", "Client Name", "Status", "26-Nov-2026", "30-Nov-2026", "Total Divided Hours"],
    ["SAN1001", "Karthik Reddy", "VX-API-P2-DEV", "", "", "Approved", 1, 1, 16],
])
write_csv("08_timelog_no_day_columns.csv", [
    ["Emp ID", "Emp Name", "Job Name", "Status", "Total Divided Hours"],
    ["TST1001", "Asha Menon", "DEMO-RD-SUPPORT", "Approved", 8],
])

print(f"Wrote sample files to {OUT}")
