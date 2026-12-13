import os
import re
from datetime import datetime, timedelta
from dotenv import load_dotenv
from tools import execute_tool, log_execution, list_courses, TOOLS, VALID_DAYS

load_dotenv()
LLM_MODE = os.getenv("LLM_MODE", "mock").lower()        # "mock" (rule-based) or "llm"
LLM_MODEL = os.getenv("LLM_MODEL", "claude-sonnet-5-5")

COURSE_KEYWORDS = {
    "PY101": ["python", "py101"],
    "DB101": ["dbms", "database", "databases", "db101"],
    "DS101": ["ds", "dsa", "data structures", "data structure", "ds101"],
    "OOP101": ["oops", "oop", "object oriented programming", "object oriented", "oop101"],
    "DDCO101": ["ddco", "digital design", "computer organization", "ddco101"],
    "DMS101": ["dms", "discrete", "dms101"],
    "AI101": ["ai", "artificial intelligence", "ai101"],
    "ML101": ["ml", "machine learning", "ml101"],
}
ALL_DAYS = VALID_DAYS + ["Saturday", "Sunday"]  # weekends included so validation can reject them


def fmt_time(t):
    return datetime.strptime(t, "%H:%M").strftime("%I:%M %p").lstrip("0")


def extract_course(question):
    q = question.lower()
    for code, keywords in COURSE_KEYWORDS.items():
        for kw in keywords:
            if re.search(rf"\b{re.escape(kw)}\b", q):
                return code
    m = re.search(r"\b[a-z]{2,5}\d{2,3}\b", q)  # unknown code like XYZ101 -> validator rejects it
    return m.group(0).upper() if m else None


def extract_day(question):
    q = question.lower()
    for day in ALL_DAYS:
        if day.lower() in q:
            return day
    if re.search(r"\btoday\b", q):
        return datetime.now().strftime("%A")
    if re.search(r"\btomorrow\b", q):
        return (datetime.now() + timedelta(days=1)).strftime("%A")
    return None


# ------------------------- Rule-based selector (mock mode) -------------------------
def select_tool(question, student_id=None):
    """Returns (tool_name, args) or (None, {})."""
    q = question.lower()
    course, day = extract_course(question), extract_day(question)
    mine = bool(re.search(r"\b(my|mine)\b", q))

    if re.search(r"\b(next|upcoming)\b", q):
        args = {}
        if course:
            args["course_code"] = course
        elif student_id:
            args["student_id"] = student_id
        return "get_next_class", args

    if re.search(r"\b(who teaches|who is teaching|taught by|teacher|professor|faculty|sir|madam)\b", q):
        if course:
            return "get_faculty", {"course_code": course}
        return "list_courses", {}

    if not course and not day and re.search(r"\b(courses|subjects|list)\b", q):
        return "list_courses", {}

    if mine and not course:
        args = {}
        if student_id:
            args["student_id"] = student_id
        if day:
            args["day"] = day
        return "get_my_classes", args

    if course or day or re.search(r"\b(class|classes|lecture|schedule|timetable|when|where|room)\b", q):
        args = {}
        if course:
            args["course_code"] = course
        if day:
            args["day"] = day
        return "get_timetable", args

    return None, {}


# ------------------------- Real LLM selector (tool use) -------------------------
def llm_select_tool(question):
    """Asks the model to pick ONE tool + arguments. Python still validates and executes it."""
    import anthropic  # imported lazily so mock mode needs no package/key
    key = os.getenv("LLM_API_KEY", "")
    if not key or key == "your_key_here":
        raise RuntimeError("LLM_API_KEY is not set")
    client = anthropic.Anthropic(api_key=key)
    tools = [
        {"name": name, "description": t["description"],
         "input_schema": {"type": "object", **t["schema"]}}
        for name, t in TOOLS.items()
    ]
    course_lines = "\n".join(f"- {c['course_code']}: {c['course_name']}" for c in list_courses())
    system = (
        "You are the tool-selection layer of a college timetable assistant. Choose exactly one tool for "
        "the student's question and fill in its arguments. Never answer from your own knowledge and never "
        "invent timetable data. Map subject names to course codes using this list:\n"
        f"{course_lines}\n"
        "Use full day names (Monday, Tuesday, ...). Pass only the arguments the student mentioned. "
        "If the question is not about the timetable, do not call a tool."
    )
    resp = client.messages.create(
        model=LLM_MODEL, max_tokens=300, system=system, tools=tools,
        messages=[{"role": "user", "content": question}],
    )
    for block in resp.content:
        if getattr(block, "type", "") == "tool_use":
            return block.name, dict(block.input)
    return None, {}


