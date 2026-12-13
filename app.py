import html
from datetime import time as dtime

import pandas as pd
import streamlit as st

from database import init_db, seed_data, get_connection, DB_NAME, DEMO_STUDENTS
from tools import (TOOLS, VALID_DAYS, PERIODS, LUNCH, list_courses, get_next_class,
                   get_enrolled_codes, add_timetable_entry, delete_timetable_entry,
                   get_valid_course_codes, authenticate, students_have_login)
from assistant import process_question, LLM_MODE, LLM_MODEL, fmt_time

st.set_page_config(page_title="Course Timetable Assistant", page_icon="🗓️", layout="wide")
init_db()
seed_data()

if not students_have_login():
    st.error("This database is from an older version. Stop the app and run:  python database.py --reset")
    st.stop()

CSS = """
<style>
.hero {padding: 1.5rem 1.8rem; border-radius: 18px; margin-bottom: 1rem; color: white;
       background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 50%, #db2777 100%);}
.hero h1 {margin: 0; font-size: 2rem; color: white !important; padding: 0;}
.hero p {margin: .35rem 0 0; opacity: .92; color: white;}
.pill {display: inline-block; margin-top: .7rem; padding: .15rem .7rem; border-radius: 999px;
       background: rgba(255,255,255,.22); font-size: .8rem; color: white;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

MODE_LABEL = (f"AI mode: LLM ({LLM_MODEL}) with rule-based fallback" if LLM_MODE == "llm"
              else "AI mode: MOCK (rule-based tool selector)")
MAX_ATTEMPTS = 5


# ---------------- Login page ----------------
def login_page():
    st.session_state.setdefault("failed_logins", 0)
    _, mid, _ = st.columns([1, 1.5, 1])
    with mid:
        st.markdown(f"""
        <div class="hero">
          <h1>🗓️ Course Timetable Assistant</h1>
          <p>Log in with your USN and date of birth.</p>
          <span class="pill">{MODE_LABEL}</span>
        </div>""", unsafe_allow_html=True)

        locked = st.session_state.failed_logins >= MAX_ATTEMPTS
        with st.container(border=True):
            st.subheader("Student login")
            with st.form("login_form"):
                usn = st.text_input("USN", placeholder="e.g. 1MS25CS001")
                dob = st.text_input("Password (date of birth, DDMMYYYY)", type="password",
                                    placeholder="DDMMYYYY")
                go = st.form_submit_button("Log in", width="stretch", disabled=locked)
            if locked:
                st.error("Too many failed attempts. Refresh the page to try again.")
            elif go:
                user = authenticate(usn, dob)
                if user:
                    st.session_state.user = user
                    st.session_state.failed_logins = 0
                    st.rerun()
                else:
                    st.session_state.failed_logins += 1
                    left = MAX_ATTEMPTS - st.session_state.failed_logins
                    st.error(f"Invalid USN or password. {left} attempt(s) left.")

        with st.expander("Demo accounts (fictional data)"):
            for _, d_usn, d_name, _, d_dob in DEMO_STUDENTS:
                st.markdown(f"**{d_name}**: USN `{d_usn}`, password `{d_dob}` "
                            f"(i.e. {d_dob[:2]}-{d_dob[2:4]}-{d_dob[4:]})")


if "user" not in st.session_state:
    login_page()
    st.stop()

user = st.session_state.user
student_id = user["student_id"]

# ---------------- Header ----------------
st.markdown(f"""
<div class="hero">
  <h1>🗓️ Course Timetable Assistant</h1>
  <p>Welcome, {html.escape(user['name'])} ({html.escape(user['usn'])}). Tools are selected, validated by Python,
  and answers come from the database, never guessed.</p>
  <span class="pill">{MODE_LABEL}</span>
