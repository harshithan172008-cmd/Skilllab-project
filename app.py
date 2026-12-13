import re
import pandas as pd
import streamlit as st

from database import init_db, seed_data, get_connection, DB_NAME
from tools import TOOLS, VALID_DAYS, list_courses, add_timetable_entry, get_valid_course_codes
from assistant import process_question, LLM_MODE

st.set_page_config(page_title="Course Timetable Assistant", page_icon="🗓️", layout="wide")

init_db()
seed_data()

st.title("🗓️ Course Timetable Assistant")
st.caption("Tool-calling assistant: answers come from the database, never guessed.")

if LLM_MODE == "mock":
    st.info("AI mode: MOCK (rule-based tool selector). No external LLM API is used.")
else:
    st.warning(f"LLM_MODE={LLM_MODE}, but only the rule-based selector is implemented.")

tab_ask, tab_manage, tab_courses, tab_history, tab_system = st.tabs(
    ["Ask the Assistant", "Manage Timetable", "View Courses", "Execution History", "System Info"]
)

# ---------- 1. Ask ----------
with tab_ask:
    st.subheader("Ask about your timetable")
    st.write("Try: *When is my Python lecture on Monday?*, *Show all courses*, *Show my classes on Friday*")
    with st.form("ask_form"):
        question = st.text_input("Your question")
        submitted = st.form_submit_button("Ask Assistant")
    if submitted:
        out = process_question(question)
        st.markdown("**Tool selected:** " + (f"`{out['tool']}`" if out["tool"] else "none"))
        st.markdown("**Arguments:**")
        st.json(out["args"])
        st.markdown("**Tool result from database:**")
        if out["status"] == "error":
            st.error(out["result"])
        elif out["result"]:
            st.dataframe(pd.DataFrame(out["result"]), width="stretch")
        else:
            st.warning("The tool returned no records.")
        st.markdown("**Assistant:**")
        if out["status"] == "success":
            st.success(out["answer"])
        else:
            st.error(out["answer"])

# ---------- 2. Manage ----------
with tab_manage:
    st.subheader("Current timetable")
    conn = get_connection()
    rows = conn.execute(
        """SELECT t.schedule_id, t.course_code, c.course_name, t.day, t.start_time, t.end_time, t.room
           FROM timetable t JOIN courses c ON t.course_code = c.course_code
           ORDER BY t.schedule_id"""
    ).fetchall()
    conn.close()
    st.dataframe(pd.DataFrame([dict(r) for r in rows]), width="stretch")

    st.subheader("Add a timetable record")
    with st.form("add_form"):
        c1, c2 = st.columns(2)
        code = c1.selectbox("Course code", get_valid_course_codes())
        day = c2.selectbox("Day", VALID_DAYS)
        c3, c4, c5 = st.columns(3)
        start = c3.text_input("Start time (HH:MM)", "09:00")
        end = c4.text_input("End time (HH:MM)", "10:00")
        room = c5.text_input("Room")
        add = st.form_submit_button("Add record")
    if add:
        time_ok = re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", start) and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", end)
        if not time_ok:
            st.error("Times must be in HH:MM 24-hour format, e.g. 09:00.")
        elif start >= end:
            st.error("End time must be after start time.")
        else:
            ok, msg = add_timetable_entry(code, day, start, end, room.strip())
            if ok:
                st.toast(msg)
                st.rerun()
            else:
                st.error(msg)

# ---------- 3. Courses ----------
with tab_courses:
    st.subheader("Available courses")
    st.dataframe(pd.DataFrame(list_courses()), width="stretch")

# ---------- 4. History ----------
with tab_history:
    st.subheader("Tool execution history")
    conn = get_connection()
    hist = conn.execute(
        "SELECT id, created_at, question, tool_name, arguments, status, result FROM execution_history ORDER BY id DESC"
    ).fetchall()
    conn.close()
    if hist:
        st.dataframe(pd.DataFrame([dict(r) for r in hist]), width="stretch")
    else:
        st.info("No tool calls yet. Ask the assistant something first.")

# ---------- 5. System ----------
with tab_system:
    st.subheader("System information")
    conn = get_connection()
    n_courses = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
    n_slots = conn.execute("SELECT COUNT(*) FROM timetable").fetchone()[0]
    conn.close()
    m1, m2, m3 = st.columns(3)
    m1.metric("Courses", n_courses)
    m2.metric("Timetable records", n_slots)
    m3.metric("AI mode", LLM_MODE.upper())
    st.write(f"Database file: `{DB_NAME}`")
    st.subheader("Registered tools")
    for name, info in TOOLS.items():
        st.markdown(f"**`{name}`**: {info['description']}")
        st.json(info["parameters"])