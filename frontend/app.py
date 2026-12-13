"""Frontend entry point.  Run from the project folder:  streamlit run frontend/app.py"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # lets Python find your backend files

from database import init_db, seed_data
from tools import students_have_login
import view as views
from styles import CSS

st.set_page_config(page_title="Course Timetable Assistant", page_icon="🗓️", layout="wide",
                   initial_sidebar_state="collapsed")
init_db()
seed_data()

if not students_have_login():
    st.error("This database is from an older version. Stop the app and run:  python database.py --reset")
    st.stop()

st.markdown(CSS, unsafe_allow_html=True)

if "user" not in st.session_state:
    views.login_page()
    st.stop()

st.session_state.setdefault("messages", [])
st.session_state.setdefault("page", "home")

with st.container(key="topbar"):
    brand, n1, n2, n3, out_col = st.columns([3, 1.4, 1.4, 1.4, 1.3], vertical_alignment="center")
    with brand:
        views.show(views.BRAND)
    n1.button("Assistant", key="nav_ask", on_click=views.go_to, args=("ask",), width="stretch")
    n2.button("Timetable", key="nav_week", on_click=views.go_to, args=("week",), width="stretch")
    n3.button("Courses", key="nav_courses", on_click=views.go_to, args=("courses",), width="stretch")
    out_col.button("Log out", key="logout", on_click=views.log_out, width="stretch")


PAGES = {
    "home": (views.home_page, ":material/home:", "Home"),
    "ask": (views.assistant_page, ":material/chat:", "Assistant"),
    "week": (views.week_page, ":material/calendar_month:", "Weekly timetable"),
    "manage": (views.manage_page, ":material/edit_calendar:", "Manage timetable"),
    "courses": (views.courses_page, ":material/menu_book:", "Courses"),
    "history": (views.history_page, ":material/history:", "Execution history"),
    "system": (views.system_page, ":material/shield:", "System and safety"),
}

PAGES[st.session_state.page][0]()

# ---------------- Floating dock ----------------
with st.container(key="dock", horizontal=True):
    for key, (_, icon, label) in PAGES.items():
        st.button("", key=f"dock_{key}", icon=icon, help=label, on_click=views.go_to, args=(key,),
                  type="primary" if st.session_state.page == key else "secondary", width="content")

