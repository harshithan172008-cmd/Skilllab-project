import sqlite3

DB_NAME = "timetable.db"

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
        ("MA101", "Mathematics", "Dr. Rao"),
        ("AI101", "Artificial Intelligence", "Dr. Meera"),
    ]
    cur.executemany("INSERT INTO courses (course_code, course_name, faculty_name) VALUES (?,?,?)", courses)
    slots = [
        ("PY101", "Monday", "10:00", "11:00", "Lab 204"),
        ("PY101", "Wednesday", "09:00", "10:00", "Lab 204"),
        ("PY101", "Friday", "14:00", "15:00", "Lab 204"),
        ("DB101", "Monday", "11:00", "12:00", "Room 301"),
        ("DB101", "Thursday", "10:00", "11:00", "Room 301"),
        ("DB101", "Friday", "11:00", "12:00", "Room 301"),
        ("MA101", "Tuesday", "09:00", "10:00", "Room 102"),
        ("MA101", "Wednesday", "10:00", "11:00", "Room 102"),
        ("MA101", "Thursday", "14:00", "15:00", "Room 102"),
        ("AI101", "Tuesday", "11:00", "12:00", "Room 205"),
        ("AI101", "Thursday", "09:00", "10:00", "Room 205"),
        ("AI101", "Wednesday", "14:00", "15:00", "Room 205"),
    ]
    cur.executemany("INSERT INTO timetable (course_code, day, start_time, end_time, room) VALUES (?,?,?,?,?)", slots)
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    seed_data()
    print("Database ready.")