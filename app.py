import streamlit as st
import pandas as pd
from datetime import date
import io, urllib.parse
import db

st.set_page_config(page_title="Academy Manager", page_icon="🎓", layout="wide")

# Theme
st.markdown("""<style>
.stApp{background:#f7fafc;color:#0f2a44}
section[data-testid="stSidebar"]{background:#0f2a44}
section[data-testid="stSidebar"] *{color:#fff !important}
h1,h2,h3,p,span,label{color:#0f2a44}
.stButton>button{background:#0e9a8b;color:#fff;border:none;border-radius:8px}
.metric-card{background:#fff;border-radius:12px;padding:16px;box-shadow:0 2px 8px rgba(0,0,0,.08)}
</style>""", unsafe_allow_html=True)

db.init_db()
academy = db.get_setting("academy_name","Raza Science Academy")

# Login
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.markdown(f"<h1 style='text-align:center'>🎓 {academy}</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align:center;color:#555'>Academy Manager — Attendance & Fee Register<br>حاضری اور فیس رجسٹر</p>", unsafe_allow_html=True)
    col1,col2,col3 = st.columns([1,1.2,1])
    with col2:
        pw = st.text_input("Admin Password / پاس ورڈ", type="password")
        if st.button("Login / لاگ ان", use_container_width=True):
            if db.check_password(pw):
                st.session_state.logged_in=True; st.rerun()
            else:
                st.error("Wrong password. Default: admin123 (change in Settings)")
        st.caption("Demo login: admin123 — please change after first login.")
    st.stop()

# Sidebar
with st.sidebar:
    st.markdown(f"### 🎓 {academy}")
    st.caption("Academy Manager")
    page = st.radio("Menu / مینو", ["📊 Dashboard","👥 Students / طلباء","✅ Attendance / حاضری","💰 Fees / فیس","📄 Reports / رپورٹس","⚙️ Settings / سیٹنگز"])
    st.markdown("---")
    if st.button("Logout"):
        st.session_state.logged_in=False; st.rerun()

today = date.today()
cur_month = today.strftime("%Y-%m")

