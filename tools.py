import json
import re
from datetime import datetime
from database import get_connection
from security import normalize_dob, verify_password

VALID_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
DAY_ORDER = {d: i for i, d in enumerate(VALID_DAYS)}
TIME_RE = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
PERIODS = [("09:00", "10:00"), ("10:00", "11:00"), ("11:00", "12:00"),
           ("13:00", "14:00"), ("14:00", "15:00"), ("15:00", "16:00")]
LUNCH = ("12:00", "13:00")


def _rows(query, params=()):
    conn = get_connection()
    rows = [dict(r) for r in conn.execute(query, params).fetchall()]
    conn.close()
    return rows


def get_valid_course_codes():
    return [r["course_code"] for r in _rows("SELECT course_code FROM courses")]


def get_valid_student_ids():
    return [r["student_id"] for r in _rows("SELECT student_id FROM students")]


def get_students():
    return _rows("SELECT student_id, name, program FROM students ORDER BY student_id")


def get_enrolled_codes(student_id):
    return [r["course_code"] for r in _rows(
        "SELECT course_code FROM enrollments WHERE student_id = ? ORDER BY course_code", (student_id,))]


# ------------------------- TOOLS -------------------------
def get_timetable(course_code=None, day=None):
    """Purpose: fetch timetable records.
    Params: course_code (str, optional), day (str, optional). At least one is required."""
    query = """SELECT t.course_code, c.course_name, c.faculty_name,
                      t.day, t.start_time, t.end_time, t.room
               FROM timetable t JOIN courses c ON t.course_code = c.course_code
               WHERE 1=1"""
    params = []
    if course_code:
        query += " AND t.course_code = ?"
        params.append(course_code)
    if day:
        query += " AND t.day = ?"
        params.append(day)
    rows = _rows(query, params)
    rows.sort(key=lambda r: (DAY_ORDER.get(r["day"], 9), r["start_time"]))
    return rows


def list_courses():
    """Purpose: list all courses and faculty. Params: none."""
    return _rows("SELECT course_code, course_name, faculty_name FROM courses ORDER BY course_id")


def get_faculty(course_code):
    """Purpose: find who teaches a course. Params: course_code (str, required)."""
    return _rows("SELECT course_code, course_name, faculty_name FROM courses WHERE course_code = ?",
                 (course_code,))


def get_my_classes(student_id, day=None):
    """Purpose: timetable of the courses a student is enrolled in.
    Params: student_id (str, injected by the app, never by the model), day (str, optional)."""
    query = """SELECT t.course_code, c.course_name, c.faculty_name,
                      t.day, t.start_time, t.end_time, t.room
               FROM enrollments e
               JOIN timetable t ON e.course_code = t.course_code
               JOIN courses c ON c.course_code = t.course_code
               WHERE e.student_id = ?"""
    params = [student_id]
    if day:
        query += " AND t.day = ?"
        params.append(day)
    rows = _rows(query, params)
    rows.sort(key=lambda r: (DAY_ORDER.get(r["day"], 9), r["start_time"]))
    return rows


def get_next_class(course_code=None, student_id=None, now=None):
    """Purpose: next upcoming class from the current day/time.
    Params: course_code (str, optional), student_id (str, injected by the app, optional)."""
    now = now or datetime.now()
    today_idx = now.weekday()  # Monday = 0
    now_time = now.strftime("%H:%M")
    rows = get_my_classes(student_id) if student_id else get_timetable()
    if course_code:
        rows = [r for r in rows if r["course_code"] == course_code]
    best = None
    for r in rows:
        days_ahead = (DAY_ORDER[r["day"]] - today_idx) % 7
        if days_ahead == 0 and r["start_time"] <= now_time:
            days_ahead = 7  # today's class already started -> next week
        key = (days_ahead, r["start_time"])
        if best is None or key < best[0]:
            best = (key, r)
    if best is None:
        return []
    result = dict(best[1])
    result["days_ahead"] = best[0][0]
    return [result]


TOOLS = {
    "get_timetable": {
        "function": get_timetable,
        "description": "Get timetable records for a course and/or a day.",
        "parameters": {"course_code": "str (e.g. PY101), optional", "day": "str (Monday-Friday), optional"},
        "schema": {"properties": {
            "course_code": {"type": "string", "description": "Course code such as PY101"},
            "day": {"type": "string", "description": "Full day name, e.g. Monday"}}, "required": []},
    },
    "list_courses": {
        "function": list_courses,
        "description": "List all available courses with faculty names.",
        "parameters": {},
        "schema": {"properties": {}, "required": []},
    },
    "get_faculty": {
        "function": get_faculty,
        "description": "Find the faculty member who teaches a course.",
        "parameters": {"course_code": "str (e.g. DB101), required"},
        "schema": {"properties": {
            "course_code": {"type": "string", "description": "Course code such as DB101"}},
            "required": ["course_code"]},
    },
    "get_next_class": {
        "function": get_next_class,
        "description": "Find the next upcoming class from the current day and time, optionally for one course. "
                       "Without a course it means the logged-in student's next class.",
        "parameters": {"course_code": "str (optional)", "student_id": "str (injected by app)"},
        "schema": {"properties": {
            "course_code": {"type": "string", "description": "Course code such as PY101"}}, "required": []},
    },
    "get_my_classes": {
        "function": get_my_classes,
        "description": "Show the logged-in student's own classes (for 'my classes', 'my timetable'), optionally on one day.",
        "parameters": {"student_id": "str (injected by app), required", "day": "str (Monday-Friday), optional"},
        "schema": {"properties": {
            "day": {"type": "string", "description": "Full day name, e.g. Friday"}}, "required": []},
    },
}


