import sqlite3, hashlib, os
from datetime import date, timedelta
import random

DB_PATH = os.path.join(os.path.dirname(__file__), "academy.db")

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, father_name TEXT, class_name TEXT, section TEXT,
        phone TEXT, monthly_fee REAL DEFAULT 0, admission_date TEXT,
        status TEXT DEFAULT 'active', created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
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
    # defaults
    c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('academy_name','Raza Science Academy')")
    c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('admin_password',?)", (hash_pw("admin123"),))
    conn.commit()
    # seed if empty
    n = c.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    if n == 0:
        seed_data(conn)
    conn.close()

def seed_data(conn):
    c = conn.cursor()
    students = [
        ("Ali Raza","Muhammad Raza","Class 9","A","03001234567",3000),
        ("Fatima Noor","Ahmed Noor","Class 9","A","03007654321",3000),
        ("Hassan Javed","Javed Iqbal","Class 9","B","03211234567",3000),
        ("Ayesha Khan","Imran Khan","Class 10","A","03331234567",3500),
        ("Bilal Ahmed","Shahid Ahmed","Class 10","A","03451234567",3500),
        ("Zainab Tariq","Tariq Mehmood","Class 10","B","03011234567",3500),
        ("Usman Ghani","Abdul Ghani","Class 11","A","03121234567",4000),
        ("Mahnoor Fatima","Asif Mehmood","Class 11","A","03221234567",4000),
        ("Hamza Sheikh","Nadeem Sheikh","Class 11","B","03321234567",4000),
        ("Iqra Batool","Muhammad Aslam","Class 11","A","03421234567",4000),
        ("Shahzaib Ali","Zulfiqar Ali","Class 10","B","03021234567",3500),
        ("Noor Ul Ain","Khalid Mehmood","Class 9","B","03131234567",3000),
    ]
    today = date.today()
    adm = (today - timedelta(days=90)).isoformat()
    ids = []
    for name,father,cls,sec,phone,fee in students:
        c.execute("INSERT INTO students(name,father_name,class_name,section,phone,monthly_fee,admission_date,status) VALUES(?,?,?,?,?,?,?, 'active')",
                  (name,father,cls,sec,phone,fee,adm))
        ids.append(c.lastrowid)
    # attendance last 30 days weekdays
    random.seed(42)
    for d in range(30):
        dt = today - timedelta(days=d)
        if dt.weekday() == 6:  # Sunday off
            continue
        for sid in ids:
            r = random.random()
            st = "Present" if r < 0.85 else ("Absent" if r < 0.95 else "Leave")
            c.execute("INSERT OR IGNORE INTO attendance(student_id,att_date,status) VALUES(?,?,?)",(sid,dt.isoformat(),st))
    # fees: current month + last month
    cur_month = today.strftime("%Y-%m")
    last_month_dt = (today.replace(day=1) - timedelta(days=1))
    last_month = last_month_dt.strftime("%Y-%m")
    methods = ["Cash","Easypaisa","JazzCash","Bank"]
    for idx, sid in enumerate(ids):
        fee = students[idx][5]
        # last month all paid
        c.execute("INSERT OR IGNORE INTO fees(student_id,month,amount_due,amount_paid,paid_date,method) VALUES(?,?,?,?,?,?)",
                  (sid,last_month,fee,fee,last_month+"-05",random.choice(methods)))
        # current month: 8 paid, 4 pending (defaulters)
        if idx < 8:
            c.execute("INSERT OR IGNORE INTO fees(student_id,month,amount_due,amount_paid,paid_date,method) VALUES(?,?,?,?,?,?)",
                      (sid,cur_month,fee,fee,today.isoformat(),random.choice(methods)))
        else:
            c.execute("INSERT OR IGNORE INTO fees(student_id,month,amount_due,amount_paid) VALUES(?,?,?,0)",
                      (sid,cur_month,fee))
    conn.commit()

def get_setting(key, default=""):
    conn=get_conn(); r=conn.execute("SELECT value FROM settings WHERE key=?",(key,)).fetchone(); conn.close()
    return r[0] if r else default

def set_setting(key, value):
    conn=get_conn(); conn.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)",(key,value)); conn.commit(); conn.close()

def check_password(pw):
    return hash_pw(pw) == get_setting("admin_password", hash_pw("admin123"))

def add_student(name,father,cls,sec,phone,fee,adm,status="active"):
    conn=get_conn(); cur=conn.execute("INSERT INTO students(name,father_name,class_name,section,phone,monthly_fee,admission_date,status) VALUES(?,?,?,?,?,?,?,?)",(name,father,cls,sec,phone,fee,adm,status)); conn.commit(); sid=cur.lastrowid; conn.close(); return sid

def update_student(sid,name,father,cls,sec,phone,fee,adm,status):
    conn=get_conn(); conn.execute("UPDATE students SET name=?,father_name=?,class_name=?,section=?,phone=?,monthly_fee=?,admission_date=?,status=? WHERE id=?",(name,father,cls,sec,phone,fee,adm,status,sid)); conn.commit(); conn.close()

