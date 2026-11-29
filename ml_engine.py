import math
import os
import random
import secrets
import string

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier

MODEL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "password_model.pkl")
MODEL_VERSION = 2  # bump this whenever the features or training data change, so old saved models are retrained

COMMON_PASSWORDS = {
    "123456", "12345678", "123456789", "1234567890", "password", "password1", "password123",
    "qwerty", "qwerty123", "qwertyuiop", "abc123", "admin", "admin123", "welcome", "letmein",
    "iloveyou", "monkey", "dragon", "football", "baseball", "master", "login", "princess",
    "sunshine", "shadow", "superman", "000000", "111111", "123123", "654321", "passw0rd",
}

WORDS = [
    "sky", "blue", "apple", "tiger", "ocean", "mountain", "coffee", "eagle", "lion", "galaxy",
    "summer", "winter", "spring", "autumn", "dragon", "monkey", "banana", "cookie", "flower",
    "garden", "happy", "lucky", "love", "star", "moon", "sun", "river", "forest", "stone",
    "queen", "king", "hero", "magic", "music", "pizza", "soccer", "cricket", "school",
    "student", "teacher", "family", "friend", "secret", "angel", "dream", "purple", "orange",
    "green", "silver", "golden", "power", "master", "hunter", "wolf", "bear", "horse", "cat",
    "dog", "fish", "bird", "rock", "fire", "water", "earth", "wind", "storm", "cloud",
]

KEYBOARD_PATTERNS = ["qwertyuiop", "asdfghjkl", "zxcvbnm", "1qaz2wsx", "qazwsxedc"]
SYMBOLS = "!@#$%^&*-_+="
LEET = {"a": "@", "o": "0", "e": "3", "i": "1", "s": "$"}


class PasswordFeatures:
    """Turns a password into a list of numbers the model can learn from."""

    @staticmethod
    def extract(password: str):
        length = len(password)
        upper = sum(c.isupper() for c in password)
        lower = sum(c.islower() for c in password)
        digits = sum(c.isdigit() for c in password)
        symbols = length - upper - lower - digits

        unique_ratio = len(set(password)) / length

        # Shannon entropy: how evenly the characters are spread. Multiplied by length = rough "bits".
        counts = {c: password.count(c) for c in set(password)}
        entropy_per_char = -sum((n / length) * math.log2(n / length) for n in counts.values())

        # What share of the password is made of common dictionary words?
        lowered = password.lower()
        covered = [False] * length
        for word in WORDS:
            start = lowered.find(word)
            while start != -1:
                for i in range(start, start + len(word)):
                    covered[i] = True
                start = lowered.find(word, start + 1)
        word_share = sum(covered) / length

        # Longest run of the same character (aaaa), and how many steps go up by one (abc, 123).
        longest_run = run = 1
        steps_up = 0
        for previous, current in zip(password, password[1:]):
            run = run + 1 if current == previous else 1
            longest_run = max(longest_run, run)
            if ord(current) - ord(previous) == 1:
                steps_up += 1

        classes = sum(count > 0 for count in (upper, lower, digits, symbols))

        return [
            length, upper, lower, digits, symbols, unique_ratio,
            entropy_per_char * length, word_share, longest_run, steps_up / length, classes,
        ]


class TrainingData:
    """Makes example weak and strong passwords. Seeded, so every run produces the same data."""

    def __init__(self, seed=42):
        self.rng = random.Random(seed)

    def _word_password(self):
        word = self.rng.choice(WORDS)
        if self.rng.random() < 0.5:
            word = word.capitalize()
        if self.rng.random() < 0.3:
            word = "".join(LEET.get(c, c) for c in word)
        word += "".join(self.rng.choices(string.digits, k=self.rng.randint(0, 4)))
        if self.rng.random() < 0.4:
            word += self.rng.choice(SYMBOLS)
        return word

    def weak_passwords(self, count=700):
        weak = []
        for common in COMMON_PASSWORDS:
            weak += [common, common.capitalize(), common + "!"]
        for _ in range(count):
            kind = self.rng.randint(0, 5)
            if kind <= 2:
                weak.append(self._word_password())
            elif kind == 3:
                weak.append("".join(self.rng.choices(string.ascii_lowercase, k=self.rng.randint(4, 9))))
            elif kind == 4:
                weak.append("".join(self.rng.choices(string.digits, k=self.rng.randint(4, 10))))
            else:
                if self.rng.random() < 0.5:
                    weak.append(self.rng.choice(string.ascii_lowercase) * self.rng.randint(5, 10))
                else:
                    pattern = self.rng.choice(KEYBOARD_PATTERNS)
                    weak.append(pattern[: self.rng.randint(6, len(pattern))])
        return weak

    def strong_passwords(self, count=900):
        alphabets = [
            string.ascii_letters + string.digits + string.punctuation,
            string.ascii_letters + string.digits,
            string.ascii_lowercase + string.digits + SYMBOLS,
        ]
        return [
            "".join(self.rng.choices(self.rng.choice(alphabets), k=self.rng.randint(12, 24)))
            for _ in range(count)
        ]