# ------------------------- VALIDATION -------------------------
def validate_args(tool_name, args):
    if tool_name not in TOOLS:
        return False, f"Unknown tool '{tool_name}'. Allowed tools: {list(TOOLS)}"
    extra = set(args) - set(TOOLS[tool_name]["parameters"])
    if extra:
        return False, f"Unexpected arguments for {tool_name}: {sorted(extra)}"
    code, day, sid = args.get("course_code"), args.get("day"), args.get("student_id")
    if tool_name == "get_timetable" and not code and not day:
        return False, "Missing input: please mention a course (e.g. Python) or a day."
    if tool_name == "get_faculty" and not code:
        return False, "Missing input: please mention which course (e.g. DBMS)."
    if tool_name == "get_my_classes" and not sid:
        return False, "Missing input: select a student in the sidebar first."
    if code and code not in get_valid_course_codes():
        return False, f"Invalid course code '{code}'. Valid codes: {get_valid_course_codes()}"
    if day and day not in VALID_DAYS:
        return False, f"Invalid day '{day}'. Allowed days: {VALID_DAYS}"
    if sid and sid not in get_valid_student_ids():
        return False, f"Invalid student id '{sid}'."
    return True, "OK"


def execute_tool(tool_name, args, question=""):
    """Validates, executes, and logs. Returns (status, result_or_error)."""
    ok, msg = validate_args(tool_name, args)
    if not ok:
        log_execution(question, tool_name, args, msg, "error")
        return "error", msg
    result = TOOLS[tool_name]["function"](**args)
    log_execution(question, tool_name, args, result, "success")
    return "success", result


def log_execution(question, tool_name, args, result, status):
    conn = get_connection()
    conn.execute(
        "INSERT INTO execution_history (question, tool_name, arguments, result, status) VALUES (?,?,?,?,?)",
        (question, tool_name, json.dumps(args), json.dumps(result), status))
    conn.commit()
    conn.close()


# ------------------------- MANAGE TIMETABLE -------------------------
def find_conflict(course_code, day, start_time, end_time, room):
    """Returns a clash message, or None if the slot is free."""
    faculty = _rows("SELECT faculty_name FROM courses WHERE course_code = ?",
                    (course_code,))[0]["faculty_name"]
    rows = _rows(
        """SELECT t.course_code, t.start_time, t.end_time, t.room, c.faculty_name
           FROM timetable t JOIN courses c ON t.course_code = c.course_code
           WHERE t.day = ? ORDER BY t.start_time""", (day,))
    for r in rows:
        if not (start_time < r["end_time"] and end_time > r["start_time"]):
            continue  # no time overlap
        span = f"{r['start_time']}-{r['end_time']}"
        if r["room"].lower() == room.lower():
            return f"Room clash: {room} is already used by {r['course_code']} on {day} {span}."
        if r["course_code"] == course_code:
            return f"{course_code} is already scheduled on {day} {span}."
        if r["faculty_name"] == faculty:
            return f"Faculty clash: {faculty} already teaches {r['course_code']} on {day} {span}."
        shared = _rows(
            """SELECT COUNT(*) AS n FROM enrollments a JOIN enrollments b ON a.student_id = b.student_id
               WHERE a.course_code = ? AND b.course_code = ?""", (course_code, r["course_code"]))[0]["n"]
        if shared:
            return (f"Student clash: {shared} student(s) are enrolled in both {course_code} and "
                    f"{r['course_code']} ({day} {span}).")
    return None


def add_timetable_entry(course_code, day, start_time, end_time, room):
    ok, msg = validate_args("get_timetable", {"course_code": course_code, "day": day})
    if not ok:
        return False, msg
    if not course_code or not day:
        return False, "Course and day are required."
    if not room:
        return False, "Room is required."
    if not (TIME_RE.fullmatch(start_time) and TIME_RE.fullmatch(end_time)):
        return False, "Times must be in HH:MM 24-hour format, e.g. 09:00."
    if start_time >= end_time:
        return False, "End time must be after start time."
    clash = find_conflict(course_code, day, start_time, end_time, room)
    if clash:
        return False, clash
    conn = get_connection()
    conn.execute(
        "INSERT INTO timetable (course_code, day, start_time, end_time, room) VALUES (?,?,?,?,?)",
        (course_code, day, start_time, end_time, room))
    conn.commit()
    conn.close()
    return True, "Timetable entry added."


def delete_timetable_entry(schedule_id):
    conn = get_connection()
    cur = conn.execute("DELETE FROM timetable WHERE schedule_id = ?", (schedule_id,))
    conn.commit()
    conn.close()
    return cur.rowcount > 0


# ------------------------- LOGIN -------------------------
def students_have_login():
    """False if the database was created before the login feature (needs --reset)."""
    conn = get_connection()
    cols = [r["name"] for r in conn.execute("PRAGMA table_info(students)").fetchall()]
    conn.close()
    return "usn" in cols


def authenticate(usn, dob_text):
    """USN + date of birth (DDMMYYYY). Returns the student's profile dict, or None."""
    usn = (usn or "").strip().upper()
    dob = normalize_dob(dob_text)
    if not usn or not dob:
        return None
    rows = _rows(
        "SELECT student_id, usn, name, program, password_hash, salt FROM students WHERE usn = ?", (usn,))
    if not rows or not verify_password(dob, rows[0]["salt"], rows[0]["password_hash"]):
        return None
    r = rows[0]
    return {"student_id": r["student_id"], "usn": r["usn"], "name": r["name"], "program": r["program"]}