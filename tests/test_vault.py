"""Run from the project folder with:  python -m unittest discover -s tests -t ."""

import os
import sqlite3
import tempfile
import unittest

from sqlalchemy import text

from autolock import AutoLock
from crypto import DecryptionError, VaultCipher
from ml_engine import PasswordStrengthAI, PasswordSuggester
from models import Database, PasswordEntry
from services import AuthError, AuthService, LoginThrottle, ValidationError

MASTER = "correct-master-pass-1"


class CryptoTests(unittest.TestCase):
    def test_round_trip(self):
        cipher = VaultCipher.from_master_password(MASTER, VaultCipher.new_salt())
        self.assertEqual(cipher.decrypt(cipher.encrypt("hunter2")), "hunter2")

    def test_wrong_master_password_cannot_decrypt(self):
        salt = VaultCipher.new_salt()
        token = VaultCipher.from_master_password(MASTER, salt).encrypt("secret")
        with self.assertRaises(DecryptionError):
            VaultCipher.from_master_password("some-other-password", salt).decrypt(token)

    def test_same_password_different_salt_gives_different_key(self):
        token = VaultCipher.from_master_password(MASTER, VaultCipher.new_salt()).encrypt("secret")
        with self.assertRaises(DecryptionError):
            VaultCipher.from_master_password(MASTER, VaultCipher.new_salt()).decrypt(token)


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.folder.name, "test.db")
        self.database = Database("sqlite:///" + self.db_path)
        self.database.create_tables()
        self.auth = AuthService(self.database)

    def tearDown(self):
        self.database.engine.dispose()
        self.folder.cleanup()

    def test_register_and_login(self):
        self.auth.register("dev", MASTER)
        self.assertEqual(self.auth.login("dev", MASTER).username, "dev")

    def test_short_master_password_rejected(self):
        with self.assertRaises(ValidationError):
            self.auth.register("dev", "short")

    def test_duplicate_username_rejected(self):
        self.auth.register("dev", MASTER)
        with self.assertRaises(ValidationError):
            self.auth.register("dev", MASTER)

    def test_wrong_password_and_unknown_user_give_same_error(self):
        self.auth.register("dev", MASTER)
        for username, password in [("dev", "wrong-wrong-wrong"), ("nobody", MASTER)]:
            with self.assertRaises(AuthError) as caught:
                self.auth.login(username, password)
            self.assertEqual(str(caught.exception), "Invalid username or password.")

    def test_add_list_reveal_delete(self):
        self.auth.register("dev", MASTER)
        vault = self.auth.login("dev", MASTER)
        vault.add_entry("GitHub", "dev@example.com", "p@ss-Word-123", "recovery codes here")

        entries = vault.list_entries()
        self.assertEqual([(e.application, e.username) for e in entries], [("GitHub", "dev@example.com")])
        self.assertEqual(vault.reveal_password(entries[0].id), "p@ss-Word-123")
        self.assertEqual(len(vault.list_entries("git")), 1)
        self.assertEqual(len(vault.list_entries("nothing")), 0)

        vault.delete_entry(entries[0].id)
        self.assertEqual(vault.list_entries(), [])

    def test_passwords_and_notes_are_not_stored_in_plain_text(self):
        self.auth.register("dev", MASTER)
        vault = self.auth.login("dev", MASTER)
        vault.add_entry("Bank", "dev", "PLAINTEXT-PASSWORD", "PLAINTEXT-NOTE")

        raw = sqlite3.connect(self.db_path)
        stored = b"".join(bytes(value) for row in raw.execute(
            "SELECT encrypted_password, encrypted_notes FROM password_entry") for value in row)
        raw.close()
        self.assertNotIn(b"PLAINTEXT-PASSWORD", stored)
        self.assertNotIn(b"PLAINTEXT-NOTE", stored)

    def test_entries_survive_a_restart(self):
        # This is the bug the old version had: the key changed on every launch.
        self.auth.register("dev", MASTER)
        self.auth.login("dev", MASTER).add_entry("Site", "dev", "my-password")

        restarted_database = Database("sqlite:///" + self.db_path)
        vault = AuthService(restarted_database).login("dev", MASTER)
        self.assertEqual(vault.reveal_password(vault.list_entries()[0].id), "my-password")
        restarted_database.engine.dispose()

    def test_users_cannot_see_each_others_entries(self):
        self.auth.register("alice", MASTER)
        self.auth.register("bob", MASTER)
        alice = self.auth.login("alice", MASTER)
        bob = self.auth.login("bob", MASTER)
        alice.add_entry("Site", "alice", "alice-secret")

        self.assertEqual(bob.list_entries(), [])
        alice_entry_id = alice.list_entries()[0].id
        with self.assertRaises(LookupError):
            bob.reveal_password(alice_entry_id)

    def test_empty_application_or_password_rejected(self):
        self.auth.register("dev", MASTER)
        vault = self.auth.login("dev", MASTER)
        with self.assertRaises(ValidationError):
            vault.add_entry("", "dev", "pw")
        with self.assertRaises(ValidationError):
            vault.add_entry("Site", "dev", "")


