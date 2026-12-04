import streamlit as st
import pandas as pd
from datetime import date
import io, urllib.parse
import db

st.set_page_config(page_title="Academy Manager", page_icon="🎓", layout="wide")

# ---------- Theme (light theme is forced in .streamlit/config.toml — keep text dark-on-light) ----------
st.markdown("""<style>
.stApp{background:#f7fafc;color:#0f2a44}
section[data-testid="stSidebar"]{background:linear-gradient(180deg,#0f2a44 0%,#123a5c 100%)}
section[data-testid="stSidebar"] *{color:#fff !important}
section[data-testid="stSidebar"] .stRadio label{color:#fff !important}
h1,h2,h3,p,span,label{color:#0f2a44}
.stButton>button{background:#0e9a8b;color:#fff;border:none;border-radius:10px;padding:.55rem 1rem;font-weight:600;transition:all .15s ease;box-shadow:0 2px 6px rgba(14,154,139,.25)}
.stButton>button:hover{background:#0b7d70;transform:translateY(-1px);box-shadow:0 4px 10px rgba(14,154,139,.35)}
.stButton>button:active{transform:translateY(0)}
.stDownloadButton>button{background:#0f2a44;color:#fff;border:none;border-radius:10px;font-weight:600;transition:all .15s ease}
.stDownloadButton>button:hover{background:#1a456e;transform:translateY(-1px)}
a[data-testid="stLinkButton"]{border-radius:10px !important;font-weight:600}
.metric-card{background:#fff;border-radius:12px;padding:16px;box-shadow:0 2px 8px rgba(0,0,0,.08)}
/* Login banner */
.login-banner{background:linear-gradient(120deg,#0f2a44 0%,#0e9a8b 100%);border-radius:18px;padding:28px 24px;text-align:center;box-shadow:0 8px 24px rgba(15,42,68,.25);margin-bottom:18px}
.login-banner h1{color:#fff !important;margin:0;font-size:2rem}
.login-banner p{color:#d7f3ef !important;margin:6px 0 0 0}
.login-banner .ur{color:#bfe9e2 !important;font-size:1.05rem}
/* Feature cards */
.feature-card{background:#fff;border-radius:14px;padding:16px 12px;text-align:center;box-shadow:0 3px 10px rgba(15,42,68,.08);border-top:4px solid #0e9a8b;height:100%}
.feature-card .ic{font-size:1.7rem;line-height:1}
.feature-card .t{font-weight:700;color:#0f2a44;margin-top:6px}
.feature-card .d{color:#5a6b7d;font-size:.85rem;margin-top:2px}
/* Login box */
.login-box{background:#fff;border-radius:16px;padding:20px 18px;box-shadow:0 4px 16px rgba(15,42,68,.10);border:1px solid #e3edf5}
/* KPI cards */
.kpi-card{background:#fff;border-radius:14px;padding:16px 16px 12px 16px;box-shadow:0 3px 10px rgba(15,42,68,.08);border-left:6px solid #0e9a8b;height:100%}
.kpi-card .ic{font-size:1.4rem}
.kpi-card .lbl{color:#5a6b7d;font-size:.82rem;font-weight:600;text-transform:uppercase;letter-spacing:.03em}
.kpi-card .val{color:#0f2a44;font-size:1.55rem;font-weight:800;line-height:1.15;margin-top:2px}
.kpi-card .sub{color:#5a6b7d;font-size:.85rem;margin-top:2px}
.kpi-teal{border-left-color:#0e9a8b}.kpi-navy{border-left-color:#0f2a44}.kpi-green{border-left-color:#22a06b}.kpi-amber{border-left-color:#e8a13a}
/* Chips */
.chip{display:inline-block;padding:6px 14px;border-radius:999px;font-weight:700;font-size:.9rem;margin-right:6px;margin-bottom:6px}
.chip-p{background:#e3f6ef;color:#0b7d4f !important;border:1px solid #a9e3c8}
.chip-a{background:#fdecec;color:#b42318 !important;border:1px solid #f5b5b0}
.chip-l{background:#fff4e0;color:#9a6200 !important;border:1px solid #f2d492}
/* Cards */
.soft-card{background:#fff;border-radius:14px;padding:16px;box-shadow:0 3px 10px rgba(15,42,68,.07);border:1px solid #e8f0f6;margin-bottom:12px}
.def-card{background:#fff;border-radius:14px;padding:14px 16px;box-shadow:0 3px 10px rgba(15,42,68,.07);border-left:6px solid #e8a13a;margin-bottom:10px}
.def-card .nm{font-weight:800;color:#0f2a44;font-size:1.02rem}
.def-card .meta{color:#5a6b7d;font-size:.9rem}
.def-card .bal{color:#b42318;font-weight:800}
.badge{display:inline-block;padding:2px 10px;border-radius:999px;font-size:.78rem;font-weight:700}
.badge-active{background:#e3f6ef;color:#0b7d4f !important}
.badge-left{background:#eef2f6;color:#5a6b7d !important}
/* Footer */
.app-footer{text-align:center;color:#8aa0b5;font-size:.82rem;padding:18px 8px 6px 8px;border-top:1px solid #e3edf5;margin-top:22px}
.app-footer *{color:#8aa0b5 !important}
/* Tabs / inputs polish */
.stTabs [data-baseweb="tab"]{font-weight:600}
div[data-testid="stExpander"]{border-radius:12px;border:1px solid #e3edf5;background:#fff}
div[data-testid="stDataFrame"]{border-radius:12px;overflow:hidden}
@media (max-width:640px){.login-banner h1{font-size:1.5rem}.kpi-card .val{font-size:1.3rem}}
</style>""", unsafe_allow_html=True)

