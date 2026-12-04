# Campus Manager Pro 🎓
Attendance + Fee Register for small academies — replaces paper registers.

## Default Login
- **Password:** `admin123`  ← **CHANGE THIS** in Settings after first login!

## How to Run Locally
1. Install Python 3.10+
2. Double-click `run_app.bat` (Windows) or run `./run_app.sh` (Mac/Linux)
   - Or manually: `pip install -r requirements.txt` then `streamlit run app.py`
3. Browser opens at http://localhost:8501

## Features
- **Login gate** (hashed password)
- **Students:** add/edit/delete, search, filter by class + board, CSV bulk import
- **Attendance:** mark daily per class, monthly register grid, per-student % report
- **Fees:** monthly records, methods (Cash/Bank/Easypaisa/JazzCash), defaulter list, collection summary
- **Fee receipts:** printable receipt view + PDF download per payment (with amount in words)
- **Dashboard:** totals, today's attendance %, collected vs pending, charts, notice board, low-attendance alerts (<75%)
- **Excel export:** students, attendance, fees, defaulters, class lists
- **WhatsApp reminders:** ready-to-copy Urdu + English messages with wa.me links (no auto-sending), copy-all messages, defaulter Excel with WhatsApp numbers
- **Global search:** find any student from the sidebar and jump straight to their profile
- **Report cards:** per-student monthly report (attendance + test results + fee status) — printable view + PDF
- **Timetable:** weekly grid per class (day, time, subject, teacher) with add/delete + Excel export
- **Notices:** announcement board (All / School / Academy audience) shown on the Dashboard
- **Class-wise lists:** per-class student list with board, fee status & attendance % — PDF + Excel
- **Settings:** academy name, change password
- **Demo data:** 60 fictional students (Academy Class 9 + 10, School Class 6/7/8) + 2 sample tests, seeded automatically on first run (delete `academy.db` to reset)

## Data & Deployment Notes
- Data lives in `academy.db` (SQLite) next to `app.py`. **Back this file up regularly.**
- **Streamlit Community Cloud warning:** its filesystem is ephemeral — SQLite data can be lost on redeploy/restart. For a paying client, either:
  1. Run it locally on the academy's PC / LAN (recommended for v1), or
  2. Migrate to a hosted database later (e.g. Supabase/Postgres) — code is structured in `db.py` for that swap.
- Do NOT deploy publicly until Touseef approves.

## Files
- `app.py` — Streamlit UI
- `db.py` — database layer (SQLite)
- `pdfgen.py` — PDF generators (fee receipts, report cards, class lists; needs `reportlab`)
- `test_db.py`, `test_upgrades.py`, `test_levelup.py` — automated tests
- `requirements.txt`, `run_app.bat`, `run_app.sh`

## Level-Up Features (Receipts, Report Cards, Timetable, Notices)
- **Fees → 🧾 Receipts:** pick any recorded payment → printable receipt (academy name + logo, receipt no., amount in words) + one-tap PDF download.
- **Results → Student Profile:** monthly **report card** combining attendance %, test results (with grades A+–F) and fee status — printable view + PDF.
- **🗓️ Timetable page:** weekly grid (Mon–Sat) per class/section; add periods with day, start/end time, subject, teacher; validation rejects bad days/times.
- **📢 Notices page:** post announcements for All / School / Academy; latest 5 show on the Dashboard notice board.
- **Dashboard alerts:** students below **75% attendance** this month are listed automatically (with Excel export).
- **Fees → 📲 Reminders:** defaulters with WhatsApp numbers, one-tap wa.me links, "copy ALL messages" box, Excel export.
- **Sidebar search:** type a name/phone anywhere → open that student's profile directly.
- **Reports → Class-wise Student List:** per-class list with board, fee status, balance and attendance % — PDF + Excel.
- New tables (`timetable`, `notices`) are created migration-safely; backup ZIPs now include their CSVs too. PDFs are English-only (Urdu labels stay in the on-screen UI).

## School + Academy Combined Mode
- One app serves both: **🏫 School (Morning)** and **🌙 Academy (Evening)**. Use the Mode switcher in the sidebar.
- Every student has a session type (Academy/School). Students, attendance, fees, results, charts and exports all follow the selected mode.
- **📊 Both (Overview)** mode shows combined totals plus a School vs Academy comparison on the Dashboard.

## Results Module
- Create tests (subject, class, total marks, date), enter marks per student, and get auto percentage + **dense ranking** (ties share a rank), class average, highest/lowest, pass % (pass = 33%).
- Printable result sheet (green header, top-3 highlighted) + Excel export.
- Student Profile: attendance %, fee status, full test history with trend chart.

## Backup & Data Safety
- **Daily auto-backup:** a timestamped copy is saved in `backups/` once per day; last 7 kept.
- **Backup page:** Download full backup (ZIP: database + CSVs), download all data as Excel, restore from a backup ZIP/.db (integrity-checked first; a pre-restore safety copy is kept).
- Database runs in WAL mode with foreign keys on; integrity is checked on startup and shown on the Backup page.
- **Recommendation:** download a full backup weekly and keep it on USB / Google Drive.

## ⚠️ Privacy: real student names
- The demo/seed data in this code is **100% fictional** — safe to publish on GitHub.
- Real student lists live ONLY in a local CSV (e.g. `real_students_import.csv` in the local copy) and are added via **Students → Import from CSV** on the local machine.
- **Never commit real student names, phone numbers, or the `academy.db` database to GitHub.**

## Classes & Boards
- Class dropdown covers **Playgroup, Nursery, KG, Class 1–12** (custom class names still allowed).
- Every student has a **Board**: `Punjab Board` / `Federal Board` / `Other`. Filter by board on Students, Attendance, Fees and Results pages; board shows on student profiles and result sheets.
- CSV import accepts an optional `board` column (blank = Punjab Board).