def delete_student(sid):
    conn=get_conn(); conn.execute("DELETE FROM attendance WHERE student_id=?",(sid,)); conn.execute("DELETE FROM fees WHERE student_id=?",(sid,)); conn.execute("DELETE FROM students WHERE id=?",(sid,)); conn.commit(); conn.close()

def get_students(search="", class_filter="All", status_filter="active"):
    conn=get_conn()
    q="SELECT * FROM students WHERE 1=1"; args=[]
    if status_filter!="All": q+=" AND status=?"; args.append(status_filter)
    if class_filter!="All": q+=" AND class_name=?"; args.append(class_filter)
    if search: q+=" AND (name LIKE ? OR father_name LIKE ? OR phone LIKE ?)"; args+= [f"%{search}%"]*3
    q+=" ORDER BY class_name, section, name"
    rows=conn.execute(q,args).fetchall(); conn.close(); return [dict(r) for r in rows]

def get_classes():
    conn=get_conn(); rows=conn.execute("SELECT DISTINCT class_name FROM students WHERE class_name IS NOT NULL ORDER BY class_name").fetchall(); conn.close(); return [r[0] for r in rows]

def mark_attendance(student_id, att_date, status):
    conn=get_conn(); conn.execute("INSERT OR REPLACE INTO attendance(student_id,att_date,status) VALUES(?,?,?)",(student_id,att_date,status)); conn.commit(); conn.close()

def get_attendance(att_date=None, month=None):
    conn=get_conn()
    if att_date: rows=conn.execute("SELECT a.*, s.name, s.class_name, s.section FROM attendance a JOIN students s ON a.student_id=s.id WHERE a.att_date=? ORDER BY s.class_name,s.name",(att_date,)).fetchall()
    elif month: rows=conn.execute("SELECT a.*, s.name, s.class_name, s.section FROM attendance a JOIN students s ON a.student_id=s.id WHERE substr(a.att_date,1,7)=? ORDER BY a.att_date,s.name",(month,)).fetchall()
    else: rows=conn.execute("SELECT a.*, s.name FROM attendance a JOIN students s ON a.student_id=s.id").fetchall()
    conn.close(); return [dict(r) for r in rows]

def attendance_percent(student_id, month=None):
    conn=get_conn()
    if month: rows=conn.execute("SELECT status, COUNT(*) c FROM attendance WHERE student_id=? AND substr(att_date,1,7)=? GROUP BY status",(student_id,month)).fetchall()
    else: rows=conn.execute("SELECT status, COUNT(*) c FROM attendance WHERE student_id=? GROUP BY status",(student_id,)).fetchall()
    conn.close()
    total=sum(r[1] for r in rows); present=sum(r[1] for r in rows if r[0]=="Present")
    return round(present/total*100,1) if total else 0, total, present

def record_fee(student_id, month, due, paid, paid_date, method, note=""):
    conn=get_conn(); conn.execute("INSERT OR REPLACE INTO fees(student_id,month,amount_due,amount_paid,paid_date,method,note) VALUES(?,?,?,?,?,?,?)",(student_id,month,due,paid,paid_date,method,note)); conn.commit(); conn.close()

def get_fees(month=None):
    conn=get_conn()
    if month: rows=conn.execute("SELECT f.*, s.name, s.class_name, s.phone, s.monthly_fee FROM fees f JOIN students s ON f.student_id=s.id WHERE f.month=? ORDER BY s.class_name,s.name",(month,)).fetchall()
    else: rows=conn.execute("SELECT f.*, s.name, s.class_name, s.phone FROM fees f JOIN students s ON f.student_id=s.id ORDER BY f.month DESC,s.name").fetchall()
    conn.close(); return [dict(r) for r in rows]

def get_defaulters(month):
    conn=get_conn()
    rows=conn.execute("""SELECT s.id, s.name, s.class_name, s.section, s.phone, s.monthly_fee,
        COALESCE(f.amount_due, s.monthly_fee) as due, COALESCE(f.amount_paid,0) as paid
        FROM students s LEFT JOIN fees f ON f.student_id=s.id AND f.month=?
        WHERE s.status='active' AND COALESCE(f.amount_paid,0) < COALESCE(f.amount_due, s.monthly_fee)
        ORDER BY s.class_name, s.name""",(month,)).fetchall()
    conn.close(); return [dict(r) for r in rows]

