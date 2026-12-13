import json
from database import get_connection

VALID_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]

def get_valid_course_codes():
    conn = get_connection()
    rows = conn.execute("SELECT course_code FROM courses").fetchall()
    conn.close()
    return [r["course_code"] for r in rows]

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
    query += " ORDER BY t.day, t.start_time"
    conn = get_connection()
    rows = [dict(r) for r in conn.execute(query, params).fetchall()]
    conn.close()
    return rows

def list_courses():
    """Purpose: list all courses and faculty. Params: none."""
    conn = get_connection()
    rows = [dict(r) for r in conn.execute("SELECT course_code, course_name, faculty_name FROM courses").fetchall()]
    conn.close()
    return rows

def add_timetable_entry(course_code, day, start_time, end_time, room):
    """Used by the Manage Timetable page (not exposed to the assistant)."""
    ok, msg = validate_args("get_timetable", {"course_code": course_code, "day": day})
    if not ok:
        return False, msg
    if not (start_time and end_time and room):
        return False, "Start time, end time and room are required."
    conn = get_connection()
    conn.execute("INSERT INTO timetable (course_code, day, start_time, end_time, room) VALUES (?,?,?,?,?)",
                 (course_code, day, start_time, end_time, room))
    conn.commit()
    conn.close()
    return True, "Timetable entry added."

TOOLS = {
    "get_timetable": {
        "function": get_timetable,
        "description": "Get timetable records for a course and/or day.",
        "parameters": {"course_code": "str (e.g. PY101)", "day": "str (Monday-Friday)"},
    },
    "list_courses": {
        "function": list_courses,
        "description": "List all available courses with faculty names.",
        "parameters": {},
    },
}

def validate_args(tool_name, args):
    if tool_name not in TOOLS:
        return False, f"Unknown tool '{tool_name}'. Allowed tools: {list(TOOLS)}"
    if tool_name == "get_timetable":
        code, day = args.get("course_code"), args.get("day")
        if not code and not day:
            return False, "Missing input: please mention a course (e.g. Python) or a day."
        if code and code not in get_valid_course_codes():
            return False, f"Invalid course code '{code}'. Valid codes: {get_valid_course_codes()}"
        if day and day not in VALID_DAYS:
            return False, f"Invalid day '{day}'. Allowed days: {VALID_DAYS}"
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
    conn.execute("INSERT INTO execution_history (question, tool_name, arguments, result, status) VALUES (?,?,?,?,?)",
                 (question, tool_name, json.dumps(args), json.dumps(result), status))
    conn.commit()
    conn.close()