def excel_download(df, filename, label):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        df.to_excel(w, index=False)
    st.download_button(label, buf.getvalue(), file_name=filename, mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# DASHBOARD
if page.startswith("📊"):
    st.title("📊 Dashboard")
    s = db.dashboard_stats()
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Total Students / کل طلباء", s["total_students"])
    c2.metric("Today's Attendance", f"{s['today_pct']}%", f"{s['today_present']}/{s['today_total']} present")
    c3.metric("Collected This Month", f"Rs {s['month_collected']:,.0f}")
    c4.metric("Pending This Month", f"Rs {s['month_pending']:,.0f}")
    st.markdown("---")
    colA,colB = st.columns(2)
    with colA:
        st.subheader("Fee Collection / فیس وصولی")
        if s["month_due"]:
            pct = s["month_collected"]/s["month_due"]*100
            st.progress(min(pct/100,1.0))
            st.write(f"{pct:.1f}% collected — Rs {s['month_collected']:,.0f} of Rs {s['month_due']:,.0f}")
        st.subheader("Defaulters This Month")
        defs = db.get_defaulters(cur_month)
        st.write(f"{len(defs)} student(s) pending")
        if defs: st.dataframe(pd.DataFrame(defs)[["name","class_name","phone","due","paid"]], use_container_width=True, hide_index=True)
    with colB:
        st.subheader("Recent Fee Payments")
        if s["recent_fees"]:
            st.dataframe(pd.DataFrame(s["recent_fees"])[["name","month","amount_paid","paid_date","method"]], use_container_width=True, hide_index=True)
        st.subheader("Today's Attendance")
        att = db.get_attendance(att_date=today.isoformat())
        if att: st.dataframe(pd.DataFrame(att)[["name","class_name","status"]], use_container_width=True, hide_index=True)
        else: st.info("Attendance not marked yet today. Go to Attendance page.")

# STUDENTS
elif page.startswith("👥"):
    st.title("👥 Students / طلباء")
    tab1, tab2 = st.tabs(["Student List","Add / Edit Student"])
    with tab1:
        search = st.text_input("Search name / phone")
        classes = ["All"]+db.get_classes()
        cf = st.selectbox("Filter by Class", classes)
        students = db.get_students(search=search, class_filter=cf, status_filter="All")
        if students:
            df = pd.DataFrame(students)[["id","name","father_name","class_name","section","phone","monthly_fee","admission_date","status"]]
            st.dataframe(df, use_container_width=True, hide_index=True)
            excel_download(df, "students.xlsx", "⬇ Export Students to Excel")
        else: st.info("No students found.")
    with tab2:
        students_all = db.get_students(status_filter="All")
        edit_id = st.selectbox("Edit existing (or leave New)", [None]+[s["id"] for s in students_all], format_func=lambda x: "➕ New Student" if x is None else f"{x} - {[s['name'] for s in students_all if s['id']==x][0]}")
        cur = next((s for s in students_all if s["id"]==edit_id), {})
        with st.form("student_form"):
            name = st.text_input("Student Name *", cur.get("name",""))
            father = st.text_input("Father Name", cur.get("father_name",""))
            c1,c2 = st.columns(2)
            cls = c1.text_input("Class / Grade (e.g. Class 9)", cur.get("class_name",""))
            sec = c2.text_input("Section (A/B/C)", cur.get("section",""))
            phone = st.text_input("Phone / WhatsApp", cur.get("phone",""))
            fee = st.number_input("Monthly Fee (Rs)", min_value=0.0, value=float(cur.get("monthly_fee",0) or 0))
            adm = st.date_input("Admission Date", value=date.fromisoformat(cur["admission_date"]) if cur.get("admission_date") else today)
            status = st.selectbox("Status", ["active","left"], index=0 if cur.get("status","active")=="active" else 1)
            if st.form_submit_button("💾 Save Student"):
                if not name: st.error("Name is required")
                elif edit_id: db.update_student(edit_id,name,father,cls,sec,phone,fee,adm.isoformat(),status); st.success("Updated!"); st.rerun()
                else: db.add_student(name,father,cls,sec,phone,fee,adm.isoformat(),status); st.success("Student added!"); st.rerun()
        if edit_id and st.button("🗑 Delete Student", type="secondary"):
            db.delete_student(edit_id); st.success("Deleted"); st.rerun()

# ATTENDANCE
elif page.startswith("✅"):
    st.title("✅ Attendance / حاضری")
    tab1, tab2, tab3 = st.tabs(["Mark Today","Monthly Register","Student % Report"])
    with tab1:
        att_date = st.date_input("Date", today)
        classes = db.get_classes()
        sel_class = st.selectbox("Class", classes if classes else ["No classes"])
        students = db.get_students(class_filter=sel_class, status_filter="active")
        existing = {a["student_id"]:a["status"] for a in db.get_attendance(att_date=att_date.isoformat())}
        if students:
            with st.form("att_form"):
                choices={}
                for s in students:
                    choices[s["id"]] = st.selectbox(f"{s['name']} ({s['section']})", ["Present","Absent","Leave"], index=["Present","Absent","Leave"].index(existing.get(s["id"],"Present")), key=f"att_{s['id']}")
                if st.form_submit_button("💾 Save Attendance"):
                    for sid,stt in choices.items(): db.mark_attendance(sid, att_date.isoformat(), stt)
                    st.success("Attendance saved!")
        else: st.info("No active students in this class.")
    with tab2:
        month = st.text_input("Month (YYYY-MM)", cur_month)
        rows = db.get_attendance(month=month)
        if rows:
            df = pd.DataFrame(rows)
            pivot = df.pivot_table(index=["name","class_name"], columns="att_date", values="status", aggfunc="first").fillna("-")
            st.dataframe(pivot, use_container_width=True)
            excel_download(df[["att_date","name","class_name","section","status"]], f"attendance_{month}.xlsx", "⬇ Export Register to Excel")
        else: st.info("No attendance for this month.")
    with tab3:
        month2 = st.text_input("Month for % (YYYY-MM)", cur_month, key="pctmonth")
        students = db.get_students(status_filter="active")
        report=[]
        for s in students:
            pct,total,present = db.attendance_percent(s["id"], month2)
            report.append({"Name":s["name"],"Class":s["class_name"],"Present":present,"Total Days":total,"Attendance %":pct})
        if report: st.dataframe(pd.DataFrame(report), use_container_width=True, hide_index=True)

# FEES
elif page.startswith("💰"):
    st.title("💰 Fees / فیس")
    tab1, tab2, tab3 = st.tabs(["Record Fee","Monthly Fees","Defaulters + WhatsApp"])
    with tab1:
        students = db.get_students(status_filter="active")
        if students:
            sel = st.selectbox("Student", students, format_func=lambda s: f"{s['name']} — {s['class_name']} (Rs {s['monthly_fee']:,.0f})")
            with st.form("fee_form"):
                month = st.text_input("Month (YYYY-MM)", cur_month)
                due = st.number_input("Amount Due (Rs)", value=float(sel["monthly_fee"]))
                paid = st.number_input("Amount Paid (Rs)", value=float(sel["monthly_fee"]))
                pdate = st.date_input("Paid Date", today)
                method = st.selectbox("Method", ["Cash","Bank","Easypaisa","JazzCash"])
                note = st.text_input("Note (optional)")
                if st.form_submit_button("💾 Record Fee"):
                    db.record_fee(sel["id"],month,due,paid,pdate.isoformat(),method,note); st.success("Fee recorded!")
    with tab2:
        month = st.text_input("Month (YYYY-MM)", cur_month, key="feemonth")
        fees = db.get_fees(month)
        if fees:
            df = pd.DataFrame(fees)[["name","class_name","month","amount_due","amount_paid","paid_date","method"]]
            df["Balance"] = df["amount_due"]-df["amount_paid"]
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.metric("Collected", f"Rs {df['amount_paid'].sum():,.0f}")
            excel_download(df, f"fees_{month}.xlsx", "⬇ Export Fees to Excel")
        else: st.info("No fee records for this month.")
    with tab3:
        month = st.text_input("Month (YYYY-MM)", cur_month, key="defmonth")
        defs = db.get_defaulters(month)
        st.write(f"**{len(defs)} defaulter(s)** for {month}")
        for d in defs:
            balance = d["due"]-d["paid"]
            st.markdown(f"**{d['name']}** — {d['class_name']} {d['section']} — Balance Rs {balance:,.0f} — {d['phone']}")
            msg_en = f"Assalam o Alaikum! This is a reminder from {academy}. Fee for {d['name']} ({d['class_name']}) for {month} is pending: Rs {balance:,.0f}. Please pay at your earliest convenience. Thank you!"
            msg_ur = f"السلام علیکم! {academy} کی طرف سے یاددہانی: {d['name']} ({d['class_name']}) کی {month} کی فیس بقایا ہے: Rs {balance:,.0f}۔ براہ کرم جلد ادائیگی کریں۔ شکریہ!"
            st.text_area("English reminder", msg_en, key=f"en{d['id']}", height=70)
            st.text_area("Urdu reminder / اردو", msg_ur, key=f"ur{d['id']}", height=70)
            phone_clean = "".join(ch for ch in (d["phone"] or "") if ch.isdigit())
            if phone_clean.startswith("0"): phone_clean = "92"+phone_clean[1:]
            if phone_clean:
                link = f"https://wa.me/{phone_clean}?text={urllib.parse.quote(msg_en)}"
                st.markdown(f"[📲 Open WhatsApp reminder]({link})")
            st.markdown("---")
        if defs:
            excel_download(pd.DataFrame(defs), f"defaulters_{month}.xlsx", "⬇ Export Defaulters to Excel")

# REPORTS
elif page.startswith("📄"):
    st.title("📄 Reports / رپورٹس")
    st.subheader("Export All Students")
    students = db.get_students(status_filter="All")
    if students: excel_download(pd.DataFrame(students), "all_students.xlsx", "⬇ Students Excel")
    st.subheader("Export Attendance (Month)")
    m1 = st.text_input("Month (YYYY-MM)", cur_month, key="repatt")
    rows = db.get_attendance(month=m1)
    if rows: excel_download(pd.DataFrame(rows), f"attendance_{m1}.xlsx", "⬇ Attendance Excel")
    st.subheader("Export Fees (Month)")
    fees = db.get_fees(m1)
    if fees: excel_download(pd.DataFrame(fees), f"fees_{m1}.xlsx", "⬇ Fees Excel")
    st.subheader("Fee Collection Summary")
    s = db.dashboard_stats()
    st.write(f"This month: Due Rs {s['month_due']:,.0f} | Collected Rs {s['month_collected']:,.0f} | Pending Rs {s['month_pending']:,.0f}")

# SETTINGS
elif page.startswith("⚙️"):
    st.title("⚙️ Settings / سیٹنگز")
    new_name = st.text_input("Academy Name", academy)
    if st.button("Save Academy Name"):
        db.set_setting("academy_name", new_name); st.success("Saved! Refresh to see change."); st.rerun()
    st.markdown("---")
    st.subheader("Change Password / پاس ورڈ تبدیل کریں")
    old = st.text_input("Current Password", type="password")
    new1 = st.text_input("New Password", type="password")
    new2 = st.text_input("Confirm New Password", type="password")
    if st.button("Change Password"):
        if not db.check_password(old): st.error("Current password wrong")
        elif new1 != new2 or len(new1)<6: st.error("Passwords must match and be 6+ characters")
        else: db.set_setting("admin_password", db.hash_pw(new1)); st.success("Password changed!")
    st.markdown("---")
    st.info("Default password was admin123. Change it before selling/giving to a client.")