class FakeClock:
    """A clock the test can move forward by hand."""

    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class ThrottleTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.database = Database("sqlite:///" + os.path.join(self.folder.name, "t.db"))
        self.database.create_tables()
        self.clock = FakeClock()
        self.auth = AuthService(self.database, LoginThrottle(max_attempts=3, lock_seconds=30, clock=self.clock))
        self.auth.register("dev", MASTER)

    def tearDown(self):
        self.database.engine.dispose()
        self.folder.cleanup()

    def fail_times(self, count, username="dev"):
        for _ in range(count):
            with self.assertRaises(AuthError):
                self.auth.login(username, "wrong-password-123")

    def test_account_locks_after_too_many_wrong_tries_even_for_the_right_password(self):
        self.fail_times(3)
        with self.assertRaises(AuthError) as caught:
            self.auth.login("dev", MASTER)
        self.assertIn("Too many wrong attempts", str(caught.exception))

    def test_lock_ends_after_the_waiting_time(self):
        self.fail_times(3)
        self.clock.now += 31
        self.assertEqual(self.auth.login("dev", MASTER).username, "dev")

    def test_a_correct_login_resets_the_counter(self):
        self.fail_times(2)
        self.auth.login("dev", MASTER)
        self.fail_times(2)                       # would be the 4th failure without the reset
        self.assertEqual(self.auth.login("dev", MASTER).username, "dev")

    def test_upper_and_lower_case_username_share_the_same_counter(self):
        self.fail_times(2, "dev")
        self.fail_times(1, "DEV")
        with self.assertRaises(AuthError):
            self.auth.login("dev", MASTER)

    def test_unknown_usernames_are_throttled_too(self):
        self.fail_times(3, "ghost")
        with self.assertRaises(AuthError) as caught:
            self.auth.login("ghost", "anything-at-all-1")
        self.assertIn("Too many wrong attempts", str(caught.exception))


class ChangeMasterPasswordTests(unittest.TestCase):
    NEW = "brand-new-master-pass-9"

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.folder.name, "t.db")
        self.database = Database("sqlite:///" + self.db_path)
        self.database.create_tables()
        self.auth = AuthService(self.database)
        self.auth.register("dev", MASTER)
        vault = self.auth.login("dev", MASTER)
        vault.add_entry("GitHub", "dev", "github-secret", "github notes")
        vault.add_entry("Bank", "dev", "bank-secret")

    def tearDown(self):
        self.database.engine.dispose()
        self.folder.cleanup()

    def read_all(self, vault):
        return {e.application: vault.reveal_password(e.id) for e in vault.list_entries()}

    def read_salt(self):
        with self.database.new_session() as session:
            return session.execute(text("SELECT salt FROM user")).scalar()

    def test_entries_are_readable_with_the_new_password_only(self):
        self.auth.change_master_password("dev", MASTER, self.NEW)

        with self.assertRaises(AuthError):
            self.auth.login("dev", MASTER)
        vault = self.auth.login("dev", self.NEW)
        self.assertEqual(self.read_all(vault), {"GitHub": "github-secret", "Bank": "bank-secret"})

    def test_notes_are_re_encrypted_too(self):
        self.auth.change_master_password("dev", MASTER, self.NEW)
        with self.database.new_session() as session:
            entry = session.query(PasswordEntry).filter_by(application="GitHub").one()
            notes_token = entry.encrypted_notes
        cipher = VaultCipher.from_master_password(self.NEW, self.read_salt())
        self.assertEqual(cipher.decrypt(notes_token), "github notes")

    def test_a_new_salt_is_used(self):
        before = self.read_salt()
        self.auth.change_master_password("dev", MASTER, self.NEW)
        self.assertNotEqual(before, self.read_salt())

    def test_wrong_current_password_changes_nothing(self):
        with self.assertRaises(AuthError):
            self.auth.change_master_password("dev", "not-my-password-1", self.NEW)
        vault = self.auth.login("dev", MASTER)
        self.assertEqual(self.read_all(vault)["Bank"], "bank-secret")

    def test_weak_or_unchanged_new_password_is_refused(self):
        with self.assertRaises(ValidationError):
            self.auth.change_master_password("dev", MASTER, "short")
        with self.assertRaises(ValidationError):
            self.auth.change_master_password("dev", MASTER, MASTER)

    def test_all_or_nothing_when_one_entry_cannot_be_read(self):
        # Damage one entry by encrypting it with a different key.
        other = VaultCipher.from_master_password("some-completely-other-key", VaultCipher.new_salt())
        with self.database.new_session() as session:
            bank = session.query(PasswordEntry).filter_by(application="Bank").one()
            bank.encrypted_password = other.encrypt("bank-secret")
            session.commit()

        with self.assertRaises(DecryptionError):
            self.auth.change_master_password("dev", MASTER, self.NEW)

        # The old password still works and the readable entry was not touched.
        vault = self.auth.login("dev", MASTER)
        entries = {e.application: e.id for e in vault.list_entries()}
        self.assertEqual(vault.reveal_password(entries["GitHub"]), "github-secret")
        with self.assertRaises(AuthError):
            self.auth.login("dev", self.NEW)


