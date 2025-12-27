import random
import string
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import CountVectorizer
import joblib
import os

class PasswordStrengthAI:
    def __init__(self, model_path='password_model.pkl'):
        self.model_path = model_path
        self.model = None
        self.vectorizer = CountVectorizer(analyzer='char', ngram_range=(1, 3))
        
        # Train on initialization if model doesn't exist
        if not os.path.exists(self.model_path):
            print("Training initial model...")
            self.train()
        else:
             # Ideally load, but for this demo ensuring fresh train is safer or implement load
             self.train()

    def _extract_features(self, passwords):
        # Feature engineering: length, diversity, entropy-like features (simplified)
        data = []
        for p in passwords:
            features = [
                len(p),
                sum(1 for c in p if c.isupper()),
                sum(1 for c in p if c.islower()),
                sum(1 for c in p if c.isdigit()),
                sum(1 for c in p if c in string.punctuation),
            ]
            data.append(features)
        return np.array(data)

    def train(self):
        # Synthetic Data Generation
        # Create weak passwords
        weak = ['123456', 'password', 'qwerty', 'admin', 'welcome', '12345678', 'password123']
        for _ in range(500):
            weak.append(''.join(random.choices(string.ascii_lowercase, k=random.randint(4, 8))))
        
        # Create strong passwords
        strong = []
        for _ in range(500):
            p = ''.join(random.choices(string.ascii_letters + string.digits + string.punctuation, k=random.randint(10, 16)))
            strong.append(p)

        passwords = weak + strong
        labels = [0] * len(weak) + [1] * len(strong)
        
        X = self._extract_features(passwords)
        y = labels
        
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.model.fit(X, y)
        # joblib.dump(self.model, self.model_path) # Optional persistence

    def predict(self, password):
        if not password:
            return 0.0
        X = self._extract_features([password])
        # Return probability of being class 1 (strong)
        strength = self.model.predict_proba(X)[0][1]
        return float(strength)

class PasswordSuggester:
    def __init__(self, ai_engine):
        self.ai = ai_engine
        self.common_words = ["Sky", "Blue", "Apple", "Tiger", "Ocean", "Mountain", "Coffee", "Eagle", "Lion", "Galaxy"]

    def suggest(self, app_name="", username=""):
        # Generate candidates based on context
        candidates = []
        
        base_seeds = []
        if app_name: base_seeds.append(app_name.capitalize())
        if username: base_seeds.append(username.split('@')[0].capitalize())
        base_seeds.extend(random.choices(self.common_words, k=3))
        
        for seed in base_seeds:
            # Pattern 1: Seed + Number + Symbol
            p1 = f"{seed}{random.randint(100,999)}{random.choice('!@#$%^&*')}"
            candidates.append(p1)
            
            # Pattern 2: Symbol + Seed + Year
            p2 = f"{random.choice('!@#$%')}{seed}2025"
            candidates.append(p2)
            
            # Pattern 3: Complexity insertion
            p3_list = list(seed)
            random.shuffle(p3_list)
            p3 = "".join(p3_list) + "".join(random.choices(string.digits+string.punctuation, k=6))
            candidates.append(p3)

        # Also add completely random strong ones
        for _ in range(3):
            candidates.append(''.join(random.choices(string.ascii_letters + string.digits + "!@#$%^&*", k=12)))
            
        # Score candidates
        scored = []
        for c in candidates:
            score = self.ai.predict(c)
            scored.append((score, c))
            
        # Return top 3 strongest
        scored.sort(key=lambda x: x[0], reverse=True)
        return [c for s, c in scored[:3]]

if __name__ == "__main__":
    ai = PasswordStrengthAI()
    print("Test Weak:", ai.predict("12345"))
    print("Test Strong:", ai.predict("Tr0ub4dor&3!"))
    suggester = PasswordSuggester(ai)
    print("Suggestions:", suggester.suggest("Google", "john"))
