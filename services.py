import time
from collections import namedtuple

from werkzeug.security import check_password_hash, generate_password_hash

from crypto import VaultCipher
from models import PasswordEntry, User

# A small read-only view of an entry for the screen. It never contains the password.
EntrySummary = namedtuple("EntrySummary", "id application username")


class ValidationError(Exception):
    """The user typed something that is not allowed (empty field, short password...)."""


class AuthError(Exception):
    """Wrong username or password."""


class LoginThrottle:
    """Slows down password guessing: after a few wrong tries, that username is locked for a short time."""

    def __init__(self, max_attempts=5, lock_seconds=30, clock=time.monotonic):
        self.max_attempts = max_attempts
        self.lock_seconds = lock_seconds
        self.clock = clock                # can be replaced in tests so they do not have to wait
        self._failures = {}               # username -> number of wrong tries in a row
        self._locked_until = {}           # username -> time when the lock ends

    @staticmethod
    def _key(username):
        return username.strip().lower()   # "Dev" and "dev" count as the same person

    def check(self, username):
        """Raises AuthError if this username is currently locked."""
        key = self._key(username)
        remaining = self._locked_until.get(key, 0) - self.clock()
        if remaining > 0:
            raise AuthError(f"Too many wrong attempts. Try again in {int(remaining) + 1} seconds.")

    def record_failure(self, username):
        key = self._key(username)
        self._failures[key] = self._failures.get(key, 0) + 1
        if self._failures[key] >= self.max_attempts:
            self._locked_until[key] = self.clock() + self.lock_seconds
            self._failures[key] = 0

    def record_success(self, username):
        key = self._key(username)
        self._failures.pop(key, None)
        self._locked_until.pop(key, None)


class VaultService:
    """Everything a logged-in user can do with their vault."""

    def __init__(self, database, user_id: int, username: str, cipher: VaultCipher):
        self.database = database
        self.user_id = user_id
        self.username = username
        self._cipher = cipher

    def list_entries(self, filter_text: str = ""):
        filter_text = filter_text.lower()
        with self.database.new_session() as session:
            rows = session.query(PasswordEntry).filter_by(user_id=self.user_id).order_by(PasswordEntry.application).all()
            return [
                EntrySummary(row.id, row.application, row.username)
                for row in rows
                if filter_text in row.application.lower() or filter_text in row.username.lower()
            ]

    def add_entry(self, application: str, username: str, password: str, notes: str = ""):
        application = application.strip()
        if not application or not password:
            raise ValidationError("Application and password are required.")

        entry = PasswordEntry(
            user_id=self.user_id,
            application=application,
            username=username.strip(),
            encrypted_password=self._cipher.encrypt(password),
            encrypted_notes=self._cipher.encrypt(notes) if notes.strip() else None,
        )
        with self.database.new_session() as session:
            session.add(entry)
            session.commit()

    def reveal_password(self, entry_id: int) -> str:
        """Returns the decrypted password. Raises DecryptionError if it cannot be read."""
        with self.database.new_session() as session:
            entry = session.query(PasswordEntry).filter_by(id=entry_id, user_id=self.user_id).first()
            if entry is None:
                raise LookupError("Entry not found.")
            return self._cipher.decrypt(entry.encrypted_password)

    def delete_entry(self, entry_id: int):
        with self.database.new_session() as session:
            entry = session.query(PasswordEntry).filter_by(id=entry_id, user_id=self.user_id).first()
            if entry is not None:
                session.delete(entry)
                session.commit()


class AuthService:
    """Registers users and logs them in."""

    MIN_MASTER_LENGTH = 12

    def __init__(self, database, throttle=None):
        self.database = database
        self.throttle = throttle or LoginThrottle()

    def register(self, username: str, master_password: str):
        username = username.strip()
        if not username or not master_password:
            raise ValidationError("Fields cannot be empty.")
        if len(master_password) < self.MIN_MASTER_LENGTH:
            raise ValidationError(f"The master password must be at least {self.MIN_MASTER_LENGTH} characters long.")

        with self.database.new_session() as session:
            if session.query(User).filter_by(username=username).first():
                raise ValidationError("That username is already taken.")
            user = User(
                username=username,
                password_hash=generate_password_hash(master_password, method="scrypt"),
                salt=VaultCipher.new_salt(),
            )
            session.add(user)
            session.commit()

    def login(self, username: str, master_password: str) -> VaultService:
        self.throttle.check(username)
        with self.database.new_session() as session:
            user = session.query(User).filter_by(username=username.strip()).first()
            # Same error for "no such user" and "wrong password" so attackers learn nothing.
            if user is None or not check_password_hash(user.password_hash, master_password):
                self.throttle.record_failure(username)
                raise AuthError("Invalid username or password.")
            self.throttle.record_success(username)
            cipher = VaultCipher.from_master_password(master_password, user.salt)
            return VaultService(self.database, user.id, user.username, cipher)

    def change_master_password(self, username: str, old_password: str, new_password: str):
        """Changes the master password and re-encrypts every entry with the new key.

        Everything happens in one database transaction: either all entries are re-encrypted
        and the new password is saved, or nothing changes at all.
        """
        if len(new_password) < self.MIN_MASTER_LENGTH:
            raise ValidationError(f"The new master password must be at least {self.MIN_MASTER_LENGTH} characters long.")
        if new_password == old_password:
            raise ValidationError("The new master password must be different from the current one.")

        self.throttle.check(username)
        with self.database.new_session() as session:
            user = session.query(User).filter_by(username=username.strip()).first()
            if user is None or not check_password_hash(user.password_hash, old_password):
                self.throttle.record_failure(username)
                raise AuthError("The current master password is wrong.")
            self.throttle.record_success(username)

            old_cipher = VaultCipher.from_master_password(old_password, user.salt)
            new_salt = VaultCipher.new_salt()
            new_cipher = VaultCipher.from_master_password(new_password, new_salt)

            for entry in session.query(PasswordEntry).filter_by(user_id=user.id).all():
                # decrypt() raises DecryptionError if an entry is damaged; then we leave before the commit.
                entry.encrypted_password = new_cipher.encrypt(old_cipher.decrypt(entry.encrypted_password))
                if entry.encrypted_notes:
                    entry.encrypted_notes = new_cipher.encrypt(old_cipher.decrypt(entry.encrypted_notes))

            user.salt = new_salt
            user.password_hash = generate_password_hash(new_password, method="scrypt")
            session.commit()