class FakeRoot:
    """Stands in for the Tk window: records the timers that AutoLock asks for."""

    def __init__(self):
        self.timers = {}
        self.next_id = 1

    def after(self, ms, callback):
        timer_id = self.next_id
        self.next_id += 1
        self.timers[timer_id] = (ms, callback)
        return timer_id

    def after_cancel(self, timer_id):
        self.timers.pop(timer_id, None)

    def fire_all(self):
        for _, callback in list(self.timers.values()):
            callback()
        self.timers.clear()


class AutoLockTests(unittest.TestCase):
    def setUp(self):
        self.root = FakeRoot()
        self.locked = []
        self.autolock = AutoLock(self.root, 5, lambda: self.locked.append(True))

    def test_timer_uses_the_configured_minutes(self):
        self.autolock.start()
        self.assertEqual([ms for ms, _ in self.root.timers.values()], [5 * 60 * 1000])

    def test_locks_when_the_timer_runs_out(self):
        self.autolock.start()
        self.root.fire_all()
        self.assertEqual(self.locked, [True])

    def test_activity_restarts_the_countdown(self):
        self.autolock.start()
        self.autolock.reset()
        self.autolock.reset()
        self.assertEqual(len(self.root.timers), 1)     # old timers were cancelled, only one is running

    def test_nothing_happens_when_logged_out(self):
        self.autolock.reset()                          # not started yet
        self.assertEqual(self.root.timers, {})
        self.autolock.start()
        self.autolock.stop()
        self.assertEqual(self.root.timers, {})
        self.autolock.reset()
        self.assertEqual(self.root.timers, {})

    def test_zero_minutes_turns_the_feature_off(self):
        off = AutoLock(self.root, 0, lambda: self.locked.append(True))
        off.start()
        self.assertEqual(self.root.timers, {})

    def test_locks_only_once(self):
        self.autolock.start()
        self.root.fire_all()
        self.autolock._expire()
        self.assertEqual(self.locked, [True])


class MachineLearningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.model_path = os.path.join(cls.folder.name, "model.pkl")
        cls.ai = PasswordStrengthAI(cls.model_path)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_weak_passwords_score_low(self):
        for weak in ["123456", "password", "qwerty", "abc", "Summer2024!", "tiger1"]:
            self.assertLess(self.ai.predict(weak), 0.4, weak)

    def test_strong_password_scores_high(self):
        self.assertGreater(self.ai.predict("kP9#vL2$xQ8@mN4!"), 0.7)

    def test_empty_password_scores_zero(self):
        self.assertEqual(self.ai.predict(""), 0.0)

    def test_model_is_saved_and_reloaded(self):
        self.assertTrue(os.path.exists(self.model_path))
        reloaded = PasswordStrengthAI(self.model_path)
        self.assertEqual(reloaded.predict("kP9#vL2$xQ8@mN4!"), self.ai.predict("kP9#vL2$xQ8@mN4!"))

    def test_suggestions_are_strong_and_different(self):
        suggestions = PasswordSuggester(self.ai).suggest("Google")
        self.assertEqual(len(suggestions), 3)
        self.assertEqual(len(set(suggestions)), 3)
        for suggestion in suggestions:
            self.assertGreater(self.ai.predict(suggestion), 0.7)
            self.assertGreaterEqual(len(suggestion), 14)


if __name__ == "__main__":
    unittest.main()
