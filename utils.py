from cryptography.fernet import Fernet
from config import Config
import base64

# Ensure we have a valid key, or generate one for this session (ephemeral if not set)
# In production, this must be persistent.
_key = Config.ENCRYPTION_KEY
if _key == b'CHANGE_ME_TO_A_VALID_FERNET_KEY_OR_GENERATE_NEW_ONE':
    # Auto-generate for the user so it works out of the box for the demo
    print("WARNING: Using an ephemeral encryption key. Data will be unreadable after restart if not saved.")
    _key = Fernet.generate_key()

cipher_suite = Fernet(_key)

def encrypt_password(password: str) -> bytes:
    """Encrypts a plaintext password."""
    return cipher_suite.encrypt(password.encode())

def decrypt_password(encrypted_data: bytes) -> str:
    """Decrypts an encrypted password."""
    try:
        return cipher_suite.decrypt(encrypted_data).decode()
    except Exception as e:
        return "[Error Decrypting]"
