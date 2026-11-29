# SentryVault: AI-enhanced Password Manager

A locally hosted desktop password manager written in Python. Passwords are encrypted before they reach the database, and a small machine-learning model rates how strong a password is and suggests better ones.

## Features
- Create an account with a master password and keep a personal vault
- Passwords **and notes** are stored encrypted (Fernet / AES)
- Live strength meter while you type, powered by a Random Forest model
- "Suggest" button that generates strong passwords and picks the best ones using the model
- Search, copy (the clipboard clears itself after 15 seconds) and delete
- **Auto-lock:** the vault locks itself after 5 idle minutes (change it with `AUTO_LOCK_MINUTES`, or `0` to switch it off)
- **Change master password:** every saved entry is re-encrypted safely, all or nothing
- **Login throttling:** 5 wrong attempts lock that username for 30 seconds
- Works with MySQL, or any SQLAlchemy database such as SQLite

## Tech stack
Python, CustomTkinter (GUI), SQLAlchemy + MySQL (data), `cryptography` (encryption), scikit-learn (ML), Werkzeug (login hashing)

## Project structure
```
main.py          Starts the app and connects the screens
autolock.py      AutoLock: locks the vault after a period without activity
config.py        Reads settings from environment variables / .env
models.py        Database tables (User, PasswordEntry) and the Database class
crypto.py        VaultCipher: derives the key from the master password, encrypts/decrypts
services.py      AuthService (register/login/change password), LoginThrottle, VaultService (add/list/reveal/delete)
ml_engine.py     PasswordStrengthAI (the model) and PasswordSuggester
gui/             The three screens: login/register, dashboard, add-password dialog
tests/           Unit tests
```
The screens only call the services, and the services hold all the rules. That keeps the GUI thin and the logic easy to test.

## Setup
1. Install the dependencies:
   ```
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and fill it in. For a quick start without MySQL, uncomment the `DATABASE_URL=sqlite:///vault.db` line.
3. If you use MySQL, create the database once (the app creates the tables itself):
   ```sql
   CREATE DATABASE password_manager_db CHARACTER SET utf8mb4;
   ```
4. Run it:
   ```
   python main.py
   ```

If you ran an older version of this project: its tables have a different layout, so drop the old `user` and `password_entry` tables first. Passwords saved by the old version could not be read after a restart anyway, because it created a new random key every time it started.

## Tests
```
python -m unittest discover -s tests -t .
```

## How the security works
- **Login:** the master password is hashed with scrypt (Werkzeug). Only the hash is stored.
- **Encryption key:** it is never stored. It is derived from the master password and a random per-user salt using scrypt, which is slow on purpose to make guessing expensive. A stolen database is not enough to read the vault.
- **Separate salts:** the login hash and the encryption key use different salts, so the stored hash does not reveal the key.
- **Generated passwords** use Python's `secrets` module, which is designed for security. The `random` module is predictable and is only used to make the model's training data.
- **Changing the master password** decrypts every entry with the old key and encrypts it with a new key (and a new salt) inside one database transaction. If any entry cannot be read, nothing is changed.
- **Throttling:** after 5 wrong attempts a username is locked for 30 seconds, and unknown usernames are treated the same way. This slows down guessing through the app; the slow scrypt hash is what protects the data if someone copies the database.
- **Auto-lock:** after the idle time the vault logs out, closes open dialogs and drops the encryption key from memory.
- **No secrets in the code:** database settings come from `.env`, which is ignored by git.

## How the strength model works
Each password is turned into 11 numbers (length, character types, how many characters repeat, entropy, how much of it is dictionary words, runs like `aaaa` or `1234`, and so on). A Random Forest trained on generated weak and strong examples turns those into a score from 0 to 1. The trained model is saved to `password_model.pkl`, so it is only trained on the first start. Known bad passwords such as `password123` always score 0.

Limits to be aware of: the model learns from generated examples, not real breach data, so treat the meter as a helpful hint, not a guarantee.

## Known limitations
- Forgetting the master password means the vault cannot be recovered. That is how this design keeps your data safe.
- Throttling and auto-lock live inside the app. Someone who can copy the database file can still try passwords offline, which is why the key derivation is deliberately slow and why the master password should be long.
- A copied password stays on the clipboard for 15 seconds, and clipboard-history tools may keep a copy.
