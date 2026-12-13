import sqlite3
import sys

from security import new_salt, hash_password

DB_NAME = "timetable.db"

# Fictional demo students: (student_id, USN, name, program, DOB as DDMMYYYY = password)
DEMO_STUDENTS = [
    ("S001", "1MS25CS001", "Aarav Sharma", "CSE Core (2nd year)", "12052007"),
    ("S002", "1MS25CS002", "Diya Nair", "CSE AI & ML track (2nd year)", "23092007"),
]


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS courses (
        course_id INTEGER PRIMARY KEY AUTOINCREMENT,
        course_code TEXT UNIQUE NOT NULL,
        course_name TEXT NOT NULL,
        faculty_name TEXT NOT NULL)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS timetable (
        schedule_id INTEGER PRIMARY KEY AUTOINCREMENT,
        course_code TEXT NOT NULL,
        day TEXT NOT NULL,
        start_time TEXT NOT NULL,
        end_time TEXT NOT NULL,
        room TEXT NOT NULL,
        FOREIGN KEY (course_code) REFERENCES courses(course_code))""")
    cur.execute("""CREATE TABLE IF NOT EXISTS students (
        student_id TEXT PRIMARY KEY,
        usn TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        program TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        salt TEXT NOT NULL)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS enrollments (
        student_id TEXT NOT NULL,
        course_code TEXT NOT NULL,
        PRIMARY KEY (student_id, course_code),
        FOREIGN KEY (student_id) REFERENCES students(student_id),
        FOREIGN KEY (course_code) REFERENCES courses(course_code))""")
    cur.execute("""CREATE TABLE IF NOT EXISTS execution_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question TEXT,
        tool_name TEXT,
        arguments TEXT,
        result TEXT,
        status TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    conn.commit()
    conn.close()


def seed_data():
    conn = get_connection()
    cur = conn.cursor()
    if cur.execute("SELECT COUNT(*) FROM courses").fetchone()[0] > 0:
        conn.close()
        return

    courses = [
        ("PY101", "Python Programming", "Dr. Kumar"),
        ("DB101", "DBMS", "Dr. Priya"),
        ("DS101", "Data Structures", "Prof. Anand"),
        ("OOP101", "Object Oriented Programming", "Prof. Sneha"),
        ("DDCO101", "Digital Design and Computer Organization", "Dr. Ramesh"),
        ("DMS101", "Discrete Mathematical Structures", "Dr. Rao"),
        ("AI101", "Artificial Intelligence", "Dr. Meera"),
        ("ML101", "Machine Learning", "Dr. Vikram"),
    ]
    cur.executemany(
        "INSERT INTO courses (course_code, course_name, faculty_name) VALUES (?,?,?)", courses)

    slots = [
        # Monday
        ("PY101", "Monday", "09:00", "10:00", "Lab 204"),
        ("DS101", "Monday", "10:00", "11:00", "Room 201"),
        ("DMS101", "Monday", "11:00", "12:00", "Room 102"),
        ("DB101", "Monday", "13:00", "14:00", "Room 301"),
        ("AI101", "Monday", "14:00", "15:00", "Room 205"),
        # Tuesday
        ("OOP101", "Tuesday", "09:00", "10:00", "Room 202"),
        ("DDCO101", "Tuesday", "10:00", "11:00", "Lab 105"),
        ("ML101", "Tuesday", "11:00", "12:00", "Room 206"),
        ("PY101", "Tuesday", "13:00", "14:00", "Lab 204"),
        ("DS101", "Tuesday", "14:00", "15:00", "Room 201"),
        # Wednesday
        ("DMS101", "Wednesday", "09:00", "10:00", "Room 102"),
        ("DB101", "Wednesday", "10:00", "11:00", "Room 301"),
        ("OOP101", "Wednesday", "11:00", "12:00", "Room 202"),
        ("AI101", "Wednesday", "13:00", "14:00", "Room 205"),
        ("ML101", "Wednesday", "14:00", "15:00", "Room 206"),
        ("DDCO101", "Wednesday", "15:00", "16:00", "Lab 105"),
        # Thursday
        ("DS101", "Thursday", "09:00", "10:00", "Room 201"),
        ("PY101", "Thursday", "10:00", "11:00", "Lab 204"),
        ("DDCO101", "Thursday", "11:00", "12:00", "Lab 105"),
        ("DMS101", "Thursday", "13:00", "14:00", "Room 102"),
        ("OOP101", "Thursday", "14:00", "15:00", "Room 202"),
        # Friday
        ("ML101", "Friday", "09:00", "10:00", "Room 206"),
        ("AI101", "Friday", "10:00", "11:00", "Room 205"),
        ("DB101", "Friday", "11:00", "12:00", "Room 301"),
    ]
    cur.executemany(
        "INSERT INTO timetable (course_code, day, start_time, end_time, room) VALUES (?,?,?,?,?)", slots)

    for sid, usn, name, program, dob in DEMO_STUDENTS:
        salt = new_salt()
        cur.execute(
            "INSERT INTO students (student_id, usn, name, program, password_hash, salt) VALUES (?,?,?,?,?,?)",
            (sid, usn, name, program, hash_password(dob, salt), salt))

    enrollments = (
        [("S001", c) for c in ["PY101", "DB101", "DS101", "OOP101", "DDCO101", "DMS101"]]
        + [("S002", c) for c in ["PY101", "DB101", "DS101", "DMS101", "AI101", "ML101"]]
    )
    cur.executemany("INSERT INTO enrollments (student_id, course_code) VALUES (?,?)", enrollments)
    conn.commit()
    conn.close()


def reset_db():
    """Drops everything and re-creates the sample data (also clears execution history)."""
    conn = get_connection()
    for table in ["execution_history", "enrollments", "students", "timetable", "courses"]:
        conn.execute(f"DROP TABLE IF EXISTS {table}")
    conn.commit()
    conn.close()
    init_db()
    seed_data()


if __name__ == "__main__":
    if "--reset" in sys.argv:
        reset_db()
        print("Database reset with fresh sample data.")
    else:
        init_db()
        seed_data()
        print("Database ready.")