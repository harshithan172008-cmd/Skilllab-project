from datetime import datetime

import tools
from database import get_connection


def test_valid_lookup():
    status, rows = tools.execute_tool("get_timetable", {"course_code": "PY101", "day": "Monday"})
    assert status == "success" and len(rows) == 1 and rows[0]["room"] == "Lab 204"


def test_missing_arguments():
    status, msg = tools.execute_tool("get_timetable", {})
    assert status == "error" and "Missing input" in msg


def test_invalid_course_code():
    status, msg = tools.execute_tool("get_timetable", {"course_code": "XYZ101"})
    assert status == "error" and "Invalid course code" in msg


def test_invalid_day():
    status, msg = tools.execute_tool("get_timetable", {"course_code": "PY101", "day": "Sunday"})
    assert status == "error" and "Invalid day" in msg


def test_no_schedule_returns_empty_list():
    status, rows = tools.execute_tool("get_timetable", {"course_code": "ML101", "day": "Monday"})
    assert status == "success" and rows == []


def test_unknown_tool_rejected():
    status, msg = tools.execute_tool("delete_everything", {})
    assert status == "error" and "Unknown tool" in msg


def test_unexpected_argument_rejected():
    status, msg = tools.execute_tool("list_courses", {"sql": "DROP TABLE courses"})
    assert status == "error" and "Unexpected arguments" in msg


def test_sql_injection_attempt_rejected():
    status, _ = tools.execute_tool("get_timetable", {"course_code": "PY101' OR '1'='1"})
    assert status == "error"


def test_seed_data_size():
    assert len(tools.list_courses()) == 8
    assert len(tools.get_timetable()) == 24


def test_history_is_logged():
    tools.execute_tool("list_courses", {}, "show courses")
    tools.execute_tool("get_timetable", {}, "bad call")
    conn = get_connection()
    n = conn.execute("SELECT COUNT(*) FROM execution_history").fetchone()[0]
    conn.close()
    assert n == 2


def test_next_class_same_day():
    r = tools.get_next_class(now=datetime(2026, 12, 14, 8, 0))[0]  # Monday 08:00
    assert (r["course_code"], r["days_ahead"]) == ("PY101", 0)


def test_next_class_skips_started_class():
    r = tools.get_next_class(now=datetime(2026, 12, 14, 9, 30))[0]  # PY already started
    assert r["course_code"] == "DS101"


def test_next_class_from_weekend():
    r = tools.get_next_class(now=datetime(2026, 12, 13, 12, 0))[0]  # Sunday
    assert (r["day"], r["days_ahead"]) == ("Monday", 1)


def test_student_classes_only_enrolled():
    rows = tools.get_my_classes("S001", "Monday")
    assert [r["course_code"] for r in rows] == ["PY101", "DS101", "DMS101", "DB101"]


def test_student_required():
    status, msg = tools.execute_tool("get_my_classes", {})
    assert status == "error" and "select a student" in msg


def test_add_valid_entry_then_delete():
    ok, _ = tools.add_timetable_entry("DS101", "Friday", "13:00", "14:00", "Room 201")
    assert ok
    rows = tools.get_timetable("DS101", "Friday")
    assert len(rows) == 1
    conn = get_connection()
    sid = conn.execute("SELECT MAX(schedule_id) FROM timetable").fetchone()[0]
    conn.close()
    assert tools.delete_timetable_entry(sid)


def test_room_clash():
    ok, msg = tools.add_timetable_entry("DS101", "Monday", "09:30", "10:30", "Lab 204")
    assert not ok and "Room clash" in msg


def test_student_clash():
    ok, msg = tools.add_timetable_entry("PY101", "Monday", "10:30", "11:30", "Lab 204")
    assert not ok and "Student clash" in msg


def test_bad_time_format_and_order():
    assert not tools.add_timetable_entry("PY101", "Friday", "9am", "10:00", "Lab 204")[0]
    assert not tools.add_timetable_entry("PY101", "Friday", "15:00", "14:00", "Lab 204")[0]