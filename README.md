# Academy Manager 🎓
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
- **Students:** add/edit/delete, search, filter by class
- **Attendance:** mark daily per class, monthly register grid, per-student % report
- **Fees:** monthly records, methods (Cash/Bank/Easypaisa/JazzCash), defaulter list, collection summary
- **Dashboard:** totals, today's attendance %, collected vs pending
- **Excel export:** students, attendance, fees, defaulters
- **WhatsApp reminders:** ready-to-copy Urdu + English messages with wa.me links (no auto-sending)
- **Settings:** academy name, change password
- **Demo data:** 12 students, 3 classes... seeded automatically on first run (delete `academy.db` to reset)

## Data & Deployment Notes
- Data lives in `academy.db` (SQLite) next to `app.py`. **Back this file up regularly.**
- **Streamlit Community Cloud warning:** its filesystem is ephemeral — SQLite data can be lost on redeploy/restart. For a paying client, either:
  1. Run it locally on the academy's PC / LAN (recommended for v1), or
  2. Migrate to a hosted database later (e.g. Supabase/Postgres) — code is structured in `db.py` for that swap.
- Do NOT deploy publicly until Touseef approves.

## Files
- `app.py` — Streamlit UI
- `db.py` — database layer (SQLite)
- `test_db.py` — automated DB test
- `requirements.txt`, `run_app.bat`, `run_app.sh`