db.init_db()
academy = db.get_setting("academy_name", "Raza Science Academy")

PAGES = ["📊 Dashboard", "👥 Students / طلباء", "✅ Attendance / حاضری", "💰 Fees / فیس", "📄 Reports / رپورٹس", "⚙️ Settings / سیٹنگز"]

# Login
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "nav_page" not in st.session_state:
    st.session_state.nav_page = PAGES[0]

def go_to(page_name):
    st.session_state.nav_page = page_name
    st.rerun()

if not st.session_state.logged_in:
    st.markdown(f"""<div class="login-banner">
        <h1>🎓 {academy}</h1>
        <p>Academy Manager — Attendance &amp; Fee Register</p>
        <p class="ur">حاضری اور فیس رجسٹر</p>
    </div>""", unsafe_allow_html=True)

    f1, f2, f3 = st.columns(3)
    with f1:
        st.markdown("""<div class="feature-card"><div class="ic">✅</div><div class="t">Attendance / حاضری</div><div class="d">Daily marking, monthly register &amp; % reports</div></div>""", unsafe_allow_html=True)
    with f2:
        st.markdown("""<div class="feature-card"><div class="ic">💰</div><div class="t">Fees / فیس</div><div class="d">Collection, defaulters &amp; WhatsApp reminders</div></div>""", unsafe_allow_html=True)
    with f3:
        st.markdown("""<div class="feature-card"><div class="ic">📄</div><div class="t">Reports / رپورٹس</div><div class="d">One-tap Excel exports for everything</div></div>""", unsafe_allow_html=True)

    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        st.markdown('<div class="login-box">', unsafe_allow_html=True)
        st.markdown("#### 🔐 Admin Login / ایڈمن لاگ ان")
        pw = st.text_input("Admin Password / پاس ورڈ", type="password", placeholder="Enter password")
        if st.button("Login / لاگ ان ➜", use_container_width=True):
            if db.check_password(pw):
                st.session_state.logged_in = True
                st.rerun()
            else:
                st.error("Wrong password. Default: admin123 (change in Settings)")
        st.caption("Demo login: admin123 — please change after first login.")
        st.markdown("</div>", unsafe_allow_html=True)
    st.markdown(f'<div class="app-footer">🎓 {academy} • Academy Manager — Attendance &amp; Fee Register</div>', unsafe_allow_html=True)
    st.stop()