class PasswordStrengthAI:
    """A Random Forest that scores a password between 0 (weak) and 1 (strong).

    The model is trained once, saved to disk, and loaded on the next start.
    It is trained on generated examples (not real breach data), so treat the score
    as a helpful hint, not a guarantee.
    """

    def __init__(self, model_path=MODEL_FILE):
        self.model_path = model_path
        self.model = None
        self._load_or_train()

    def _load_or_train(self):
        if os.path.exists(self.model_path):
            try:
                saved = joblib.load(self.model_path)
                if saved.get("version") == MODEL_VERSION:
                    self.model = saved["model"]
                    return
            except Exception:
                pass  # damaged or old file: just train a fresh model below
        self.train()
        self.save()

    def train(self):
        data = TrainingData()
        weak = data.weak_passwords()
        strong = data.strong_passwords()

        features = np.array([PasswordFeatures.extract(p) for p in weak + strong])
        labels = [0] * len(weak) + [1] * len(strong)

        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.model.fit(features, labels)

    def save(self):
        try:
            joblib.dump({"version": MODEL_VERSION, "model": self.model}, self.model_path)
        except OSError:
            pass  # not being able to save only means we retrain next time

    def predict(self, password: str) -> float:
        if not password:
            return 0.0
        if password.lower() in COMMON_PASSWORDS:
            return 0.0  # a known bad password is always weak, whatever the model says
        features = np.array([PasswordFeatures.extract(password)])
        return float(self.model.predict_proba(features)[0][1])

    @staticmethod
    def describe(score: float) -> str:
        if score < 0.4:
            return "Weak"
        if score < 0.7:
            return "Moderate"
        return "Strong"


class PasswordSuggester:
    """Creates strong password suggestions and lets the AI pick the best ones.

    Uses the `secrets` module (made for security) instead of `random`,
    because `random` is predictable and must never be used to make passwords.
    """

    def __init__(self, ai: PasswordStrengthAI):
        self.ai = ai
        self.rng = secrets.SystemRandom()

    def _random_password(self, length=16):
        # Guarantee at least one character of each kind, then fill up and shuffle.
        chars = [
            self.rng.choice(string.ascii_lowercase),
            self.rng.choice(string.ascii_uppercase),
            self.rng.choice(string.digits),
            self.rng.choice(SYMBOLS),
        ]
        alphabet = string.ascii_letters + string.digits + SYMBOLS
        chars += [self.rng.choice(alphabet) for _ in range(length - len(chars))]
        self.rng.shuffle(chars)
        return "".join(chars)

    def _context_password(self, app_name):
        # Easier to recognise: starts with the app name, followed by a long random tail.
        letters = "".join(c for c in app_name if c.isalpha())[:10].capitalize()
        if not letters:
            return None
        return letters + self.rng.choice(SYMBOLS) + self._random_password(12)

    def suggest(self, app_name="", count=3):
        candidates = [self._random_password(self.rng.randint(14, 20)) for _ in range(6)]
        for _ in range(3):
            context = self._context_password(app_name)
            if context:
                candidates.append(context)

        unique = list(dict.fromkeys(candidates))
        unique.sort(key=self.ai.predict, reverse=True)
        return unique[:count]


if __name__ == "__main__":
    ai = PasswordStrengthAI()
    for sample in ["12345", "password", "Summer2024!", "Tr0ub4dor&3", "kP9#vL2$xQ8@mN4!"]:
        print(f"{sample:20} {ai.predict(sample):.2f}  {ai.describe(ai.predict(sample))}")
    print("Suggestions:", PasswordSuggester(ai).suggest("Google"))
