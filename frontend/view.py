"""Screens of the app. They only call the backend functions; none of the backend is redefined here."""
import html
from datetime import time as dtime

import pandas as pd
import streamlit as st

from database import get_connection, DB_NAME, DEMO_STUDENTS
from tools import (TOOLS, VALID_DAYS, PERIODS, LUNCH, list_courses, get_next_class, get_my_classes,
                   get_enrolled_codes, add_timetable_entry, delete_timetable_entry,
                   get_valid_course_codes, authenticate)
from assistant import process_question, LLM_MODE, LLM_MODEL, fmt_time

MODE_LABEL = (f"LLM ({LLM_MODEL}) with rule-based fallback" if LLM_MODE == "llm"
              else "MOCK (rule-based tool selector)")
MAX_ATTEMPTS = 5
BRAND = '<div class="brand"><b>✔</b>Timetable</div>'


def show(markup):
    """Renders HTML. Indentation is removed so Markdown does not turn it into a code block."""
    st.markdown("".join(line.strip() for line in markup.splitlines()), unsafe_allow_html=True)


def heading(eyebrow, title):
    show(f'<div class="eyebrow">{eyebrow}</div><div class="headline">{title}</div>')


def query(sql):
    conn = get_connection()
    rows = [dict(r) for r in conn.execute(sql).fetchall()]
    conn.close()
    return rows


BRAND = '<div class="brand"><b>✔</b>Timetable</div>'


def login_page():
    st.session_state.setdefault("failed_logins", 0)
    show(BRAND)
    left, right = st.columns([1.3, 1], gap="large")
    with left:
        heading("Student login", "Your week.<br>No guessing.")
        show(f'<div class="lead">Every answer comes from the timetable database. AI mode: {html.escape(MODE_LABEL)}.</div>')
        show("""
        <div class="demo">
          <div class="tag">EXAMPLE</div>
          <div class="bubble you">What's my next class?</div>
          <div class="bubble bot">Course, day, time, room and faculty, read straight from your timetable.</div>
          <div class="bubble you">Show my classes on Friday</div>
          <div class="bubble bot">Only the subjects you are enrolled in.</div>
          <div class="days"><span>MON</span><span>TUE</span><span>WED</span><span>THU</span><span>FRI</span></div>
        </div>""")
    with right:
        locked = st.session_state.failed_logins >= MAX_ATTEMPTS
        with st.form("login_form"):
            usn = st.text_input("USN", placeholder="e.g. 1MS25CS001")
            dob = st.text_input("Password (date of birth, DDMMYYYY)", type="password", placeholder="DDMMYYYY")
            go = st.form_submit_button("Log in", width="stretch", disabled=locked)
        if locked:
            st.error("Too many failed attempts. Refresh the page to try again.")
        elif go:
            found = authenticate(usn, dob)
            if found:
                st.session_state.user = found
                st.session_state.failed_logins = 0
                st.rerun()
            else:
                st.session_state.failed_logins += 1
                left_tries = MAX_ATTEMPTS - st.session_state.failed_logins
                st.error(f"Invalid USN or password. {left_tries} attempt(s) left.")
        with st.expander("Demo accounts (fictional data)"):
            for _, d_usn, d_name, _, d_dob in DEMO_STUDENTS:
                st.markdown(f"**{d_name}**: USN `{d_usn}`, password `{d_dob}`")


def go_to(page):
    st.session_state.page = page


def ask(sample):
    st.session_state.queued = sample


def clear_chat():
    st.session_state.messages = []


def log_out():
    for key in ("user", "messages", "queued", "failed_logins", "page"):
        st.session_state.pop(key, None)