# Sidebar
with st.sidebar:
    st.markdown(f"### 🎓 {academy}")
    st.caption("Academy Manager")
    page = st.radio("Menu / مینو", PAGES, index=PAGES.index(st.session_state.nav_page) if st.session_state.nav_page in PAGES else 0, key="nav_radio")
    st.session_state.nav_page = page
    st.markdown("---")
    if st.button("🚪 Logout"):
        st.session_state.logged_in = False
        st.rerun()

today = date.today()
cur_month = today.strftime("%Y-%m")

def excel_download(df, filename, label):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        df.to_excel(w, index=False)
    st.download_button(label, buf.getvalue(), file_name=filename, mime="application/vnd.openxmlformats-officedocument.spreadsheetml-officedocument.spreadsheetml.sheet")

def kpi_card(col, css_class, icon, label, value, sub=""):
    with col:
        st.markdown(f"""<div class="kpi-card {css_class}">
            <div class="ic">{icon}</div>
            <div class="lbl">{label}</div>
            <div class="val">{value}</div>
            <div class="sub">{sub}</div>
        </div>""", unsafe_allow_html=True)

def footer():
    st.markdown(f'<div class="app-footer">🎓 {academy} • Academy Manager — Attendance &amp; Fee Register • حاضری اور فیس رجسٹر</div>', unsafe_allow_html=True)

# DASHBOARD
if page.startswith("📊"):
    st.title("📊 Dashboard")
    st.caption(f"{academy} • {today.strftime('%A, %d %B %Y')}")
    s = db.dashboard_stats()
    c1, c2, c3, c4 = st.columns(4)
    kpi_card(c1, "kpi-navy", "👥", "Total Students / کل طلباء", s["total_students"], "active students")
    kpi_card(c2, "kpi-teal", "✅", "Today's Attendance", f"{s['today_pct']}%", f"{s['today_present']}/{s['today_total']} present")
    kpi_card(c3, "kpi-green", "💰", "Collected This Month", f"Rs {s['month_collected']:,.0f}", f"of Rs {s['month_due']:,.0f} due")
    kpi_card(c4, "kpi-amber", "⏳", "Pending This Month", f"Rs {s['month_pending']:,.0f}", "yet to collect")

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    st.markdown("**⚡ Quick Actions / فوری اقدامات**")
    q1, q2, q3, q4 = st.columns(4)
    with q1:
        if st.button("✅ Mark Attendance", use_container_width=True):
            go_to("✅ Attendance / حاضری")
    with q2:
        if st.button("➕ Add Student", use_container_width=True):
            go_to("👥 Students / طلباء")
    with q3:
        if st.button("💰 Record Fee", use_container_width=True):
            go_to("💰 Fees / فیس")
    with q4:
        if st.button("⚠️ View Defaulters", use_container_width=True):
            go_to("💰 Fees / فیس")

    st.markdown("---")
    ch1, ch2 = st.columns(2)
    with ch1:
        st.subheader("📈 Attendance % — Last 14 Days")
        att14 = db.attendance_last_n_days(14)
        if att14:
            adf = pd.DataFrame(att14).set_index("date")[["pct"]]
            adf.columns = ["Attendance %"]
            st.line_chart(adf, color="#0e9a8b", height=240)
            st.caption("Daily present % across all classes (0 = no attendance marked / holiday).")
        else:
            st.info("No attendance data yet.")
    with ch2:
        st.subheader("💵 Fee Collection — Last 6 Months")
        fee6 = db.fee_collection_last_n_months(6)
        if fee6 and any(f["due"] > 0 for f in fee6):
            fdf = pd.DataFrame(fee6).set_index("month")[["collected", "pending"]]
            fdf.columns = ["Collected (Rs)", "Pending (Rs)"]
            st.bar_chart(fdf, color=["#0e9a8b", "#e8a13a"], height=240)
            st.caption("Collected vs pending per month.")
        else:
            st.info("No fee data yet.")

    st.markdown("---")
    colA, colB = st.columns(2)
    with colA:
        st.subheader("Fee Collection / فیس وصولی")
        if s["month_due"]:
            pct = s["month_collected"] / s["month_due"] * 100
            st.progress(min(pct / 100, 1.0))
            st.write(f"{pct:.1f}% collected — Rs {s['month_collected']:,.0f} of Rs {s['month_due']:,.0f}")
        st.subheader("Defaulters This Month")
        defs = db.get_defaulters(cur_month)
        st.write(f"{len(defs)} student(s) pending")
        if defs:
            st.dataframe(pd.DataFrame(defs)[["name", "class_name", "phone", "due", "paid"]], use_container_width=True, hide_index=True)
    with colB:
        st.subheader("Recent Fee Payments")
        if s["recent_fees"]:
            st.dataframe(pd.DataFrame(s["recent_fees"])[["name", "month", "amount_paid", "paid_date", "method"]], use_container_width=True, hide_index=True)
        st.subheader("Today's Attendance")
        att = db.get_attendance(att_date=today.isoformat())
        if att:
            st.dataframe(pd.DataFrame(att)[["name", "class_name", "status"]], use_container_width=True, hide_index=True)
        else:
            st.info("Attendance not marked yet today. Go to Attendance page.")

