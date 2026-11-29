from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, LargeBinary, String, create_engine
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

from config import Config

Base = declarative_base()


def utc_now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "user"
    id = Column(Integer, primary_key=True)
    username = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)   # used only to check the login
    salt = Column(LargeBinary(16), nullable=False)        # used to derive the encryption key
    entries = relationship("PasswordEntry", backref="owner", cascade="all, delete-orphan")


class PasswordEntry(Base):
    __tablename__ = "password_entry"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("user.id"), nullable=False)
    application = Column(String(150), nullable=False)
    username = Column(String(150), nullable=False)
    encrypted_password = Column(LargeBinary, nullable=False)
    encrypted_notes = Column(LargeBinary, nullable=True)
    created_at = Column(DateTime, default=utc_now)


class Database:
    """Owns the database connection and hands out sessions."""

    def __init__(self, url=None):
        self.engine = create_engine(url or Config.database_url(), pool_pre_ping=True)
        self._session_factory = sessionmaker(bind=self.engine)

    def create_tables(self):
        Base.metadata.create_all(self.engine)

    def new_session(self):
        return self._session_factory()