# ---------------- Home ----------------
def home_page():
    user = st.session_state.user
    student_id = user["student_id"]
    mine = get_my_classes(student_id)
    nxt = get_next_class(student_id=student_id)
    heading(f"Hello, {html.escape(user['name'])}", "Your day, sorted.")

    if not nxt:
        st.info("You have no classes scheduled yet.")
    else:
        r = nxt[0]
        when = {0: "Today", 1: "Tomorrow"}.get(r["days_ahead"], r["day"])
        rows = "".join(
            f'<div class="slot{" now" if (c["start_time"], c["course_code"]) == (r["start_time"], r["course_code"]) else ""}">'
            f'<div class="time">{fmt_time(c["start_time"])}</div><div class="dot"></div>'
            f'<div><b>{html.escape(c["course_name"])}</b><small>{html.escape(c["room"])} · {html.escape(c["faculty_name"])}</small></div></div>'
            for c in mine if c["day"] == r["day"])
        show(f"""
        <div class="today">
          <div class="ticket">
            <div class="tag">NEXT CLASS · {when.upper()}</div>
            <div class="big">{fmt_time(r['start_time'])}</div>
            <div class="title">{html.escape(r['course_name'])}</div>
            <div class="stub"><div><small>ROOM</small>{html.escape(r['room'])}</div><div><small>FACULTY</small>{html.escape(r['faculty_name'])}</div><div><small>ENDS</small>{fmt_time(r['end_time'])}</div></div>
          </div>
          <div class="panel"><div class="tag">{r['day'].upper()}'S LINE-UP</div>{rows}</div>
        </div>""")

    st.button("Ask the assistant", key="cta", on_click=go_to, args=("ask",))

    if mine:
        week = ""
        for day in VALID_DAYS:
            classes = [c for c in mine if c["day"] == day]
            blocks = "".join(f'<span>{html.escape(c["course_code"])}</span>' for c in classes) or "<em>Free</em>"
            week += f'<div class="col"><div class="tag">{day[:3].upper()}</div>{blocks}</div>'
        show(f'<div class="eyebrow">Your week</div><div class="week">{week}</div>')

        subjects = ""
        for c in list_courses():
            count = sum(1 for m in mine if m["course_code"] == c["course_code"])
            if c["course_code"] in get_enrolled_codes(student_id):
                subjects += (f'<div class="subject"><span class="code">{html.escape(c["course_code"])}</span>'
                             f'<b>{html.escape(c["course_name"])}</b><span>{html.escape(c["faculty_name"])}</span>'
                             f'<span>{count} a week</span></div>')
        show(f'<div class="eyebrow">Your subjects</div><div class="subjects">{subjects}</div>')


# ---------------- Assistant ----------------
SAMPLES = [
    "When is my next Python lecture?", "What's my next class?", "Show my classes on Friday",
    "Where is the DBMS class on Monday?", "Who teaches Machine Learning?", "Show all courses",
    "Python on Sunday", "Find XYZ101 on Monday", "When is ML on Monday?", "When is the class?",
]


def assistant_page():
    student_id = st.session_state.user["student_id"]
    heading("Assistant", "Ask your timetable.")
    with st.expander("Quick questions", expanded=not st.session_state.messages):
        cols = st.columns(2)
        for i, sample in enumerate(SAMPLES):
            cols[i % 2].button(sample, key=f"sample_{i}", on_click=ask, args=(sample,), width="stretch")

    with st.container():  # keeps the input in the page, so the dock does not cover it
        typed = st.chat_input("Ask something about your timetable...")
    question = typed or st.session_state.pop("queued", None)
    if question:
        result = process_question(question, student_id)
        st.session_state.messages.append({"role": "user", "content": question})
        st.session_state.messages.append({"role": "assistant", "out": result})

    # newest exchange first, so the latest answer is right under the input
    msgs = st.session_state.messages
    for i in range(len(msgs) - 2, -1, -2):
        with st.chat_message("user"):
            st.write(msgs[i]["content"])
        out = msgs[i + 1]["out"]
        with st.chat_message("assistant"):
            (st.success if out["status"] == "success" else st.error)(out["answer"])
            if out.get("note"):
                st.warning(out["note"])
            with st.expander("Tool call details"):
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
    if msgs:
        st.button("Clear chat", key="clear", on_click=clear_chat)