</div>
""", unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []

SAMPLES = [
    "When is my next Python lecture?",
    "What's my next class?",
    "Show my classes on Friday",
    "Where is the DBMS class on Monday?",
    "Who teaches Machine Learning?",
    "Show all courses",
    "Python on Sunday",
    "Find XYZ101 on Monday",
    "When is ML on Monday?",
    "When is the class?",
]

# ---------------- Sidebar ----------------
with st.sidebar:
    st.header("👤 Logged in")
    st.markdown(f"**{user['name']}**")
    st.caption(f"USN: {user['usn']}")
    st.caption(user["program"])
    st.caption("Enrolled: " + ", ".join(get_enrolled_codes(student_id)))
    if st.button("Log out", width="stretch"):
        for key in ("user", "messages", "queued", "failed_logins"):
            st.session_state.pop(key, None)
        st.rerun()
    st.divider()
    st.header("⚡ Quick questions")
    for i, s in enumerate(SAMPLES):
        if st.button(s, key=f"sample_{i}", width="stretch"):
            st.session_state.queued = s
    st.divider()
    st.caption(f"Database: `{DB_NAME}`")
    if st.button("🧹 Clear chat", width="stretch"):
        st.session_state.messages = []
        st.rerun()

# ---------------- Summary cards ----------------
conn = get_connection()
n_courses = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
n_slots = conn.execute("SELECT COUNT(*) FROM timetable").fetchone()[0]
n_calls = conn.execute("SELECT COUNT(*) FROM execution_history").fetchone()[0]
conn.close()
nxt = get_next_class(student_id=student_id)

m1, m2, m3, m4 = st.columns(4)
with m1.container(border=True):
    st.metric("Courses", n_courses)
with m2.container(border=True):
    st.metric("Timetable records", n_slots)
with m3.container(border=True):
    st.metric("Tool calls made", n_calls)
with m4.container(border=True):
    if nxt:
        r = nxt[0]
        st.metric("Your next class", f"{r['course_code']} · {r['day'][:3]} {fmt_time(r['start_time'])}")
    else:
        st.metric("Your next class", "None")

tab_ask, tab_week, tab_manage, tab_courses, tab_history, tab_system = st.tabs(
    ["💬 Assistant", "📅 Weekly Timetable", "➕ Manage Timetable", "📚 Courses",
     "🧾 Execution History", "⚙️ System Info"]
)

# ---------------- Assistant (chat) ----------------
with tab_ask:
    typed = st.chat_input("Ask something about your timetable...")
    question = typed or st.session_state.pop("queued", None)
    if question:
        out = process_question(question, student_id)
        st.session_state.messages.append({"role": "user", "content": question})
        st.session_state.messages.append({"role": "assistant", "out": out})

    if not st.session_state.messages:
        st.info("Type a question below or tap a quick question in the sidebar.")

    for msg in st.session_state.messages:
        if msg["role"] == "user":
            with st.chat_message("user"):
                st.write(msg["content"])
        else:
            out = msg["out"]
            with st.chat_message("assistant"):
                if out["status"] == "success":
                    st.success(out["answer"])
                else:
                    st.error(out["answer"])
                if out.get("note"):
                    st.warning(out["note"])
                with st.expander("🔧 Tool call details"):
                    st.markdown(f"**Selector:** {out['selector']}  |  **Tool:** `{out['tool']}`  |  "
                                f"**Status:** `{out['status']}`")
                    st.markdown("**Arguments**")
                    st.json(out["args"])
                    st.markdown("**Raw tool result (from SQLite)**")
                    if out["status"] == "success" and out["result"]:
                        st.dataframe(pd.DataFrame(out["result"]), width="stretch")
                    elif out["status"] == "success":
                        st.write("No records returned.")
                    else:
                        st.write(out["result"])

# ---------------- Weekly grid: days = rows, timings = columns ----------------
COURSE_COLORS = {
    "PY101": "99,102,241", "DB101": "168,85,247", "DS101": "236,72,153", "OOP101": "249,115,22",
    "DDCO101": "234,179,8", "DMS101": "34,197,94", "AI101": "20,184,166", "ML101": "14,165,233",
}


def style_cell(v):
    if v == "—":
        return "color: gray; text-align: center"
    if v.startswith("🍽"):
        return "background-color: rgba(148,163,184,0.25); text-align: center"
    for code, rgb in COURSE_COLORS.items():
        if v.startswith(code):
            return f"background-color: rgba({rgb},0.35); font-weight: 600"
    return ""


with tab_week:
    st.subheader("Weekly timetable")
    conn = get_connection()
    rows = [dict(r) for r in conn.execute(
        "SELECT course_code, day, start_time, end_time, room FROM timetable").fetchall()]
    conn.close()
    if rows:
        df = pd.DataFrame(rows)
        df["slot"] = df["start_time"] + " - " + df["end_time"]
        df["cell"] = df["course_code"] + " · " + df["room"]
        lunch_col = f"{LUNCH[0]} - {LUNCH[1]}"
        slots = sorted({f"{s} - {e}" for s, e in PERIODS} | set(df["slot"]) | {lunch_col})
        grid = df.groupby(["day", "slot"])["cell"].agg(" / ".join).unstack("slot")
        grid = grid.reindex(index=VALID_DAYS, columns=slots).astype(object).fillna("—")
        grid[lunch_col] = grid[lunch_col].replace("—", "🍽 Lunch")
        grid.index.name = "Day"
        st.dataframe(grid.style.map(style_cell), width="stretch")
        st.caption("  ·  ".join(f"**{c['course_code']}** {c['course_name']}" for c in list_courses()))
    else:
        st.info("No timetable records yet.")

# ---------------- Manage ----------------
with tab_manage:
    st.subheader("Current timetable")
    conn = get_connection()
    rows = conn.execute(
        """SELECT t.schedule_id, t.course_code, c.course_name, t.day, t.start_time, t.end_time, t.room
           FROM timetable t JOIN courses c ON t.course_code = c.course_code
           ORDER BY t.schedule_id""").fetchall()
    conn.close()
    st.dataframe(pd.DataFrame([dict(r) for r in rows]), width="stretch")

    left, right = st.columns(2)
    with left:
        st.subheader("Add a timetable record")
        with st.form("add_form"):
            c1, c2 = st.columns(2)
            code = c1.selectbox("Course code", get_valid_course_codes())
            day = c2.selectbox("Day", VALID_DAYS)
            c3, c4, c5 = st.columns(3)
            start = c3.time_input("Start", value=dtime(9, 0))
            end = c4.time_input("End", value=dtime(10, 0))
            room = c5.text_input("Room")
            add = st.form_submit_button("Add record")
        if add:
            ok, msg = add_timetable_entry(code, day, start.strftime("%H:%M"), end.strftime("%H:%M"), room.strip())
            if ok:
                st.toast(msg)
                st.rerun()
            else:
                st.error(msg)
    with right:
        st.subheader("Delete a record")
        ids = [r["schedule_id"] for r in rows]
        if ids:
            with st.form("delete_form"):
                sid = st.selectbox("Schedule ID", ids)
                delete = st.form_submit_button("Delete record")
            if delete:
                if delete_timetable_entry(sid):
                    st.toast("Record deleted.")
                    st.rerun()
                else:
                    st.error("Record not found.")

# ---------------- Courses ----------------
with tab_courses:
    st.subheader("Available courses")
    st.dataframe(pd.DataFrame(list_courses()), width="stretch")

# ---------------- History ----------------
with tab_history:
    st.subheader("Tool execution history")
    conn = get_connection()
    hist = [dict(r) for r in conn.execute(
        "SELECT id, created_at, question, tool_name, arguments, status, result "
        "FROM execution_history ORDER BY id DESC").fetchall()]
    conn.close()
    if hist:
        hdf = pd.DataFrame(hist)
        h1, h2, h3 = st.columns(3)
        h1.metric("Total calls", len(hdf))
        h2.metric("Successful", int((hdf["status"] == "success").sum()))
        h3.metric("Rejected / errors", int((hdf["status"] == "error").sum()))
        choice = st.selectbox("Filter by status", ["all", "success", "error"])
        view = hdf if choice == "all" else hdf[hdf["status"] == choice]
        st.dataframe(view, width="stretch")
        st.download_button("⬇️ Download history (CSV)", hdf.to_csv(index=False),
                           file_name="execution_history.csv", mime="text/csv")
    else:
        st.info("No tool calls yet. Ask the assistant something first.")

# ---------------- System ----------------
with tab_system:
    st.subheader("System information")
    s1, s2, s3 = st.columns(3)
    s1.metric("AI mode", LLM_MODE.upper())
    s2.metric("Registered tools", len(TOOLS))
    s3.metric("Database", DB_NAME)
    st.subheader("Registered tools")
    for name, info in TOOLS.items():
        with st.expander(f"`{name}`: {info['description']}"):
            st.json(info["parameters"])
    st.subheader("Safety rules")
    st.markdown(
        "- Only tools in the `TOOLS` registry can run; anything else is rejected.\n"
        "- Course code, day, student id and argument names are validated **before** execution.\n"
        "- The student id comes from the login session, never from the model or the user's text.\n"
        "- Passwords are stored as salted PBKDF2 hashes; login locks after 5 failed attempts.\n"
        "- SQL uses parameterised queries; no arbitrary code is ever executed.\n"
        "- Answers are built only from the tool result; every call is logged."
    )