# STUDENTS
elif page.startswith("👥"):
    st.title("👥 Students / طلباء")
    # Mini chart: students by class
    by_class = db.students_by_class()
    if by_class:
        with st.expander("📊 Students by Class / کلاس کے مطابق طلباء", expanded=False):
            cdf = pd.DataFrame(by_class).set_index("class_name")[["count"]]
            cdf.columns = ["Students"]
            st.bar_chart(cdf, color="#0f2a44", height=200)

    tab1, tab2 = st.tabs(["Student List", "Add / Edit Student"])
    with tab1:
        sc1, sc2 = st.columns(2)
        with sc1:
            search = st.text_input("🔍 Search name / phone")
        with sc2:
            classes = ["All"] + db.get_classes()
            cf = st.selectbox("Filter by Class", classes)
        students = db.get_students(search=search, class_filter=cf, status_filter="All")
        st.caption(f"{len(students)} student(s) found")
        if students:
            rows = []
            for srow in students:
                badge = "🟢 Active" if srow.get("status") == "active" else "⚪ Left"
                rows.append({
                    "ID": srow["id"], "Name": srow["name"], "Father": srow.get("father_name", ""),
                    "Class": srow.get("class_name", ""), "Section": srow.get("section", ""),
                    "Phone / WhatsApp": srow.get("phone", ""), "Monthly Fee (Rs)": srow.get("monthly_fee", 0),
                    "Admission": srow.get("admission_date", ""), "Status": badge,
                })
            df = pd.DataFrame(rows)
            st.dataframe(
                df, use_container_width=True, hide_index=True,
                column_config={
                    "Monthly Fee (Rs)": st.column_config.NumberColumn(format="Rs %,.0f"),
                    "Status": st.column_config.TextColumn(),
                },
            )
            excel_download(pd.DataFrame(students)[["id", "name", "father_name", "class_name", "section", "phone", "monthly_fee", "admission_date", "status"]], "students.xlsx", "⬇ Export Students to Excel")
        else:
            st.info("No students found.")
    with tab2:
        with st.expander("➕ Add / Edit Student — tap to open form", expanded=True):
            students_all = db.get_students(status_filter="All")
            edit_id = st.selectbox("Edit existing (or leave New)", [None] + [s["id"] for s in students_all], format_func=lambda x: "➕ New Student" if x is None else f"{x} - {[s['name'] for s in students_all if s['id']==x][0]}")
            cur = next((s for s in students_all if s["id"] == edit_id), {})
            with st.form("student_form"):
                fc1, fc2 = st.columns(2)
                with fc1:
                    name = st.text_input("Student Name *", cur.get("name", ""))
                    cls = st.text_input("Class / Grade (e.g. Class 9)", cur.get("class_name", ""))
                    phone = st.text_input("Phone / WhatsApp", cur.get("phone", ""))
                    adm = st.date_input("Admission Date", value=date.fromisoformat(cur["admission_date"]) if cur.get("admission_date") else today)
                with fc2:
                    father = st.text_input("Father Name", cur.get("father_name", ""))
                    sec = st.text_input("Section (A/B/C)", cur.get("section", ""))
                    fee = st.number_input("Monthly Fee (Rs)", min_value=0.0, value=float(cur.get("monthly_fee", 0) or 0))
                    status = st.selectbox("Status", ["active", "left"], index=0 if cur.get("status", "active") == "active" else 1)
                if st.form_submit_button("💾 Save Student", use_container_width=True):
                    if not name:
                        st.error("Name is required")
                    elif edit_id:
                        db.update_student(edit_id, name, father, cls, sec, phone, fee, adm.isoformat(), status)
                        st.success("Updated!")
                        st.rerun()
                    else:
                        db.add_student(name, father, cls, sec, phone, fee, adm.isoformat(), status)
                        st.success("Student added!")
                        st.rerun()
            if edit_id and st.button("🗑 Delete Student", type="secondary"):
                db.delete_student(edit_id)
                st.success("Deleted")
                st.rerun()

