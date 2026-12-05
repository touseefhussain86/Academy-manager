import sqlite3, hashlib, os, io, csv, zipfile, shutil, calendar
from datetime import date, timedelta, datetime
import random

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "academy.db")
BACKUP_DIR = os.path.join(BASE_DIR, "backups")
SESSION_TYPES = ("Academy", "School")
PASS_PERCENT = 33.0
BOARDS = ("Punjab Board", "Federal Board", "Other")
# Standard class list: kids classes up to 12th (custom class names still allowed)
CLASS_OPTIONS = ["Playgroup", "Nursery", "KG"] + [f"Class {i}" for i in range(1, 13)]

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def get_conn():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=5000")
    return conn

def _table_columns(conn, table):
    return [r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]

def integrity_check(path=None):
    """Return (ok, message). Runs PRAGMA integrity_check + foreign_key_check."""
    target = path or DB_PATH
    if not os.path.exists(target):
        return False, "Database file not found."
    try:
        conn = sqlite3.connect(target)
        res = conn.execute("PRAGMA integrity_check").fetchall()
        fk = conn.execute("PRAGMA foreign_key_check").fetchall()
        conn.close()
        msgs = [r[0] for r in res]
        if msgs == ["ok"] and not fk:
            return True, "ok"
        detail = "; ".join(msgs)
        if fk:
            detail += f" | foreign key issues: {len(fk)}"
        return False, detail
    except Exception as e:
        return False, f"Could not check database: {e}"

def _daily_auto_backup(conn):
    """Create one timestamped backup per day; keep last 7."""
    try:
        os.makedirs(BACKUP_DIR, exist_ok=True)
        today_name = f"academy_{date.today().strftime('%Y%m%d')}.db"
        dest = os.path.join(BACKUP_DIR, today_name)
        if not os.path.exists(dest):
            n = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
            if n > 0:
                backup_conn = sqlite3.connect(dest)
                conn.backup(backup_conn)
                backup_conn.close()
        # rotate: keep newest 7 daily backups
        files = sorted(f for f in os.listdir(BACKUP_DIR) if f.startswith("academy_") and f.endswith(".db"))
        for old in files[:-7]:
            try:
                os.remove(os.path.join(BACKUP_DIR, old))
            except OSError:
                pass
    except Exception:
        pass  # auto-backup must never break startup

def list_auto_backups():
    if not os.path.isdir(BACKUP_DIR):
        return []
    out = []
    for f in sorted(os.listdir(BACKUP_DIR), reverse=True):
        p = os.path.join(BACKUP_DIR, f)
        if os.path.isfile(p):
            out.append({"name": f, "path": p, "size_kb": round(os.path.getsize(p) / 1024, 1)})
    return out