def dashboard_stats():
    conn=get_conn(); today=date.today().isoformat(); cur_month=date.today().strftime("%Y-%m")
    total=conn.execute("SELECT COUNT(*) FROM students WHERE status='active'").fetchone()[0]
    att_today=conn.execute("SELECT status, COUNT(*) FROM attendance WHERE att_date=? GROUP BY status",(today,)).fetchall()
    att_total=sum(r[1] for r in att_today); att_present=sum(r[1] for r in att_today if r[0]=="Present")
    att_pct=round(att_present/att_total*100,1) if att_total else 0
    fee_row=conn.execute("SELECT COALESCE(SUM(amount_due),0), COALESCE(SUM(amount_paid),0) FROM fees WHERE month=?",(cur_month,)).fetchone()
    recent_fees=conn.execute("SELECT f.*, s.name FROM fees f JOIN students s ON f.student_id=s.id WHERE f.amount_paid>0 ORDER BY f.paid_date DESC LIMIT 5").fetchall()
    conn.close()
    return {"total_students":total,"today_pct":att_pct,"today_present":att_present,"today_total":att_total,
            "month_due":fee_row[0],"month_collected":fee_row[1],"month_pending":fee_row[0]-fee_row[1],
            "recent_fees":[dict(r) for r in recent_fees]}

# --- Read-only helpers for charts / UI (added for UI upgrade; schema unchanged) ---

def attendance_last_n_days(days=14):
    """Return list of {date, pct, present, total} for the last N days (oldest first)."""
    conn = get_conn()
    today = date.today()
    out = []
    for d in range(days - 1, -1, -1):
        dt = (today - timedelta(days=d)).isoformat()
        rows = conn.execute(
            "SELECT status, COUNT(*) FROM attendance WHERE att_date=? GROUP BY status", (dt,)
        ).fetchall()
        total = sum(r[1] for r in rows)
        present = sum(r[1] for r in rows if r[0] == "Present")
        pct = round(present / total * 100, 1) if total else 0
        out.append({"date": dt, "pct": pct, "present": present, "total": total})
    conn.close()
    return out

def fee_collection_last_n_months(months=6):
    """Return list of {month, collected, pending, due} for last N months (oldest first)."""
    conn = get_conn()
    today = date.today()
    out = []
    # build month keys
    y, m = today.year, today.month
    keys = []
    for _ in range(months):
        keys.append(f"{y:04d}-{m:02d}")
        m -= 1
        if m == 0:
            m = 12; y -= 1
    keys.reverse()
    for mk in keys:
        row = conn.execute(
            "SELECT COALESCE(SUM(amount_due),0), COALESCE(SUM(amount_paid),0) FROM fees WHERE month=?", (mk,)
        ).fetchone()
        due, collected = float(row[0] or 0), float(row[1] or 0)
        out.append({"month": mk, "collected": collected, "pending": due - collected, "due": due})
    conn.close()
    return out

def students_by_class():
    """Return list of {class_name, count} for active students."""
    conn = get_conn()
    rows = conn.execute(
        "SELECT class_name, COUNT(*) FROM students WHERE status='active' AND class_name IS NOT NULL "
        "GROUP BY class_name ORDER BY class_name"
    ).fetchall()
    conn.close()
    return [{"class_name": r[0], "count": r[1]} for r in rows]

def class_attendance_percent(month):
    """Return list of {class_name, pct, present, total} for a month (YYYY-MM)."""
    conn = get_conn()
    rows = conn.execute(
        "SELECT s.class_name, a.status, COUNT(*) FROM attendance a "
        "JOIN students s ON a.student_id=s.id WHERE substr(a.att_date,1,7)=? "
        "GROUP BY s.class_name, a.status", (month,)
    ).fetchall()
    conn.close()
    agg = {}
    for cls, status, cnt in rows:
        a = agg.setdefault(cls or "—", {"present": 0, "total": 0})
        a["total"] += cnt
        if status == "Present":
            a["present"] += cnt
    out = []
    for cls in sorted(agg.keys()):
        t, p = agg[cls]["total"], agg[cls]["present"]
        out.append({"class_name": cls, "pct": round(p / t * 100, 1) if t else 0, "present": p, "total": t})
    return out

def attendance_counts_for_date(att_date, class_filter=None):
    """Return {Present, Absent, Leave} counts for a date, optionally per class."""
    conn = get_conn()
    if class_filter:
        rows = conn.execute(
            "SELECT a.status, COUNT(*) FROM attendance a JOIN students s ON a.student_id=s.id "
            "WHERE a.att_date=? AND s.class_name=? GROUP BY a.status", (att_date, class_filter)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT status, COUNT(*) FROM attendance WHERE att_date=? GROUP BY status", (att_date,)
        ).fetchall()
    conn.close()
    counts = {"Present": 0, "Absent": 0, "Leave": 0}
    for status, cnt in rows:
        if status in counts:
            counts[status] = cnt
    return counts

def recent_month_options(months=6):
    """Return list of YYYY-MM strings, current month first."""
    today = date.today()
    y, m = today.year, today.month
    out = []
    for _ in range(months):
        out.append(f"{y:04d}-{m:02d}")
        m -= 1
        if m == 0:
            m = 12; y -= 1
    return out
