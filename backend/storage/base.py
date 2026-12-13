"""
What every database backend must provide.

The routes only call these methods, so they never know (or care) whether
the data lives in MongoDB, Postgres, MySQL or SQLite.

User ids are always strings, whatever the database uses internally.
A user is returned as a dict:
    {"id", "username", "email", "password_hash"}
A user is enrolled when they have a voiceprint (get_voiceprint is not None).
"""
from datetime import datetime, timezone


def now():
    return datetime.now(timezone.utc)


class DuplicateUserError(Exception):
    """Raised when the username or email is already taken."""


class Store:
    def init(self):
        """Create tables / indexes if they don't exist yet. Safe to run every start."""
        raise NotImplementedError

    def create_user(self, username, email, password_hash) -> str:
        """Save a new user and return their id. Raises DuplicateUserError."""
        raise NotImplementedError

    def find_user_by_email(self, email):
        raise NotImplementedError

    def find_user_by_id(self, user_id):
        raise NotImplementedError

    def save_voiceprint(self, user_id, embedding, sample_count, model):
        """Store (or replace) the user's voiceprint."""
        raise NotImplementedError

    def get_voiceprint(self, user_id):
        """The stored embedding as a list of numbers, or None."""
        raise NotImplementedError

    def log_attempt(self, user_id, score, success, reason, ip):
        """Record one voice verification attempt."""
        raise NotImplementedError

    def get_or_create_setting(self, key, make_value) -> str:
        """Return a stored setting, creating it with make_value() the first time."""
        raise NotImplementedError