def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, father_name TEXT, class_name TEXT, section TEXT,
        phone TEXT, monthly_fee REAL DEFAULT 0, admission_date TEXT,
        status TEXT DEFAULT 'active', created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        session_type TEXT DEFAULT 'Academy', board TEXT DEFAULT 'Punjab Board',
        roll_no TEXT DEFAULT '')""")
    # migration-safe: add session_type / board / roll_no if an older DB lacks them
    if "session_type" not in _table_columns(conn, "students"):
        c.execute("ALTER TABLE students ADD COLUMN session_type TEXT DEFAULT 'Academy'")
    if "board" not in _table_columns(conn, "students"):
        c.execute("ALTER TABLE students ADD COLUMN board TEXT DEFAULT 'Punjab Board'")
    if "roll_no" not in _table_columns(conn, "students"):
        c.execute("ALTER TABLE students ADD COLUMN roll_no TEXT DEFAULT ''")
    c.execute("""CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER, att_date TEXT, status TEXT,
        UNIQUE(student_id, att_date),
        FOREIGN KEY(student_id) REFERENCES students(id))""")
    c.execute("""CREATE TABLE IF NOT EXISTS fees (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER, month TEXT, amount_due REAL, amount_paid REAL DEFAULT 0,
        paid_date TEXT, method TEXT, note TEXT,
        UNIQUE(student_id, month),
        FOREIGN KEY(student_id) REFERENCES students(id))""")
    c.execute("""CREATE TABLE IF NOT EXISTS tests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_type TEXT DEFAULT 'Academy', class_name TEXT, subject TEXT,
        test_name TEXT, total_marks REAL NOT NULL, test_date TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    c.execute("""CREATE TABLE IF NOT EXISTS marks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        test_id INTEGER NOT NULL, student_id INTEGER NOT NULL, obtained REAL NOT NULL,
        UNIQUE(test_id, student_id),
        FOREIGN KEY(test_id) REFERENCES tests(id),
        FOREIGN KEY(student_id) REFERENCES students(id))""")
    # --- Level-up tables (migration-safe: created only if missing) ---
    c.execute("""CREATE TABLE IF NOT EXISTS timetable (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_type TEXT DEFAULT 'Academy', class_name TEXT, section TEXT DEFAULT '',
        day TEXT, start_time TEXT, end_time TEXT, subject TEXT, teacher TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    c.execute("""CREATE TABLE IF NOT EXISTS notices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL, body TEXT, audience TEXT DEFAULT 'All',
        notice_date TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('academy_name','Raza Science Academy')")
    c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('admin_password',?)", (hash_pw("admin123"),))
    conn.commit()
    n = c.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    if n == 0:
        seed_data(conn)
    assign_missing_roll_numbers(conn)
    _seed_levelup_data(conn)
    _daily_auto_backup(conn)
    conn.close()

def _seed_levelup_data(conn):
    """Small fictional seed for timetable + notices; only fills empty tables (safe on existing DBs)."""
    c = conn.cursor()
    if c.execute("SELECT COUNT(*) FROM timetable").fetchone()[0] == 0:
        # Academy Class 9 (evening) — Mon/Wed/Fri sample periods
        academy_periods = [
            ("Monday", "16:00", "16:45", "Mathematics", "Sir Ahmed"),
            ("Monday", "16:45", "17:30", "Physics", "Sir Bilal"),
            ("Monday", "17:30", "18:15", "English", "Miss Fatima"),
            ("Wednesday", "16:00", "16:45", "Chemistry", "Sir Usman"),
            ("Wednesday", "16:45", "17:30", "Mathematics", "Sir Ahmed"),
            ("Wednesday", "17:30", "18:15", "Biology", "Miss Ayesha"),
            ("Friday", "16:00", "16:45", "Mathematics", "Sir Ahmed"),
            ("Friday", "16:45", "17:30", "Computer Science", "Sir Touseef"),
            ("Friday", "17:30", "18:15", "Urdu", "Miss Sadia"),
        ]
        for day, st_, et, subj, teacher in academy_periods:
            c.execute("INSERT INTO timetable(session_type,class_name,section,day,start_time,end_time,subject,teacher) VALUES('Academy','Class 9','A',?,?,?,?,?)",
                      (day, st_, et, subj, teacher))
        # School Class 6 (morning) — Tue/Thu sample periods
        school_periods = [
            ("Tuesday", "08:00", "08:40", "Mathematics", "Miss Hira"),
            ("Tuesday", "08:40", "09:20", "English", "Sir Daniyal"),
            ("Tuesday", "09:20", "10:00", "Science", "Miss Maham"),
            ("Thursday", "08:00", "08:40", "Urdu", "Miss Sadia"),
            ("Thursday", "08:40", "09:20", "Mathematics", "Miss Hira"),
            ("Thursday", "09:20", "10:00", "Computer Science", "Sir Touseef"),
        ]
        for day, st_, et, subj, teacher in school_periods:
            c.execute("INSERT INTO timetable(session_type,class_name,section,day,start_time,end_time,subject,teacher) VALUES('School','Class 6','A',?,?,?,?,?)",
                      (day, st_, et, subj, teacher))
    if c.execute("SELECT COUNT(*) FROM notices").fetchone()[0] == 0:
        today_iso = date.today().isoformat()
        sample_notices = [
            ("Monthly Test Schedule", "Monthly tests for all classes will be held next week. Students must bring their own stationery. Result sheets will be issued after checking.", "All"),
            ("Fee Submission Reminder", "Parents are requested to submit this month's fee before the 10th. Late fee will apply after the due date. Thank you for your cooperation.", "All"),
            ("Evening Classes Timing", "Academy (evening) classes will start 15 minutes early from Monday. Please ensure students reach on time.", "Academy"),
        ]
        for title, body, audience in sample_notices:
            c.execute("INSERT INTO notices(title,body,audience,notice_date) VALUES(?,?,?,?)", (title, body, audience, today_iso))
    conn.commit()

# ---------- Fictional demo seed (NO real student names — safe to publish) ----------
def seed_data(conn):
    c = conn.cursor()
    # (name, father, class, section, session_type, fee)
    raw = [
        # Academy — Class 9 (16 fictional students)
        ("Danish Iqbal","Iqbal Hussain","Class 9","A","Academy",3000),
        ("Areeba Shahid","Shahid Mehmood","Class 9","A","Academy",3000),
        ("Bilal Aslam","Aslam Parvez","Class 9","A","Academy",3000),
        ("Kainat Raza","Raza Ahmad","Class 9","A","Academy",3000),
        ("Hamza Tariq","Tariq Aziz","Class 9","A","Academy",3000),
        ("Iqra Saleem","Saleem Akhtar","Class 9","A","Academy",3000),
        ("Usman Farooq","Farooq Ahmad","Class 9","A","Academy",3000),
        ("Mahnoor Asif","Asif Javed","Class 9","A","Academy",3000),
        ("Ali Hamza","Hamza Mehmood","Class 9","A","Academy",3000),
        ("Fatima Zahra","Zahid Hussain","Class 9","A","Academy",3000),
        ("Shahzaib Khan","Khan Muhammad","Class 9","A","Academy",3000),
        ("Ayesha Siddiqa","Siddiq Ahmad","Class 9","A","Academy",3000),
        ("Hassan Raza","Raza Ali","Class 9","A","Academy",3000),
        ("Noor Fatima","Fatima Bibi","Class 9","A","Academy",3000),
        ("Muneeb Ahmad","Ahmad Nawaz","Class 9","A","Academy",3000),
        ("Laiba Khan","Imran Khan","Class 9","A","Academy",3000),
        # Academy — Class 10 (14 fictional students)
        ("Ahmed Raza","Raza Muhammad","Class 10","A","Academy",3500),
        ("Hira Shahid","Shahid Iqbal","Class 10","A","Academy",3500),
        ("Owais Ahmad","Ahmad Din","Class 10","A","Academy",3500),
        ("Zainab Ali","Ali Ahmad","Class 10","A","Academy",3500),
        ("Talha Javed","Javed Akhtar","Class 10","A","Academy",3500),
        ("Maryam Aslam","Aslam Khan","Class 10","A","Academy",3500),
        ("Saad Hussain","Hussain Bakhsh","Class 10","A","Academy",3500),
        ("Aiman Tariq","Tariq Mehmood","Class 10","A","Academy",3500),
        ("Fahad Iqbal","Iqbal Ahmad","Class 10","A","Academy",3500),
        ("Rabia Basri","Basri Ahmad","Class 10","A","Academy",3500),
        ("Waleed Khan","Khan Zaman","Class 10","A","Academy",3500),
        ("Sana Tariq","Tariq Hussain","Class 10","A","Academy",3500),
        ("Junaid Akhtar","Akhtar Ali","Class 10","A","Academy",3500),
        ("Anum Fatima","Fatima Zahra","Class 10","A","Academy",3500),
        # School (morning) — Class 6 (10)
        ("Aliyan Ahmad","Ahmad Ali","Class 6","A","School",2500),
        ("Eshal Fatima","Fatima Bibi","Class 6","A","School",2500),
        ("Rayyan Khan","Khan Muhammad","Class 6","A","School",2500),
        ("Minal Tariq","Tariq Aziz","Class 6","A","School",2500),
        ("Arham Javed","Javed Iqbal","Class 6","A","School",2500),
        ("Zoya Shahid","Shahid Mehmood","Class 6","A","School",2500),
        ("Huzaifa Ali","Ali Raza","Class 6","A","School",2500),
        ("Areej Fatima","Fatima Noor","Class 6","A","School",2500),
        ("Subhan Ahmad","Ahmad Nawaz","Class 6","A","School",2500),
        ("Maham Tariq","Tariq Hussain","Class 6","A","School",2500),
        # School — Class 7 (10)
        ("Ayan Ali","Ali Ahmad","Class 7","A","School",2500),
        ("Hafsa Noor","Noor Muhammad","Class 7","A","School",2500),
        ("Musa Khan","Khan Zaman","Class 7","A","School",2500),
        ("Ayesha Tariq","Tariq Mehmood","Class 7","A","School",2500),
        ("Ibrahim Ahmad","Ahmad Din","Class 7","A","School",2500),
        ("Fatima Ali","Ali Raza","Class 7","A","School",2500),
        ("Yusuf Javed","Javed Akhtar","Class 7","A","School",2500),
        ("Maryam Noor","Noor Ahmad","Class 7","A","School",2500),
        ("Bilal Hussain","Hussain Bakhsh","Class 7","A","School",2500),
        ("Zainab Tariq","Tariq Aziz","Class 7","A","School",2500),
        # School — Class 8 (10)
        ("Hamza Ali","Ali Ahmad","Class 8","A","School",2800),
        ("Areeba Khan","Khan Muhammad","Class 8","A","School",2800),
        ("Usman Tariq","Tariq Hussain","Class 8","A","School",2800),
        ("Hira Fatima","Fatima Bibi","Class 8","A","School",2800),
        ("Ali Raza","Raza Ahmad","Class 8","A","School",2800),
        ("Mahnoor Khan","Khan Zaman","Class 8","A","School",2800),
        ("Shayan Ahmad","Ahmad Nawaz","Class 8","A","School",2800),
        ("Iqra Tariq","Tariq Mehmood","Class 8","A","School",2800),
        ("Fahad Ali","Ali Raza","Class 8","A","School",2800),
        ("Laiba Fatima","Fatima Noor","Class 8","A","School",2800),
    ]
    today = date.today()
    adm = (today - timedelta(days=90)).isoformat()
    ids_by_group = {}
    for i, (name, father, cls, sec, sess, fee) in enumerate(raw):
        phone = f"0300{1000000 + i * 137:07d}"[:11]
        board = "Federal Board" if i % 4 == 3 else "Punjab Board"  # mix of both boards
        c.execute("INSERT INTO students(name,father_name,class_name,section,phone,monthly_fee,admission_date,status,session_type,board) VALUES(?,?,?,?,?,?,?, 'active', ?, ?)",
                  (name, father, cls, sec, phone, fee, adm, sess, board))
        ids_by_group.setdefault((sess, cls), []).append(c.lastrowid)
    all_ids = [sid for v in ids_by_group.values() for sid in v]
    random.seed(42)
    for d in range(30):
        dt = today - timedelta(days=d)
        if dt.weekday() == 6:
            continue
        for sid in all_ids:
            r = random.random()
            st = "Present" if r < 0.85 else ("Absent" if r < 0.95 else "Leave")
            c.execute("INSERT OR IGNORE INTO attendance(student_id,att_date,status) VALUES(?,?,?)", (sid, dt.isoformat(), st))
    cur_month = today.strftime("%Y-%m")
    last_month = (today.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
    methods = ["Cash", "Easypaisa", "JazzCash", "Bank"]
    fee_by_id = {}
    for (name, father, cls, sec, sess, fee), sid in zip(raw, all_ids):
        fee_by_id[sid] = fee
    for idx, sid in enumerate(all_ids):
        fee = fee_by_id[sid]
        c.execute("INSERT OR IGNORE INTO fees(student_id,month,amount_due,amount_paid,paid_date,method) VALUES(?,?,?,?,?,?)",
                  (sid, last_month, fee, fee, last_month + "-05", random.choice(methods)))
        if idx % 5 == 4:  # every 5th student is a current-month defaulter
            c.execute("INSERT OR IGNORE INTO fees(student_id,month,amount_due,amount_paid) VALUES(?,?,?,0)", (sid, cur_month, fee))
        else:
            c.execute("INSERT OR IGNORE INTO fees(student_id,month,amount_due,amount_paid,paid_date,method) VALUES(?,?,?,?,?,?)",
                      (sid, cur_month, fee, fee, today.isoformat(), random.choice(methods)))
    # Sample tests so the Results page demos alive
    test_date = (today - timedelta(days=3)).isoformat()
    c.execute("INSERT INTO tests(session_type,class_name,subject,test_name,total_marks,test_date) VALUES('Academy','Class 9','Mathematics','Grip Test',45,?)", (test_date,))
    t1 = c.lastrowid
    marks9 = [42, 38, 35, 40, 31, 36, 28, 33, 26, 39, 24, 37, 30, 34, 22, 29]
    for sid, ob in zip(ids_by_group[("Academy", "Class 9")], marks9):
        c.execute("INSERT INTO marks(test_id,student_id,obtained) VALUES(?,?,?)", (t1, sid, ob))
    test_date2 = (today - timedelta(days=2)).isoformat()
    c.execute("INSERT INTO tests(session_type,class_name,subject,test_name,total_marks,test_date) VALUES('Academy','Class 10','English','Chapter Test',30,?)", (test_date2,))
    t2 = c.lastrowid
    marks10 = [27, 25, 24, 20, 20, 18, 17, 17, 12, 11, 10, 8, 7, 6]  # includes ties (20,20) and (17,17)
    for sid, ob in zip(ids_by_group[("Academy", "Class 10")], marks10):
        c.execute("INSERT INTO marks(test_id,student_id,obtained) VALUES(?,?,?)", (t2, sid, ob))
    conn.commit()

# ---------- Settings / auth ----------
def get_setting(key, default=""):
    conn = get_conn(); r = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone(); conn.close()
    return r[0] if r else default

def set_setting(key, value):
    conn = get_conn(); conn.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (key, value)); conn.commit(); conn.close()

def check_password(pw):
    return hash_pw(pw) == get_setting("admin_password", hash_pw("admin123"))

# ---------- Validation helpers ----------
def valid_phone(phone):
    """Loose check: empty is OK; otherwise 10–15 digits (ignoring +, spaces, dashes)."""
    if phone is None or str(phone).strip() == "":
        return True
    digits = "".join(ch for ch in str(phone) if ch.isdigit())
    return 10 <= len(digits) <= 15

def _sess_filter(session_type, alias=""):
    """Return (sql_fragment, args) filtering by session_type; None/'Both' = no filter."""
    if session_type in SESSION_TYPES:
        col = f"{alias}session_type" if alias else "session_type"
        return f" AND {col}=?", [session_type]
    return "", []

# ---------- Roll numbers (register order) ----------
def _next_roll_number(conn, session_type, class_name, section):
    """Next free roll number within one (session, class, section) group."""
    rows = conn.execute(
        "SELECT roll_no FROM students WHERE session_type=? AND class_name=? AND COALESCE(section,'')=?",
        (session_type, class_name, section or "")).fetchall()
    nums = [int(str(r[0]).strip()) for r in rows if str(r[0] or "").strip().isdigit()]
    return (max(nums) + 1) if nums else 1

def assign_missing_roll_numbers(conn=None):
    """Give every student without a roll number the next number in their class group (1, 2, 3…).
    Safe to run on existing databases — students who already have a roll number are untouched."""
    own = conn is None
    if own:
        conn = get_conn()
    rows = conn.execute(
        "SELECT id, session_type, class_name, section FROM students "
        "WHERE roll_no IS NULL OR TRIM(roll_no)='' ORDER BY session_type, class_name, section, id").fetchall()
    for r in rows:
        n = _next_roll_number(conn, r["session_type"], r["class_name"], r["section"] or "")
        conn.execute("UPDATE students SET roll_no=? WHERE id=?", (str(n), r["id"]))
    conn.commit()
    if own:
        conn.close()

def sort_students_by_roll(students):
    """Register order: numeric roll numbers first (1, 2, 3…), then by name."""
    def key(s):
        roll = str(s.get("roll_no") or "").strip()
        return (0, int(roll), s.get("name", "")) if roll.isdigit() else (1, 0, s.get("name", ""))
    return sorted(students, key=key)

# ---------- Students ----------
def add_student(name, father, cls, sec, phone, fee, adm, status="active", session_type="Academy", board="Punjab Board", roll_no=""):
    if session_type not in SESSION_TYPES:
        session_type = "Academy"
    if board not in BOARDS:
        board = "Punjab Board"
    conn = get_conn()
    roll = str(roll_no or "").strip()
    if not roll:
        roll = str(_next_roll_number(conn, session_type, cls, sec or ""))
    cur = conn.execute("INSERT INTO students(name,father_name,class_name,section,phone,monthly_fee,admission_date,status,session_type,board,roll_no) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                       (name, father, cls, sec, phone, fee, adm, status, session_type, board, roll))
    conn.commit(); sid = cur.lastrowid; conn.close(); return sid

def update_student(sid, name, father, cls, sec, phone, fee, adm, status, session_type="Academy", board="Punjab Board", roll_no=None):
    if session_type not in SESSION_TYPES:
        session_type = "Academy"
    if board not in BOARDS:
        board = "Punjab Board"
    conn = get_conn()
    if roll_no is None:  # keep the existing roll number
        cur = conn.execute("SELECT roll_no FROM students WHERE id=?", (sid,)).fetchone()
        roll_no = cur[0] if cur else ""
    conn.execute("UPDATE students SET name=?,father_name=?,class_name=?,section=?,phone=?,monthly_fee=?,admission_date=?,status=?,session_type=?,board=?,roll_no=? WHERE id=?",
                 (name, father, cls, sec, phone, fee, adm, status, session_type, board, str(roll_no or "").strip(), sid))
    conn.commit(); conn.close()

def delete_student(sid):
    conn = get_conn()
    conn.execute("DELETE FROM marks WHERE student_id=?", (sid,))
    conn.execute("DELETE FROM attendance WHERE student_id=?", (sid,))
    conn.execute("DELETE FROM fees WHERE student_id=?", (sid,))
    conn.execute("DELETE FROM students WHERE id=?", (sid,))
    conn.commit(); conn.close()

def get_students(search="", class_filter="All", status_filter="active", session_type=None, board_filter="All"):
    conn = get_conn()
    q = "SELECT * FROM students WHERE 1=1"; args = []
    if status_filter != "All":
        q += " AND status=?"; args.append(status_filter)
    if class_filter != "All":
        q += " AND class_name=?"; args.append(class_filter)
    if board_filter in BOARDS:
        q += " AND board=?"; args.append(board_filter)
    frag, fargs = _sess_filter(session_type)
    q += frag; args += fargs
    if search:
        q += " AND (name LIKE ? OR father_name LIKE ? OR phone LIKE ?)"; args += [f"%{search}%"] * 3
    q += " ORDER BY session_type, class_name, section, name"
    rows = conn.execute(q, args).fetchall(); conn.close()
    return [dict(r) for r in rows]

def get_student(student_id):
    conn = get_conn()
    r = conn.execute("SELECT * FROM students WHERE id=?", (student_id,)).fetchone()
    conn.close()
    return dict(r) if r else None

def get_classes(session_type=None):
    conn = get_conn()
    frag, args = _sess_filter(session_type)
    rows = conn.execute(f"SELECT DISTINCT class_name FROM students WHERE class_name IS NOT NULL{frag} ORDER BY class_name", args).fetchall()
    conn.close()
    return [r[0] for r in rows]

def import_students_csv(file_bytes):
    """Bulk-add students from CSV bytes. Columns: name,class_name,section,session_type,monthly_fee,phone[,father_name].
    Returns (added, skipped, errors)."""
    added, skipped, errors = 0, 0, []
    try:
        text = file_bytes.decode("utf-8-sig")
    except Exception:
        return 0, 0, ["File is not valid UTF-8 text. Save the CSV as UTF-8 and try again."]
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or "name" not in [f.strip().lower() for f in reader.fieldnames]:
        return 0, 0, ["CSV must have a header row including at least: name,class_name,section,session_type,monthly_fee,phone"]
    today_iso = date.today().isoformat()
    conn = get_conn()
    for lineno, row in enumerate(reader, start=2):
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
        name = row.get("name", "")
        if not name:
            skipped += 1; errors.append(f"Row {lineno}: name is empty — skipped."); continue
        sess = row.get("session_type", "Academy").strip().title() or "Academy"
        if sess not in SESSION_TYPES:
            skipped += 1; errors.append(f"Row {lineno}: session_type must be Academy or School — skipped."); continue
        try:
            fee = float(row.get("monthly_fee") or 0)
            if fee < 0:
                raise ValueError
        except ValueError:
            skipped += 1; errors.append(f"Row {lineno}: monthly_fee must be a number ≥ 0 — skipped."); continue
        phone = row.get("phone", "")
        if not valid_phone(phone):
            skipped += 1; errors.append(f"Row {lineno}: phone looks invalid — skipped."); continue
        board_raw = row.get("board", "").strip()
        board = next((b for b in BOARDS if b.lower() == board_raw.lower()), "Punjab Board") if board_raw else "Punjab Board"
        if board_raw and board_raw.lower() not in [b.lower() for b in BOARDS]:
            skipped += 1; errors.append(f"Row {lineno}: board must be Punjab Board, Federal Board or Other — skipped."); continue
        conn.execute("INSERT INTO students(name,father_name,class_name,section,phone,monthly_fee,admission_date,status,session_type,board,roll_no) VALUES(?,?,?,?,?,?,?, 'active', ?, ?, ?)",
                     (name, row.get("father_name", ""), row.get("class_name", ""), row.get("section", ""), phone, fee, today_iso, sess, board, row.get("roll_no", "")))
        added += 1
    assign_missing_roll_numbers(conn)  # auto-number anyone imported without a roll_no
    conn.close()
    return added, skipped, errors

# ---------- Attendance ----------
def mark_attendance(student_id, att_date, status):
    conn = get_conn(); conn.execute("INSERT OR REPLACE INTO attendance(student_id,att_date,status) VALUES(?,?,?)", (student_id, att_date, status)); conn.commit(); conn.close()

# ---------- Register-style marking (P ✓ / A ✗ / L tick boxes, one per student) ----------
REGISTER_STATUSES = ("Present", "Absent", "Leave")
_REGISTER_KEYS = ("present", "absent", "leave")

def register_row_status(present, absent, leave):
    """One register row -> status. Exactly one tick = that status; no tick = None (unmarked);
    more than one tick = 'MULTI' (invalid — the UI prevents this, save_register skips it)."""
    ticks = [s for s, v in zip(REGISTER_STATUSES, (present, absent, leave)) if v]
    if len(ticks) == 1:
        return ticks[0]
    if len(ticks) == 0:
        return None
    return "MULTI"

def enforce_single_status(prev_rows, new_rows):
    """Radio-button behaviour for the register grid: a student can have only ONE ticked box.
    Rows are dicts with student_id + present/absent/leave booleans. When a row ends up with
    2+ ticks, keep the box that changed since prev_rows (the teacher's latest tap) and clear
    the others; if that is ambiguous, a deliberate Absent/Leave mark wins over Present.
    Returns a new list of row dicts (inputs are not mutated)."""
    prev_by_id = {r["student_id"]: r for r in prev_rows}
    out = []
    for r in new_rows:
        row = dict(r)
        ticks = [k for k in _REGISTER_KEYS if row.get(k)]
        if len(ticks) > 1:
            prev = prev_by_id.get(row["student_id"], {})
            changed = [k for k in ticks if not prev.get(k)]
            if len(changed) == 1:
                keep = changed[0]
            else:
                keep = next(k for k in ("absent", "leave", "present") if k in ticks)
            for k in _REGISTER_KEYS:
                row[k] = (k == keep)
        out.append(row)
    return out

def register_counts(rows):
    """Live register totals: {'Present': n, 'Absent': n, 'Leave': n, 'Unmarked': n}."""
    counts = {"Present": 0, "Absent": 0, "Leave": 0, "Unmarked": 0}
    for r in rows:
        st = register_row_status(r.get("present"), r.get("absent"), r.get("leave"))
        counts[st if st in counts else "Unmarked"] += 1
    return counts

def save_register(att_date, rows):
    """Save one day's register. Rows with exactly one tick are written (INSERT OR REPLACE, so
    re-saving the same day corrects earlier marks). Rows with no tick are left unmarked; rows
    with multiple ticks are skipped. Returns (saved, skipped_unmarked, skipped_multi)."""
    saved = unmarked = multi = 0
    conn = get_conn()
    for r in rows:
        st = register_row_status(r.get("present"), r.get("absent"), r.get("leave"))
        if st is None:
            unmarked += 1
            continue
        if st == "MULTI":
            multi += 1
            continue
        conn.execute("INSERT OR REPLACE INTO attendance(student_id,att_date,status) VALUES(?,?,?)",
                     (r["student_id"], att_date, st))
        saved += 1
    conn.commit(); conn.close()
    return saved, unmarked, multi

def get_attendance(att_date=None, month=None, session_type=None, board_filter="All"):
    conn = get_conn()
    frag, args = _sess_filter(session_type, alias="s.")
    if board_filter in BOARDS:
        frag += " AND s.board=?"; args = args + [board_filter]
    base = "SELECT a.*, s.name, s.class_name, s.section, s.session_type, s.board, s.roll_no FROM attendance a JOIN students s ON a.student_id=s.id"
    if att_date:
        rows = conn.execute(f"{base} WHERE a.att_date=?{frag} ORDER BY s.session_type,s.class_name,s.name", [att_date] + args).fetchall()
    elif month:
        rows = conn.execute(f"{base} WHERE substr(a.att_date,1,7)=?{frag} ORDER BY a.att_date,s.name", [month] + args).fetchall()
    else:
        rows = conn.execute(f"{base} WHERE 1=1{frag}", args).fetchall()
    conn.close(); return [dict(r) for r in rows]

# ---------- Monthly attendance sheet (Excel-register style: ID | Name | 1..31 | Total) ----------
SHEET_CODE_TO_STATUS = {"P": "Present", "A": "Absent", "L": "Leave"}
STATUS_TO_SHEET_CODE = {v: k for k, v in SHEET_CODE_TO_STATUS.items()}

def days_in_month(month):
    """'YYYY-MM' -> number of days in that month (28-31)."""
    y, m = int(month[:4]), int(month[5:7])
    return calendar.monthrange(y, m)[1]

def monthly_attendance_sheet(month, session_type=None, board_filter="All", class_filter="All"):
    """Data for the monthly register sheet.
    Returns (students, marks, ndays):
      students — active students matching the filters, sorted by roll number
      marks — {(student_id, day): 'P'/'A'/'L'} for the given month
      ndays — number of days in the month"""
    students = get_students(class_filter=class_filter, status_filter="active",
                            session_type=session_type, board_filter=board_filter)
    students = sort_students_by_roll(students)
    ids = {s["id"] for s in students}
    marks = {}
    for r in get_attendance(month=month, session_type=session_type, board_filter=board_filter):
        if r["student_id"] in ids:
            code = STATUS_TO_SHEET_CODE.get(r["status"])
            if code:
                marks[(r["student_id"], int(r["att_date"][8:10]))] = code
    return students, marks, days_in_month(month)

def sheet_present_total(marks, student_id):
    """Total Attendance for one student = count of 'P' days (matches the Excel sheet)."""
    return sum(1 for (sid, _d), code in marks.items() if sid == student_id and code == "P")

def save_monthly_sheet(month, rows):
    """Save an edited monthly sheet back to the attendance table.
    rows: [{'student_id': int, 'name': str, 'cells': {day: 'P'/'A'/'L'/''}}, ...]
    Every cell is validated first (only P/A/L/blank, case-insensitive); if any cell is
    invalid, ValueError is raised with a friendly message and NOTHING is saved.
    Non-blank cells are written (INSERT OR REPLACE, so corrections overwrite);
    blank cells delete any existing mark for that day (clearing a cell unmarks it).
    Returns (saved, cleared)."""
    problems = []
    cleaned = []
    ndays = days_in_month(month)
    for r in rows:
        cells = {}
        for day, raw in (r.get("cells") or {}).items():
            v = "" if (raw is None or (isinstance(raw, float) and raw != raw)) else str(raw).strip().upper()
            if v == "":
                cells[int(day)] = ""
            elif v in SHEET_CODE_TO_STATUS:
                cells[int(day)] = v
            else:
                problems.append(f"'{raw}' for {r.get('name', 'student')} on day {day}")
        cleaned.append((r["student_id"], cells))
    if problems:
        shown = "; ".join(problems[:5])
        more = f" (+{len(problems) - 5} more)" if len(problems) > 5 else ""
        raise ValueError(
            f"Invalid attendance entry: {shown}{more}. "
            "Use only P (Present), A (Absent), L (Leave) or leave the cell blank. Nothing was saved.")
    saved = cleared = 0
    conn = get_conn()
    for sid, cells in cleaned:
        for day, code in cells.items():
            if day < 1 or day > ndays:
                continue
            att_date = f"{month}-{day:02d}"
            if code:
                conn.execute("INSERT OR REPLACE INTO attendance(student_id,att_date,status) VALUES(?,?,?)",
                             (sid, att_date, SHEET_CODE_TO_STATUS[code]))
                saved += 1
            else:
                cur = conn.execute("DELETE FROM attendance WHERE student_id=? AND att_date=?", (sid, att_date))
                cleared += cur.rowcount
    conn.commit(); conn.close()
    return saved, cleared

def attendance_percent(student_id, month=None):
    conn = get_conn()
    if month:
        rows = conn.execute("SELECT status, COUNT(*) c FROM attendance WHERE student_id=? AND substr(att_date,1,7)=? GROUP BY status", (student_id, month)).fetchall()
    else:
        rows = conn.execute("SELECT status, COUNT(*) c FROM attendance WHERE student_id=? GROUP BY status", (student_id,)).fetchall()
    conn.close()
    total = sum(r[1] for r in rows); present = sum(r[1] for r in rows if r[0] == "Present")
    return (round(present / total * 100, 1) if total else 0), total, present

# ---------- Fees ----------
def record_fee(student_id, month, due, paid, paid_date, method, note=""):
    if due is None or float(due) < 0 or paid is None or float(paid) < 0:
        raise ValueError("Fee amounts cannot be negative.")
    conn = get_conn(); conn.execute("INSERT OR REPLACE INTO fees(student_id,month,amount_due,amount_paid,paid_date,method,note) VALUES(?,?,?,?,?,?,?)", (student_id, month, due, paid, paid_date, method, note)); conn.commit(); conn.close()

def get_fees(month=None, session_type=None, board_filter="All"):
    conn = get_conn()
    frag, args = _sess_filter(session_type, alias="s.")
    if board_filter in BOARDS:
        frag += " AND s.board=?"; args = args + [board_filter]
    base = "SELECT f.*, s.name, s.class_name, s.phone, s.monthly_fee, s.session_type, s.board FROM fees f JOIN students s ON f.student_id=s.id"
    if month:
        rows = conn.execute(f"{base} WHERE f.month=?{frag} ORDER BY s.session_type,s.class_name,s.name", [month] + args).fetchall()
    else:
        rows = conn.execute(f"{base} WHERE 1=1{frag} ORDER BY f.month DESC,s.name", args).fetchall()
    conn.close(); return [dict(r) for r in rows]

def get_defaulters(month, session_type=None, board_filter="All"):
    conn = get_conn()
    frag, args = _sess_filter(session_type, alias="s.")
    if board_filter in BOARDS:
        frag += " AND s.board=?"; args = args + [board_filter]
    rows = conn.execute(f"""SELECT s.id, s.name, s.class_name, s.section, s.phone, s.monthly_fee, s.session_type, s.board,
        COALESCE(f.amount_due, s.monthly_fee) as due, COALESCE(f.amount_paid,0) as paid
        FROM students s LEFT JOIN fees f ON f.student_id=s.id AND f.month=?
        WHERE s.status='active' AND COALESCE(f.amount_paid,0) < COALESCE(f.amount_due, s.monthly_fee){frag}
        ORDER BY s.session_type, s.class_name, s.name""", [month] + args).fetchall()
    conn.close(); return [dict(r) for r in rows]

def student_fee_status(student_id, month=None):
    month = month or date.today().strftime("%Y-%m")
    conn = get_conn()
    s = conn.execute("SELECT monthly_fee FROM students WHERE id=?", (student_id,)).fetchone()
    f = conn.execute("SELECT amount_due, amount_paid, paid_date, method FROM fees WHERE student_id=? AND month=?", (student_id, month)).fetchone()
    conn.close()
    due = float(f[0]) if f else float(s[0] or 0) if s else 0
    paid = float(f[1]) if f else 0
    return {"month": month, "due": due, "paid": paid, "balance": due - paid,
            "paid_date": f[2] if f else None, "method": f[3] if f else None,
            "status": "Paid" if due > 0 and paid >= due else ("Partial" if paid > 0 else "Pending")}

# ---------- Dashboard / charts ----------
def dashboard_stats(session_type=None):
    conn = get_conn(); today = date.today().isoformat(); cur_month = date.today().strftime("%Y-%m")
    frag, args = _sess_filter(session_type)
    total = conn.execute(f"SELECT COUNT(*) FROM students WHERE status='active'{frag}", args).fetchone()[0]
    frag_s, args_s = _sess_filter(session_type, alias="s.")
    att_today = conn.execute(f"SELECT a.status, COUNT(*) FROM attendance a JOIN students s ON a.student_id=s.id WHERE a.att_date=?{frag_s} GROUP BY a.status", [today] + args_s).fetchall()
    att_total = sum(r[1] for r in att_today); att_present = sum(r[1] for r in att_today if r[0] == "Present")
    att_pct = round(att_present / att_total * 100, 1) if att_total else 0
    fee_row = conn.execute(f"SELECT COALESCE(SUM(f.amount_due),0), COALESCE(SUM(f.amount_paid),0) FROM fees f JOIN students s ON f.student_id=s.id WHERE f.month=?{frag_s}", [cur_month] + args_s).fetchone()
    recent_fees = conn.execute(f"SELECT f.*, s.name FROM fees f JOIN students s ON f.student_id=s.id WHERE f.amount_paid>0{frag_s} ORDER BY f.paid_date DESC LIMIT 5", args_s).fetchall()
    conn.close()
    return {"total_students": total, "today_pct": att_pct, "today_present": att_present, "today_total": att_total,
            "month_due": fee_row[0], "month_collected": fee_row[1], "month_pending": fee_row[0] - fee_row[1],
            "recent_fees": [dict(r) for r in recent_fees]}

def session_comparison():
    """School vs Academy headline numbers for the Both-mode dashboard."""
    out = {}
    for sess in SESSION_TYPES:
        out[sess] = dashboard_stats(session_type=sess)
    return out

def attendance_last_n_days(days=14, session_type=None):
    conn = get_conn()
    frag, args = _sess_filter(session_type, alias="s.")
    today = date.today(); out = []
    for d in range(days - 1, -1, -1):
        dt = (today - timedelta(days=d)).isoformat()
        rows = conn.execute(f"SELECT a.status, COUNT(*) FROM attendance a JOIN students s ON a.student_id=s.id WHERE a.att_date=?{frag} GROUP BY a.status", [dt] + args).fetchall()
        total = sum(r[1] for r in rows); present = sum(r[1] for r in rows if r[0] == "Present")
        out.append({"date": dt, "pct": round(present / total * 100, 1) if total else 0, "present": present, "total": total})
    conn.close(); return out

def fee_collection_last_n_months(months=6, session_type=None):
    conn = get_conn()
    frag, args = _sess_filter(session_type, alias="s.")
    today = date.today(); y, m = today.year, today.month; keys = []
    for _ in range(months):
        keys.append(f"{y:04d}-{m:02d}"); m -= 1
        if m == 0:
            m = 12; y -= 1
    keys.reverse(); out = []
    for mk in keys:
        row = conn.execute(f"SELECT COALESCE(SUM(f.amount_due),0), COALESCE(SUM(f.amount_paid),0) FROM fees f JOIN students s ON f.student_id=s.id WHERE f.month=?{frag}", [mk] + args).fetchone()
        due, collected = float(row[0] or 0), float(row[1] or 0)
        out.append({"month": mk, "collected": collected, "pending": due - collected, "due": due})
    conn.close(); return out

def students_by_class(session_type=None):
    conn = get_conn()
    frag, args = _sess_filter(session_type)
    rows = conn.execute(f"SELECT class_name, COUNT(*) FROM students WHERE status='active' AND class_name IS NOT NULL{frag} GROUP BY class_name ORDER BY class_name", args).fetchall()
    conn.close()
    return [{"class_name": r[0], "count": r[1]} for r in rows]

def class_attendance_percent(month, session_type=None):
    conn = get_conn()
    frag, args = _sess_filter(session_type, alias="s.")
    rows = conn.execute(f"SELECT s.class_name, a.status, COUNT(*) FROM attendance a JOIN students s ON a.student_id=s.id WHERE substr(a.att_date,1,7)=?{frag} GROUP BY s.class_name, a.status", [month] + args).fetchall()
    conn.close()
    agg = {}
    for cls, status, cnt in rows:
        a = agg.setdefault(cls or "—", {"present": 0, "total": 0})
        a["total"] += cnt
        if status == "Present":
            a["present"] += cnt
    return [{"class_name": cls, "pct": round(v["present"] / v["total"] * 100, 1) if v["total"] else 0, "present": v["present"], "total": v["total"]} for cls, v in sorted(agg.items())]

def attendance_counts_for_date(att_date, class_filter=None, session_type=None):
    conn = get_conn()
    frag, args = _sess_filter(session_type, alias="s.")
    q = f"SELECT a.status, COUNT(*) FROM attendance a JOIN students s ON a.student_id=s.id WHERE a.att_date=?{frag}"
    params = [att_date] + args
    if class_filter:
        q += " AND s.class_name=?"; params.append(class_filter)
    rows = conn.execute(q + " GROUP BY a.status", params).fetchall()
    conn.close()
    counts = {"Present": 0, "Absent": 0, "Leave": 0}
    for status, cnt in rows:
        if status in counts:
            counts[status] = cnt
    return counts

def recent_month_options(months=6):
    today = date.today(); y, m = today.year, today.month; out = []
    for _ in range(months):
        out.append(f"{y:04d}-{m:02d}"); m -= 1
        if m == 0:
            m = 12; y -= 1
    return out

# ---------- Tests & marks (Results module) ----------
def create_test(session_type, class_name, subject, test_name, total_marks, test_date):
    if session_type not in SESSION_TYPES:
        raise ValueError("Session type must be Academy or School.")
    if total_marks is None or float(total_marks) <= 0:
        raise ValueError("Total marks must be greater than 0.")
    conn = get_conn()
    cur = conn.execute("INSERT INTO tests(session_type,class_name,subject,test_name,total_marks,test_date) VALUES(?,?,?,?,?,?)",
                       (session_type, class_name, subject, test_name, float(total_marks), test_date))
    conn.commit(); tid = cur.lastrowid; conn.close(); return tid

def get_tests(session_type=None, class_name=None):
    conn = get_conn()
    q = "SELECT * FROM tests WHERE 1=1"; args = []
    frag, fargs = _sess_filter(session_type); q += frag; args += fargs
    if class_name:
        q += " AND class_name=?"; args.append(class_name)
    q += " ORDER BY test_date DESC, id DESC"
    rows = conn.execute(q, args).fetchall(); conn.close()
    return [dict(r) for r in rows]

def get_test(test_id):
    conn = get_conn()
    r = conn.execute("SELECT * FROM tests WHERE id=?", (test_id,)).fetchone()
    conn.close()
    return dict(r) if r else None

def delete_test(test_id):
    conn = get_conn()
    conn.execute("DELETE FROM marks WHERE test_id=?", (test_id,))
    conn.execute("DELETE FROM tests WHERE id=?", (test_id,))
    conn.commit(); conn.close()

def set_marks(test_id, marks_map):
    """marks_map: {student_id: obtained}. Validates 0 <= obtained <= total. Raises ValueError with friendly message."""
    test = get_test(test_id)
    if not test:
        raise ValueError("Test not found.")
    total = float(test["total_marks"])
    for sid, ob in marks_map.items():
        if ob is None:
            continue
        if float(ob) < 0 or float(ob) > total:
            raise ValueError(f"Marks for student #{sid} must be between 0 and {total:g}.")
    conn = get_conn()
    for sid, ob in marks_map.items():
        if ob is None:
            conn.execute("DELETE FROM marks WHERE test_id=? AND student_id=?", (test_id, sid))
        else:
            conn.execute("INSERT OR REPLACE INTO marks(test_id,student_id,obtained) VALUES(?,?,?)", (test_id, sid, float(ob)))
    conn.commit(); conn.close()

def get_marks_map(test_id):
    conn = get_conn()
    rows = conn.execute("SELECT student_id, obtained FROM marks WHERE test_id=?", (test_id,)).fetchall()
    conn.close()
    return {r[0]: r[1] for r in rows}

def _dense_ranks(sorted_values_desc):
    """Dense ranking: equal values share a rank; next distinct value gets rank+1. Input sorted desc."""
    ranks = []
    rank = 0; prev = None
    for v in sorted_values_desc:
        if prev is None or v != prev:
            rank += 1; prev = v
        ranks.append(rank)
    return ranks

def get_test_results(test_id):
    """Rows sorted by obtained desc with percentage + dense rank."""
    test = get_test(test_id)
    if not test:
        return []
    total = float(test["total_marks"])
    conn = get_conn()
    rows = conn.execute("""SELECT m.student_id, s.name, s.class_name, s.section, s.board, m.obtained
        FROM marks m JOIN students s ON m.student_id=s.id
        WHERE m.test_id=? ORDER BY m.obtained DESC, s.name""", (test_id,)).fetchall()
    conn.close()
    obtained_list = [float(r["obtained"]) for r in rows]
    ranks = _dense_ranks(obtained_list)
    out = []
    for r, rank in zip(rows, ranks):
        ob = float(r["obtained"])
        out.append({"student_id": r["student_id"], "name": r["name"], "class_name": r["class_name"],
                    "section": r["section"], "board": r["board"], "obtained": ob, "total": total,
                    "percentage": round(ob / total * 100, 1) if total else 0, "rank": rank})
    return out

def test_summary(test_id):
    results = get_test_results(test_id)
    if not results:
        return {"count": 0, "average": 0, "highest": 0, "lowest": 0, "pass_count": 0, "pass_percent": 0}
    pcts = [r["percentage"] for r in results]
    pass_count = sum(1 for p in pcts if p >= PASS_PERCENT)
    return {"count": len(results), "average": round(sum(pcts) / len(pcts), 1),
            "highest": max(pcts), "lowest": min(pcts), "pass_count": pass_count,
            "pass_percent": round(pass_count / len(results) * 100, 1)}

def student_results(student_id):
    """All test results for one student, oldest first, with percentage + rank in that test."""
    conn = get_conn()
    rows = conn.execute("""SELECT t.id as test_id, t.subject, t.test_name, t.total_marks, t.test_date,
        t.class_name, t.session_type, m.obtained
        FROM marks m JOIN tests t ON m.test_id=t.id
        WHERE m.student_id=? ORDER BY t.test_date, t.id""", (student_id,)).fetchall()
    conn.close()
    out = []
    for r in rows:
        total = float(r["total_marks"]); ob = float(r["obtained"])
        # rank within that test
        test_results = get_test_results(r["test_id"])
        rank = next((x["rank"] for x in test_results if x["student_id"] == student_id), None)
        out.append({"test_id": r["test_id"], "subject": r["subject"], "test_name": r["test_name"],
                    "class_name": r["class_name"], "session_type": r["session_type"],
                    "test_date": r["test_date"], "obtained": ob, "total": total,
                    "percentage": round(ob / total * 100, 1) if total else 0, "rank": rank,
                    "class_size": len(test_results)})
    return out

# ---------- Backup / restore / export ----------
def _table_rows_as_csv(conn, table):
    cur = conn.execute(f"SELECT * FROM {table}")
    cols = [d[0] for d in cur.description]
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(cols)
    for row in cur.fetchall():
        w.writerow(list(row))
    return buf.getvalue()

def create_backup_zip():
    """Return bytes of a ZIP containing a consistent academy.db copy + CSV exports of all data tables."""
    conn = get_conn()
    tmp_db = os.path.join(BACKUP_DIR, "_snapshot_tmp.db")
    os.makedirs(BACKUP_DIR, exist_ok=True)
    snap = sqlite3.connect(tmp_db)
    conn.backup(snap)
    snap.close()
    csvs = {}
    for table in ("students", "attendance", "fees", "tests", "marks", "timetable", "notices"):
        csvs[table] = _table_rows_as_csv(conn, table)
    conn.close()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(tmp_db, arcname="academy.db")
        for table, content in csvs.items():
            z.writestr(f"{table}.csv", content)
        z.writestr("backup_info.txt", f"Campus Manager Pro backup\nCreated: {datetime.now().isoformat()}\nRestore via Backup page (upload this ZIP).\n")
    try:
        os.remove(tmp_db)
    except OSError:
        pass
    return buf.getvalue()

def restore_from_bytes(data, filename):
    """Restore DB from uploaded ZIP (containing academy.db) or raw .db bytes.
    Validates integrity before replacing; keeps a pre-restore copy. Returns (ok, message)."""
    if not data:
        return False, "No file data received."
    os.makedirs(BACKUP_DIR, exist_ok=True)
    candidate = os.path.join(BACKUP_DIR, "_restore_candidate.db")
    try:
        if zipfile.is_zipfile(io.BytesIO(data)):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                names = z.namelist()
                db_name = next((n for n in names if n.endswith("academy.db")), None)
                if not db_name:
                    return False, "This ZIP does not contain academy.db. Please upload a backup ZIP created by Campus Manager Pro."
                with z.open(db_name) as src, open(candidate, "wb") as dst:
                    shutil.copyfileobj(src, dst)
        else:
            with open(candidate, "wb") as dst:
                dst.write(data)
    except Exception as e:
        return False, f"Could not read the uploaded file: {e}"
    ok, msg = integrity_check(candidate)
    if not ok:
        try:
            os.remove(candidate)
        except OSError:
            pass
        return False, f"Backup failed integrity check ({msg}). Current data was NOT changed."
    # keep a pre-restore safety copy of the current DB
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    pre = os.path.join(BACKUP_DIR, f"pre_restore_{ts}.db")
    try:
        if os.path.exists(DB_PATH):
            cur = get_conn()
            pre_conn = sqlite3.connect(pre)
            cur.backup(pre_conn)
            pre_conn.close(); cur.close()
        # remove WAL sidecars so the restored file is authoritative
        for suffix in ("-wal", "-shm"):
            side = DB_PATH + suffix
            if os.path.exists(side):
                os.remove(side)
        shutil.move(candidate, DB_PATH)
    except Exception as e:
        return False, f"Restore failed while replacing the database: {e}"
    init_db()  # ensure schema/migrations on restored DB
    ok2, msg2 = integrity_check()
    if not ok2:
        return False, f"Restored database failed post-check ({msg2}). Pre-restore copy kept at backups/{os.path.basename(pre)}."
    return True, f"Restore successful. Pre-restore safety copy saved as backups/{os.path.basename(pre)}."

def export_all_tables():
    """Return dict {table_name: list-of-dict rows} for Excel export."""
    conn = get_conn()
    out = {}
    for table in ("students", "attendance", "fees", "tests", "marks"):
        rows = conn.execute(f"SELECT * FROM {table}").fetchall()
        out[table] = [dict(r) for r in rows]
    conn.close()
    return out

# ---------- Level-up: Timetable ----------
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

def add_timetable_entry(session_type, class_name, section, day, start_time, end_time, subject, teacher):
    if session_type not in SESSION_TYPES:
        raise ValueError("Session type must be Academy or School.")
    if day not in DAYS:
        raise ValueError("Day must be Monday–Saturday.")
    if not (subject or "").strip():
        raise ValueError("Subject is required.")
    if not (class_name or "").strip():
        raise ValueError("Class is required.")
    if start_time and end_time and str(end_time) <= str(start_time):
        raise ValueError("End time must be after start time.")
    conn = get_conn()
    cur = conn.execute("INSERT INTO timetable(session_type,class_name,section,day,start_time,end_time,subject,teacher) VALUES(?,?,?,?,?,?,?,?)",
                       (session_type, class_name.strip(), (section or "").strip(), day, start_time, end_time, subject.strip(), (teacher or "").strip()))
    conn.commit(); tid = cur.lastrowid; conn.close(); return tid

def get_timetable(session_type=None, class_name=None, section=None):
    conn = get_conn()
    q = "SELECT * FROM timetable WHERE 1=1"; args = []
    frag, fargs = _sess_filter(session_type); q += frag; args += fargs
    if class_name:
        q += " AND class_name=?"; args.append(class_name)
    if section:
        q += " AND section=?"; args.append(section)
    rows = conn.execute(q, args).fetchall(); conn.close()
    out = [dict(r) for r in rows]
    out.sort(key=lambda r: (DAYS.index(r["day"]) if r["day"] in DAYS else 99, r["start_time"] or ""))
    return out

def delete_timetable_entry(entry_id):
    conn = get_conn()
    conn.execute("DELETE FROM timetable WHERE id=?", (entry_id,))
    conn.commit(); conn.close()

# ---------- Level-up: Notices ----------
NOTICE_AUDIENCES = ("All", "School", "Academy")

def add_notice(title, body, audience="All", notice_date=None):
    if not (title or "").strip():
        raise ValueError("Notice title is required.")
    if audience not in NOTICE_AUDIENCES:
        raise ValueError("Audience must be All, School or Academy.")
    conn = get_conn()
    cur = conn.execute("INSERT INTO notices(title,body,audience,notice_date) VALUES(?,?,?,?)",
                       (title.strip(), (body or "").strip(), audience, notice_date or date.today().isoformat()))
    conn.commit(); nid = cur.lastrowid; conn.close(); return nid

def get_notices(session_type=None, limit=None):
    """session_type='Academy'/'School' → notices for All + that session. None → everything."""
    conn = get_conn()
    if session_type in SESSION_TYPES:
        rows = conn.execute("SELECT * FROM notices WHERE audience IN ('All',?) ORDER BY notice_date DESC, id DESC", (session_type,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM notices ORDER BY notice_date DESC, id DESC").fetchall()
    conn.close()
    out = [dict(r) for r in rows]
    return out[:limit] if limit else out

def delete_notice(notice_id):
    conn = get_conn()
    conn.execute("DELETE FROM notices WHERE id=?", (notice_id,))
    conn.commit(); conn.close()

# ---------- Level-up: Low-attendance alerts ----------
def low_attendance_students(month, threshold=75.0, session_type=None, min_days=1):
    """Active students whose attendance % in `month` is below `threshold` (with >= min_days recorded days)."""
    students = get_students(status_filter="active", session_type=session_type)
    out = []
    for s in students:
        pct, total, present = attendance_percent(s["id"], month)
        if total >= min_days and pct < threshold:
            out.append({"id": s["id"], "name": s["name"], "class_name": s["class_name"],
                        "section": s["section"], "session_type": s["session_type"], "board": s.get("board", ""),
                        "phone": s.get("phone", ""), "pct": pct, "present": present, "total_days": total})
    out.sort(key=lambda r: (r["pct"], r["name"]))
    return out

# ---------- Level-up: Fee receipts / report card / class list data ----------
def get_fee_record(fee_id):
    """One fee row joined with student info (for receipts)."""
    conn = get_conn()
    r = conn.execute("""SELECT f.*, s.name, s.father_name, s.class_name, s.section, s.session_type, s.board, s.phone
        FROM fees f JOIN students s ON f.student_id=s.id WHERE f.id=?""", (fee_id,)).fetchone()
    conn.close()
    return dict(r) if r else None

def student_fee_history(student_id):
    conn = get_conn()
    rows = conn.execute("SELECT * FROM fees WHERE student_id=? ORDER BY month DESC", (student_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def grade_for_percentage(pct):
    if pct >= 90: return "A+"
    if pct >= 80: return "A"
    if pct >= 70: return "B"
    if pct >= 60: return "C"
    if pct >= 50: return "D"
    if pct >= PASS_PERCENT: return "E"
    return "F"

def student_report_card(student_id, month=None):
    """Combined monthly report-card data: attendance (month + overall), test results, fee status."""
    student = get_student(student_id)
    if not student:
        return None
    month = month or date.today().strftime("%Y-%m")
    pct_month, total_month, present_month = attendance_percent(student_id, month)
    pct_all, total_all, present_all = attendance_percent(student_id)
    results = student_results(student_id)
    month_results = [r for r in results if (r["test_date"] or "")[:7] == month]
    shown_results = month_results if month_results else results
    avg_pct = round(sum(r["percentage"] for r in shown_results) / len(shown_results), 1) if shown_results else None
    return {
        "student": student,
        "month": month,
        "attendance_month": {"pct": pct_month, "present": present_month, "total": total_month},
        "attendance_overall": {"pct": pct_all, "present": present_all, "total": total_all},
        "results": shown_results,
        "results_scope": "month" if month_results else "all",
        "average_percentage": avg_pct,
        "grade": grade_for_percentage(avg_pct) if avg_pct is not None else "—",
        "fee_status": student_fee_status(student_id, month),
        "fee_history": student_fee_history(student_id)[:6],
    }

def class_student_list(class_name, session_type=None, board_filter="All", month=None):
    """Class-wise student list with fee status + attendance % for `month` (for PDF/Excel export)."""
    month = month or date.today().strftime("%Y-%m")
    students = get_students(class_filter=class_name, status_filter="active", session_type=session_type, board_filter=board_filter)
    out = []
    for s in students:
        fs = student_fee_status(s["id"], month)
        pct, total, present = attendance_percent(s["id"], month)
        out.append({
            "id": s["id"], "name": s["name"], "father_name": s.get("father_name", ""),
            "class_name": s["class_name"], "section": s.get("section", ""),
            "session_type": s["session_type"], "board": s.get("board", ""),
            "phone": s.get("phone", ""), "monthly_fee": s.get("monthly_fee", 0),
            "fee_due": fs["due"], "fee_paid": fs["paid"], "fee_balance": fs["balance"],
            "fee_status": fs["status"], "attendance_pct": pct,
            "present_days": present, "total_days": total,
        })
    return out
