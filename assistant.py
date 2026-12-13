import os
import re
from dotenv import load_dotenv
from tools import execute_tool, log_execution, VALID_DAYS

load_dotenv()
LLM_MODE = os.getenv("LLM_MODE", "mock")  # "mock" = rule-based selector, no API needed

COURSE_KEYWORDS = {
    "PY101": ["python", "py101"],
    "DB101": ["dbms", "database", "db101"],
    "MA101": ["math", "maths", "mathematics", "ma101"],
    "AI101": ["ai", "artificial intelligence", "ai101"],
}
ALL_DAYS = VALID_DAYS + ["Saturday", "Sunday"]  # weekend included so validation can reject it


def extract_course(question):
    q = question.lower()
    for code, keywords in COURSE_KEYWORDS.items():
        for kw in keywords:
            if re.search(rf"\b{re.escape(kw)}\b", q):
                return code
    # unknown code like XYZ101 -> pass it through so validation rejects it
    m = re.search(r"\b[a-z]{2,4}\d{2,3}\b", q)
    return m.group(0).upper() if m else None


def extract_day(question):
    q = question.lower()
    for day in ALL_DAYS:
        if day.lower() in q:
            return day
    return None


def select_tool(question):
    """Rule-based tool selector (mock mode). Returns (tool_name, args) or (None, {})."""
    q = question.lower()
    course, day = extract_course(question), extract_day(question)

    if not course and not day and re.search(r"\b(courses|subjects|faculty|professors|list)\b", q):
        return "list_courses", {}

    if course or day or re.search(r"\b(class|classes|lecture|schedule|timetable|when|where|room)\b", q):
        args = {}
        if course:
            args["course_code"] = course
        if day:
            args["day"] = day
        return "get_timetable", args

    return None, {}


def compose_answer(tool_name, status, result, args):
    """Builds the final answer ONLY from the tool result (grounded)."""
    if status == "error":
        return f"Sorry, I couldn't run that: {result}"

    if tool_name == "list_courses":
        lines = [f"- {c['course_code']}: {c['course_name']} ({c['faculty_name']})" for c in result]
        return "Available courses:\n" + "\n".join(lines)

    if tool_name == "get_timetable":
        if not result:
            what = " ".join(f"{k}={v}" for k, v in args.items())
            return f"No schedule found for {what}."
        lines = [
            f"- {r['course_name']} ({r['course_code']}) with {r['faculty_name']}: "
            f"{r['day']} {r['start_time']}-{r['end_time']} in {r['room']}"
            for r in result
        ]
        return "Here is what I found:\n" + "\n".join(lines)

    return "Done."


def process_question(question):
    question = question.strip()
    if not question:
        return {"tool": None, "args": {}, "status": "error", "result": None,
                "answer": "Please type a question."}

    tool_name, args = select_tool(question)
    if tool_name is None:
        msg = "I can only help with timetable questions, e.g. 'When is Python on Monday?' or 'Show all courses'."
        log_execution(question, "none", {}, msg, "error")
        return {"tool": None, "args": {}, "status": "error", "result": msg, "answer": msg}

    status, result = execute_tool(tool_name, args, question)
    answer = compose_answer(tool_name, status, result, args)
    return {"tool": tool_name, "args": args, "status": status, "result": result, "answer": answer}