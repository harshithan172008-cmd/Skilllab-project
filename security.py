import hashlib
import hmac
import os
import re

ITERATIONS = 100_000


def normalize_dob(text):
    """Accepts 12052007, 12-05-2007 or 12/05/2007 -> '12052007'. Returns '' if not 8 digits."""
    digits = re.sub(r"\D", "", text or "")
    return digits if len(digits) == 8 else ""


def new_salt():
    return os.urandom(16).hex()


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS).hex()


def verify_password(password, salt, expected_hash):
    return hmac.compare_digest(hash_password(password, salt), expected_hash)