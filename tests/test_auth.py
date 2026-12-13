import tools
from database import get_connection


def test_login_success_with_different_dob_formats():
    for dob in ["12052007", "12-05-2007", "12/05/2007"]:
        user = tools.authenticate("1MS25CS001", dob)
        assert user and user["student_id"] == "S001"


def test_usn_is_case_and_space_insensitive():
    assert tools.authenticate(" 1ms25cs002 ", "23092007")["name"] == "Diya Nair"


def test_wrong_password_rejected():
    assert tools.authenticate("1MS25CS001", "01012000") is None


def test_unknown_usn_rejected():
    assert tools.authenticate("1MS25CS999", "12052007") is None


def test_bad_dob_format_rejected():
    assert tools.authenticate("1MS25CS001", "12-05-07") is None
    assert tools.authenticate("1MS25CS001", "") is None


def test_password_is_not_stored_in_plain_text():
    conn = get_connection()
    row = conn.execute("SELECT password_hash, salt FROM students WHERE usn = '1MS25CS001'").fetchone()
    conn.close()
    assert "12052007" not in row["password_hash"]
    assert len(row["password_hash"]) == 64 and len(row["salt"]) == 32