# ---------------- Weekly grid: days = rows, timings = columns ----------------
def week_page():
    enrolled = get_enrolled_codes(st.session_state.user["student_id"])
    heading("Weekly timetable", "Your week at a glance.")
    rows = query("SELECT course_code, day, start_time, end_time, room FROM timetable")
    if not rows:
        st.info("No timetable records yet.")
        return
    lunch = (LUNCH[0], LUNCH[1])
    slots = sorted(set(PERIODS) | {(r["start_time"], r["end_time"]) for r in rows} | {lunch})
    table = "<tr><th>Day</th>" + "".join(f"<th>{fmt_time(s)}<br>{fmt_time(e)}</th>" for s, e in slots) + "</tr>"
    for day in VALID_DAYS:
        table += f"<tr><th>{day}</th>"
        for slot in slots:
            found = [r for r in rows if r["day"] == day and (r["start_time"], r["end_time"]) == slot]
            if found:
                mine = " class='mine'" if any(r["course_code"] in enrolled for r in found) else ""
                table += f"<td{mine}>" + "".join(
                    f"{html.escape(r['course_code'])}<small>{html.escape(r['room'])}</small>" for r in found) + "</td>"
            else:
                table += f"<td class='free'>{'Lunch' if slot == lunch else '—'}</td>"
        table += "</tr>"
    show(f'<div class="tt-wrap"><table class="tt">{table}</table></div>')
    st.caption("Highlighted cells are your enrolled courses.")
    st.caption("  ·  ".join(f"**{c['course_code']}** {c['course_name']}" for c in list_courses()))


# ---------------- Manage ----------------
def manage_page():
    heading("Manage", "Add or remove a class.")
    if "flash" in st.session_state:
        st.toast(st.session_state.pop("flash"))
    rows = query("""SELECT t.schedule_id, t.course_code, c.course_name, t.day, t.start_time, t.end_time, t.room
                    FROM timetable t JOIN courses c ON t.course_code = c.course_code
                    ORDER BY t.schedule_id""")
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

    left, right = st.columns(2)
    with left:
        st.subheader("Add a record")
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
                st.session_state.flash = msg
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
                    st.session_state.flash = "Record deleted."
                    st.rerun()
                else:
                    st.error("Record not found.")


# ---------------- Courses ----------------
def courses_page():
    enrolled = get_enrolled_codes(st.session_state.user["student_id"])
    show('<div class="eyebrow">Courses</div><br>')
    show('<div class="grid3">' + "".join(
        f'<div class="feature"><div class="tag">{html.escape(c["course_code"])}'
        f'{" · ENROLLED" if c["course_code"] in enrolled else ""}</div>'
        f'<div class="title">{html.escape(c["course_name"])}</div>'
        f'<p>{html.escape(c["faculty_name"])}</p></div>' for c in list_courses()) + "</div>")


# ---------------- History ----------------
def history_page():
    heading("Execution history", "Every call, on record.")
    hist = query("SELECT id, created_at, question, tool_name, arguments, status, result "
                 "FROM execution_history ORDER BY id DESC")
    if not hist:
        st.info("No tool calls yet. Ask the assistant something first.")
        return
    hdf = pd.DataFrame(hist)
    h1, h2, h3 = st.columns(3)
    h1.metric("Total calls", len(hdf))
    h2.metric("Successful", int((hdf["status"] == "success").sum()))
    h3.metric("Rejected / errors", int((hdf["status"] == "error").sum()))
    choice = st.selectbox("Filter by status", ["all", "success", "error"])
    view = hdf if choice == "all" else hdf[hdf["status"] == choice]
    st.dataframe(view, width="stretch", hide_index=True)
    st.download_button("Download history (CSV)", hdf.to_csv(index=False),
                       file_name="execution_history.csv", mime="text/csv")


# ---------------- System / safety ----------------
def system_page():
    heading("Safety", "Guard rails, built in.")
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