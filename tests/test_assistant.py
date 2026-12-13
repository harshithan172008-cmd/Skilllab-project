import assistant


def test_select_course_and_day():
    tool, args = assistant.select_tool("When is my Python lecture on Monday?", "S001")
    assert tool == "get_timetable" and args == {"course_code": "PY101", "day": "Monday"}


def test_select_list_courses():
    assert assistant.select_tool("Show all courses") == ("list_courses", {})


def test_select_faculty():
    assert assistant.select_tool("Who teaches machine learning?") == ("get_faculty", {"course_code": "ML101"})


def test_select_my_classes_injects_student():
    tool, args = assistant.select_tool("Show my classes on Friday", "S001")
    assert tool == "get_my_classes" and args == {"student_id": "S001", "day": "Friday"}


def test_select_next_class_for_student():
    tool, args = assistant.select_tool("What's my next class?", "S002")
    assert tool == "get_next_class" and args == {"student_id": "S002"}


def test_new_subject_keywords():
    for text, code in [("ds on monday", "DS101"), ("oops on tuesday", "OOP101"),
                       ("ddco on wednesday", "DDCO101"), ("dms on thursday", "DMS101"),
                       ("ml on tuesday", "ML101"), ("ai on friday", "AI101")]:
        assert assistant.extract_course(text) == code


def test_model_cannot_choose_student_id():
    args = assistant._inject_student("get_my_classes", {"student_id": "S002"}, "S001")
    assert args == {"student_id": "S001"}


def test_grounded_faculty_answer():
    out = assistant.process_question("Who teaches DBMS?")
    assert out["status"] == "success" and "Dr. Priya" in out["answer"]


def test_invalid_day_message():
    out = assistant.process_question("Python on Sunday")
    assert out["status"] == "error" and "Invalid day" in out["answer"]


def test_no_schedule_message():
    out = assistant.process_question("When is ML on Monday?")
    assert out["status"] == "success" and "No schedule found" in out["answer"]


def test_off_topic_question():
    out = assistant.process_question("Tell me a joke")
    assert out["tool"] is None and out["status"] == "error"