def _inject_student(tool, args, student_id):
    """The student id comes from the app session, never from the model or the user's text."""
    args = {k: v for k, v in args.items() if k != "student_id"}
    if student_id and (tool == "get_my_classes" or (tool == "get_next_class" and "course_code" not in args)):
        args["student_id"] = student_id
    return args


# ------------------------- Grounded answers -------------------------
def compose_answer(tool_name, status, result, args):
    """Builds the final answer ONLY from the tool result."""
    if status == "error":
        return f"Sorry, I couldn't run that: {result}"

    if tool_name == "list_courses":
        lines = [f"- {c['course_code']}: {c['course_name']} ({c['faculty_name']})" for c in result]
        return "Available courses:\n" + "\n".join(lines)

    if tool_name == "get_faculty":
        if not result:
            return "No course found."
        r = result[0]
        return f"{r['course_name']} ({r['course_code']}) is taught by {r['faculty_name']}."

    if tool_name == "get_next_class":
        if not result:
            return "No upcoming class found."
        r = result[0]
        when = {0: "today", 1: "tomorrow"}.get(r["days_ahead"], f"on {r['day']}")
        return (f"Your next class is {r['course_name']} ({r['course_code']}) {when} ({r['day']}) "
                f"from {fmt_time(r['start_time'])} to {fmt_time(r['end_time'])} in {r['room']} "
                f"with {r['faculty_name']}.")

    if tool_name in ("get_timetable", "get_my_classes"):
        if not result:
            what = ", ".join(f"{k}={v}" for k, v in args.items() if k != "student_id") or "your courses"
            return f"No schedule found for {what}."
        lines = [
            f"- {r['course_name']} ({r['course_code']}) with {r['faculty_name']}: "
            f"{r['day']} {fmt_time(r['start_time'])}-{fmt_time(r['end_time'])} in {r['room']}"
            for r in result
        ]
        head = "Here are your classes:" if tool_name == "get_my_classes" else "Here is what I found:"
        return head + "\n" + "\n".join(lines)

    return "Done."


def process_question(question, student_id=None):
    question = question.strip()
    if not question:
        return {"tool": None, "args": {}, "status": "error", "result": None,
                "answer": "Please type a question.", "selector": "none", "note": ""}

    selector, note = "rule-based (mock)", ""
    if LLM_MODE == "llm":
        try:
            tool_name, args = llm_select_tool(question)
            args = _inject_student(tool_name, args, student_id)
            selector = f"LLM ({LLM_MODEL})"
        except Exception as e:  # no key, no package, network error... -> fall back
            note = f"LLM unavailable ({type(e).__name__}: {e}). Used the rule-based fallback."
            tool_name, args = select_tool(question, student_id)
    else:
        tool_name, args = select_tool(question, student_id)

    if tool_name is None:
        msg = ("I can only help with timetable questions, e.g. 'When is Python on Monday?', "
               "'What's my next class?' or 'Show all courses'.")
        log_execution(question, "none", {}, msg, "error")
        return {"tool": None, "args": {}, "status": "error", "result": msg, "answer": msg,
                "selector": selector, "note": note}

    status, result = execute_tool(tool_name, args, question)
    answer = compose_answer(tool_name, status, result, args)
    return {"tool": tool_name, "args": args, "status": status, "result": result,
            "answer": answer, "selector": selector, "note": note}