"""
One storage backend for every SQL database, using SQLAlchemy Core.
Works with PostgreSQL, MySQL and SQLite: SQLAlchemy writes the right SQL for each.
"""
from sqlalchemy import (JSON, Boolean, Column, DateTime, Float, ForeignKey, Integer, MetaData,
                        String, Table, create_engine, insert, inspect, select, text)
from sqlalchemy.exc import IntegrityError
from storage.base import DuplicateUserError, Store, now

metadata = MetaData()

users = Table(
    "users", metadata,
    Column("id", Integer, primary_key=True),
    Column("username", String(100), unique=True, nullable=False),
    Column("email", String(255), unique=True, nullable=False),
    Column("password_hash", String(255), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

voiceprints = Table(
    "voiceprints", metadata,
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("embedding", JSON, nullable=False),  # list of 256 numbers
    Column("sample_count", Integer, nullable=False),
    Column("model", String(50), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)

auth_logs = Table(
    "auth_logs", metadata,
    Column("id", Integer, primary_key=True),
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("score", Float, nullable=False),
    Column("success", Boolean, nullable=False),
    Column("reason", String(100), nullable=False),
    Column("ip", String(64)),
    Column("timestamp", DateTime(timezone=True), nullable=False),
)

settings = Table(
    "settings", metadata,
    Column("key", String(100), primary_key=True),
    Column("value", String(255), nullable=False),
)


def normalize_url(url):
    """Let people write plain postgres:// or mysql:// URLs; pick the installed drivers."""
    for short, full in (("postgres://", "postgresql+psycopg://"),
                        ("postgresql://", "postgresql+psycopg://"),
                        ("mysql://", "mysql+pymysql://")):
        if url.startswith(short):
            return full + url[len(short):]
    return url


def to_int(user_id):
    try:
        return int(user_id)
    except (TypeError, ValueError):
        return None


class SqlStore(Store):
    def __init__(self, url):
        self.engine = create_engine(normalize_url(url), pool_pre_ping=True)

    def init(self):
        metadata.create_all(self.engine)  # creates missing tables only
        # Older versions kept a voice_enrolled column; it is NOT NULL, so new inserts would fail.
        if "voice_enrolled" in {c["name"] for c in inspect(self.engine).get_columns("users")}:
            with self.engine.begin() as conn:
                conn.execute(text("ALTER TABLE users DROP COLUMN voice_enrolled"))

    def _user(self, row):
        if not row:
            return None
        return {
            "id": str(row.id),
            "username": row.username,
            "email": row.email,
            "password_hash": row.password_hash,
        }

    def create_user(self, username, email, password_hash):
        try:
            with self.engine.begin() as conn:
                result = conn.execute(insert(users).values(
                    username=username, email=email, password_hash=password_hash, created_at=now()))
                return str(result.inserted_primary_key[0])
        except IntegrityError:
            raise DuplicateUserError()

    def find_user_by_email(self, email):
        with self.engine.connect() as conn:
            return self._user(conn.execute(select(users).where(users.c.email == email)).first())

    def find_user_by_id(self, user_id):
        uid = to_int(user_id)
        if uid is None:
            return None
        with self.engine.connect() as conn:
            return self._user(conn.execute(select(users).where(users.c.id == uid)).first())

    def save_voiceprint(self, user_id, embedding, sample_count, model):
        uid = int(user_id)
        values = dict(embedding=embedding, sample_count=sample_count, model=model, updated_at=now())
        with self.engine.begin() as conn:
            # Replace any old voiceprint: delete then insert works the same on every database.
            conn.execute(voiceprints.delete().where(voiceprints.c.user_id == uid))
            conn.execute(insert(voiceprints).values(user_id=uid, **values))

    def get_voiceprint(self, user_id):
        with self.engine.connect() as conn:
            row = conn.execute(select(voiceprints.c.embedding).where(voiceprints.c.user_id == int(user_id))).first()
            return row.embedding if row else None

    def log_attempt(self, user_id, score, success, reason, ip):
        with self.engine.begin() as conn:
            conn.execute(insert(auth_logs).values(
                user_id=int(user_id), score=score, success=success, reason=reason, ip=ip, timestamp=now()))

    def get_or_create_setting(self, key, make_value):
        with self.engine.connect() as conn:
            row = conn.execute(select(settings.c.value).where(settings.c.key == key)).first()
        if row:
            return row.value
        try:
            with self.engine.begin() as conn:
                conn.execute(insert(settings).values(key=key, value=make_value()))
        except IntegrityError:
            pass  # another server created it first; read theirs below
        with self.engine.connect() as conn:
            return conn.execute(select(settings.c.value).where(settings.c.key == key)).first().value
