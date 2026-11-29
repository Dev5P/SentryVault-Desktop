import base64
import os

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt


class DecryptionError(Exception):
    """Raised when stored data cannot be decrypted (wrong key or damaged data)."""


class VaultCipher:
    """Encrypts and decrypts vault data.

    The key is NOT stored anywhere. It is derived from the user's master password
    plus a random per-user salt, so someone who steals the database cannot read the
    saved passwords without knowing the master password.
    """

    SALT_SIZE = 16

    def __init__(self, key: bytes):
        self._fernet = Fernet(key)

    @classmethod
    def new_salt(cls) -> bytes:
        return os.urandom(cls.SALT_SIZE)

    @classmethod
    def from_master_password(cls, master_password: str, salt: bytes) -> "VaultCipher":
        # Scrypt is deliberately slow and memory-hungry, which makes guessing passwords expensive.
        kdf = Scrypt(salt=salt, length=32, n=2 ** 15, r=8, p=1)
        raw_key = kdf.derive(master_password.encode("utf-8"))
        return cls(base64.urlsafe_b64encode(raw_key))

    def encrypt(self, text: str) -> bytes:
        return self._fernet.encrypt(text.encode("utf-8"))

    def decrypt(self, token: bytes) -> str:
        try:
            return self._fernet.decrypt(token).decode("utf-8")
        except InvalidToken:
            raise DecryptionError("Could not decrypt this entry.")
