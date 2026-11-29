import os

from dotenv import load_dotenv
from sqlalchemy.engine import URL

load_dotenv()


class Config:
    """Reads settings from environment variables (or a .env file). No secrets live in the code."""

    @classmethod
    def auto_lock_minutes(cls):
        # The vault locks itself after this many idle minutes. 0 turns the feature off.
        try:
            return max(0.0, float(os.environ.get("AUTO_LOCK_MINUTES", "5")))
        except ValueError:
            return 5.0

    @classmethod
    def database_url(cls):
        # Set DATABASE_URL to use any database, e.g. sqlite:///vault.db for a quick local test.
        explicit_url = os.environ.get("DATABASE_URL")
        if explicit_url:
            return explicit_url

        # Otherwise build a MySQL URL from the DB_* settings.
        # URL.create handles special characters in the password for us.
        return URL.create(
            "mysql+pymysql",
            username=os.environ.get("DB_USER", "root"),
            password=os.environ.get("DB_PASSWORD", ""),
            host=os.environ.get("DB_HOST", "localhost"),
            database=os.environ.get("DB_NAME", "password_manager_db"),
        )
