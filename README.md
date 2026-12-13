# Course Timetable Tool-Calling Assistant

A student asks a question in plain English. A tool is selected, Python validates the arguments and runs it on a SQLite database, and the answer is built only from the returned data.

## Features
- Student login with USN and date of birth (hashed passwords, locks after 5 failed attempts)
- Natural-language timetable questions
- Five tools: `get_timetable`, `list_courses`, `get_faculty`, `get_next_class`, `get_my_classes`
- Validation of tool names, arguments, course codes and days
- Add and delete timetable records, with clash detection
- Weekly timetable grid and course list
- Execution history with CSV download
- Mock (rule-based) mode by default, optional LLM mode

## Technology
Python 3.10+, Streamlit, SQLite, pytest, Git and GitHub.

## Setup (Windows PowerShell)
```
git clone https://github.com/YOUR-USERNAME/course-timetable-assistant.git
cd course-timetable-assistant
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python database.py
streamlit run frontend/app.py
```
`python database.py` creates `timetable.db` with sample data. To restore the sample data (this also clears history), run `python database.py --reset`.

Demo accounts with fictional data are listed on the login page.

## AI modes
| Mode | Setting | Needs a key |
|---|---|---|
| Mock (default) | `LLM_MODE=mock` | No |
| LLM | `LLM_MODE=llm` | Yes (Anthropic API key) |

To use LLM mode:
1. `python -m pip install anthropic`
2. `copy .env.example .env`
3. In `.env`, set `LLM_MODE=llm` and `LLM_API_KEY` to your key.
4. Restart the app.

If the LLM call fails, the app falls back to the rule-based selector and says so. Never commit `.env`.

## Project structure
```
frontend/app.py       Starts the app
frontend/view.py      Screens
frontend/styles.py    Theme and layout
assistant.py          Tool selection and grounded answers
tools.py              Tools, validation, execution, logging
database.py           Schema and sample data
security.py           Password hashing
tests/                Automated tests
app.py                Earlier interface
.env.example          Settings template
```

## Database
| Table | Contents |
|---|---|
| `courses` | course code, name, faculty |
| `timetable` | course code, day, start time, end time, room |
| `students` | USN, name, program, password hash and salt |
| `enrollments` | which student takes which course |
| `execution_history` | question, tool, arguments, result, status |

## Example queries
| Question | Result |
|---|---|
| Where is the DBMS class on Monday? | Time, room and faculty |
| What's my next class? | The logged-in student's next class |
| Who teaches Machine Learning? | Faculty name |
| When is the class? | Error: missing course or day |
| Python on Sunday | Error: invalid day |
| Find XYZ101 on Monday | Error: invalid course code |
| When is ML on Monday? | No schedule found |

## Tests
```
python -m pytest -v
```

## Safety
Only registered tools can run, SQL is parameterised, the student ID comes from the login session, and every tool call is logged.

## Limitations and improvements
- The rule-based selector understands limited phrasing.
- Date-of-birth passwords are guessable; use unique passwords.
- Any logged-in student can edit the timetable; add an admin role.