# ATTENDANCE
elif page.startswith("✅"):
    st.title("✅ Attendance / حاضری")
    tab1, tab2, tab3 = st.tabs(["Mark Today", "Monthly Register", "Student % Report"])
    with tab1:
        ac1, ac2 = st.columns(2)
        with ac1:
            att_date = st.date_input("Date", today)
        with ac2:
            classes = db.get_classes()
            sel_class = st.selectbox("Class", classes if classes else ["No classes"])
        students = db.get_students(class_filter=sel_class, status_filter="active")
        existing = {a["student_id"]: a["status"] for a in db.get_attendance(att_date=att_date.isoformat())}
        if students:
            st.caption("Select status for each student — summary updates live. Then tap Save.")
            choices = {}
            for srow in students:
                choices[srow["id"]] = st.selectbox(
                    f"{srow['name']} ({srow['section']})", ["Present", "Absent", "Leave"],
                    index=["Present", "Absent", "Leave"].index(existing.get(srow["id"], "Present")),
                    key=f"att_{att_date.isoformat()}_{srow['id']}",
                )
            # Live summary chips (from current selections)
            live_counts = {"Present": 0, "Absent": 0, "Leave": 0}
            for v in choices.values():
                live_counts[v] += 1
            total_sel = max(len(choices), 1)
            live_pct = round(live_counts["Present"] / total_sel * 100, 1)
            st.markdown(
                f'<span class="chip chip-p">✅ Present: {live_counts["Present"]}</span>'
                f'<span class="chip chip-a">❌ Absent: {live_counts["Absent"]}</span>'
                f'<span class="chip chip-l">📝 Leave: {live_counts["Leave"]}</span>'
                f'<span class="chip chip-p">📊 {live_pct}% present</span>',
                unsafe_allow_html=True,
            )
            if st.button("💾 Save Attendance", use_container_width=True):
                for sid, stt in choices.items():
                    db.mark_attendance(sid, att_date.isoformat(), stt)
                st.success("Attendance saved!")
                st.rerun()
        else:
            st.info("No active students in this class.")
        # Class-wise chart for the month of selected date
        st.markdown("---")
        st.subheader("📊 Class-wise Attendance % (this month)")
        month_of_date = att_date.strftime("%Y-%m")
        cap = db.class_attendance_percent(month_of_date)
        if cap:
            capdf = pd.DataFrame(cap).set_index("class_name")[["pct"]]
            capdf.columns = ["Attendance %"]
            st.bar_chart(capdf, color="#0e9a8b", height=220)
        else:
            st.info("No attendance data for this month yet.")
    with tab2:
        month = st.selectbox("Month", db.recent_month_options(6), index=0, key="regmonth")
        rows = db.get_attendance(month=month)
        if rows:
            df = pd.DataFrame(rows)
            pivot = df.pivot_table(index=["name", "class_name"], columns="att_date", values="status", aggfunc="first").fillna("-")
            st.dataframe(pivot, use_container_width=True)
            excel_download(df[["att_date", "name", "class_name", "section", "status"]], f"attendance_{month}.xlsx", "⬇ Export Register to Excel")
        else:
            st.info("No attendance for this month.")
    with tab3:
        month2 = st.selectbox("Month for %", db.recent_month_options(6), index=0, key="pctmonth")
        students = db.get_students(status_filter="active")
        report = []
        for srow in students:
            pct, total, present = db.attendance_percent(srow["id"], month2)
            report.append({"Name": srow["name"], "Class": srow["class_name"], "Present": present, "Total Days": total, "Attendance %": pct})
        if report:
            rdf = pd.DataFrame(report)
            st.dataframe(
                rdf, use_container_width=True, hide_index=True,
                column_config={"Attendance %": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f%%")},
            )
            excel_download(rdf, f"attendance_percent_{month2}.xlsx", "⬇ Export % Report to Excel")

# FEES
elif page.startswith("💰"):
    st.title("💰 Fees / فیس")
    tab1, tab2, tab3 = st.tabs(["Record Fee", "Monthly Fees", "Defaulters + WhatsApp"])
    with tab1:
        students = db.get_students(status_filter="active")
        if students:
            sel = st.selectbox("Student", students, format_func=lambda s: f"{s['name']} — {s['class_name']} (Rs {s['monthly_fee']:,.0f})")
            with st.form("fee_form"):
                ff1, ff2 = st.columns(2)
                with ff1:
                    month = st.text_input("Month (YYYY-MM)", cur_month)
                    due = st.number_input("Amount Due (Rs)", value=float(sel["monthly_fee"]))
                    pdate = st.date_input("Paid Date", today)
                with ff2:
                    paid = st.number_input("Amount Paid (Rs)", value=float(sel["monthly_fee"]))
                    method = st.selectbox("Method", ["Cash", "Bank", "Easypaisa", "JazzCash"])
                    note = st.text_input("Note (optional)")
                if st.form_submit_button("💾 Record Fee", use_container_width=True):
                    db.record_fee(sel["id"], month, due, paid, pdate.isoformat(), method, note)
                    st.success("Fee recorded!")
        else:
            st.info("No active students.")
    with tab2:
        month = st.selectbox("Month", db.recent_month_options(6), index=0, key="feemonth")
        fees = db.get_fees(month)
        # Progress vs target (sum of dues for the month)
        if fees:
            total_due = sum(float(f["amount_due"] or 0) for f in fees)
            total_paid = sum(float(f["amount_paid"] or 0) for f in fees)
        else:
            total_due = total_paid = 0
        st.subheader("🎯 Collection Progress / وصولی کی پیش رفت")
        if total_due > 0:
            cpct = total_paid / total_due
            st.progress(min(cpct, 1.0))
            st.write(f"**{cpct*100:.1f}%** collected — Rs {total_paid:,.0f} of Rs {total_due:,.0f} target • Pending Rs {total_due-total_paid:,.0f}")
        else:
            st.info("No fee target for this month yet.")
        if fees:
            df = pd.DataFrame(fees)[["name", "class_name", "month", "amount_due", "amount_paid", "paid_date", "method"]]
            df["Balance"] = df["amount_due"] - df["amount_paid"]
            st.dataframe(
                df, use_container_width=True, hide_index=True,
                column_config={
                    "amount_due": st.column_config.NumberColumn("Due (Rs)", format="Rs %,.0f"),
                    "amount_paid": st.column_config.NumberColumn("Paid (Rs)", format="Rs %,.0f"),
                    "Balance": st.column_config.NumberColumn(format="Rs %,.0f"),
                },
            )
            st.metric("Collected", f"Rs {df['amount_paid'].sum():,.0f}")
            excel_download(df, f"fees_{month}.xlsx", "⬇ Export Fees to Excel")
        else:
            st.info("No fee records for this month.")
    with tab3:
        month = st.selectbox("Month", db.recent_month_options(6), index=0, key="defmonth")
        defs = db.get_defaulters(month)
        st.markdown(f'<span class="chip chip-l">⚠️ {len(defs)} defaulter(s) for {month}</span>', unsafe_allow_html=True)
        for d in defs:
            balance = d["due"] - d["paid"]
            st.markdown(f"""<div class="def-card">
                <div class="nm">👤 {d['name']}</div>
                <div class="meta">{d['class_name']} {d['section']} • 📞 {d['phone']}</div>
                <div>Balance: <span class="bal">Rs {balance:,.0f}</span> <span class="meta">(Due Rs {d['due']:,.0f} • Paid Rs {d['paid']:,.0f})</span></div>
            </div>""", unsafe_allow_html=True)
            msg_en = f"Assalam o Alaikum! This is a reminder from {academy}. Fee for {d['name']} ({d['class_name']}) for {month} is pending: Rs {balance:,.0f}. Please pay at your earliest convenience. Thank you!"
            msg_ur = f"السلام علیکم! {academy} کی طرف سے یاددہانی: {d['name']} ({d['class_name']}) کی {month} کی فیس بقایا ہے: Rs {balance:,.0f}۔ براہ کرم جلد ادائیگی کریں۔ شکریہ!"
            with st.expander(f"✉️ Reminder messages for {d['name']}", expanded=False):
                st.text_area("English reminder", msg_en, key=f"en{d['id']}", height=70)
                st.text_area("Urdu reminder / اردو", msg_ur, key=f"ur{d['id']}", height=70)
            phone_clean = "".join(ch for ch in (d["phone"] or "") if ch.isdigit())
            if phone_clean.startswith("0"):
                phone_clean = "92" + phone_clean[1:]
            if phone_clean:
                link = f"https://wa.me/{phone_clean}?text={urllib.parse.quote(msg_en)}"
                st.link_button(f"📲 WhatsApp {d['name']}", link, use_container_width=True)
            st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
        if defs:
            excel_download(pd.DataFrame(defs), f"defaulters_{month}.xlsx", "⬇ Export Defaulters to Excel")

# REPORTS
elif page.startswith("📄"):
    st.title("📄 Reports / رپورٹس")
    st.subheader("Export All Students")
    students = db.get_students(status_filter="All")
    if students:
        excel_download(pd.DataFrame(students), "all_students.xlsx", "⬇ Students Excel")
    st.subheader("Export Attendance (Month)")
    m1 = st.selectbox("Month (YYYY-MM)", db.recent_month_options(6), index=0, key="repatt")
    rows = db.get_attendance(month=m1)
    if rows:
        excel_download(pd.DataFrame(rows), f"attendance_{m1}.xlsx", "⬇ Attendance Excel")
    st.subheader("Export Fees (Month)")
    fees = db.get_fees(m1)
    if fees:
        excel_download(pd.DataFrame(fees), f"fees_{m1}.xlsx", "⬇ Fees Excel")
    st.subheader("Fee Collection Summary")
    s = db.dashboard_stats()
    rc1, rc2, rc3 = st.columns(3)
    rc1.metric("Due (this month)", f"Rs {s['month_due']:,.0f}")
    rc2.metric("Collected", f"Rs {s['month_collected']:,.0f}")
    rc3.metric("Pending", f"Rs {s['month_pending']:,.0f}")
    if s["month_due"]:
        st.progress(min(s["month_collected"] / s["month_due"], 1.0))

# SETTINGS
elif page.startswith("⚙️"):
    st.title("⚙️ Settings / سیٹنگز")
    st.markdown('<div class="soft-card">', unsafe_allow_html=True)
    st.subheader("🏫 Academy Name")
    new_name = st.text_input("Academy Name", academy)
    if st.button("Save Academy Name"):
        db.set_setting("academy_name", new_name)
        st.success("Saved! Refresh to see change.")
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)
    st.markdown('<div class="soft-card">', unsafe_allow_html=True)
    st.subheader("🔐 Change Password / پاس ورڈ تبدیل کریں")
    old = st.text_input("Current Password", type="password")
    new1 = st.text_input("New Password", type="password")
    new2 = st.text_input("Confirm New Password", type="password")
    if st.button("Change Password"):
        if not db.check_password(old):
            st.error("Current password wrong")
        elif new1 != new2 or len(new1) < 6:
            st.error("Passwords must match and be 6+ characters")
        else:
            db.set_setting("admin_password", db.hash_pw(new1))
            st.success("Password changed!")
    st.markdown("</div>", unsafe_allow_html=True)
    st.info("Default password was admin123. Change it before selling/giving to a client.")

footer()
