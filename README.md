# 🛡️ SentryVault Desktop

**An AI-Powered, Secure Password Manager for the Modern Desktop.**

### 🚀 Overview
SentryVault is a locally hosted, desktop-grade password manager that goes beyond simple storage. It solves the problem of "password fatigue" by not only securely storing credentials but also actively helping users create stronger security habits. 

Unlike standard password managers, SentryVault features an **embedded Machine Learning engine** that analyzes password strength in real-time and generates context-aware, secure password suggestions (e.g., basing a password on the specific app you are using while maintaining high entropy).

### 🛠️ Tech Stack

**Core:**
*   **Language:** Python 3.10+
*   **GUI Framework:** CustomTkinter (Modern, dark-mode ready UI)

**Data & Security:**
*   **ORM:** SQLAlchemy
*   **Database Driver:** PyMySQL (MySQL)
*   **Encryption:** `cryptography` library (Symmetric encryption for vault items)
*   **Hashing:** `werkzeug` (Secure password hashing for user auth)

**Machine Learning (The "Brain"):**
*   **Engine:** Scikit-learn (RandomForestClassifier)
*   **Data Processing:** NumPy, Pandas
*   **Feature Engineering:** Custom vectorization of password characteristics

---

### ✨ Key Features

*   **🔒 Bank-Grade Encryption:** Utilizes industry-standard symmetric encryption to ensure that even if the database is compromised, the actual credentials remain unreadable.
*   **🧠 AI-Driven Strength Analysis:** Instead of simple regex rules (e.g., "must have 1 number"), SentryVault uses a trained Random Forest model to predict how "guessable" a password is based on a dataset of known weak and strong patterns.
*   **💡 Context-Aware Suggestions:** The "Smart Suggest" feature doesn't just spew random characters; it can generate memorable yet strong passwords seeded with the application name or username, verified against the ML model for strength.
*   **🎨  Modern Dark UX:** Built with CustomTkinter for a sleek, responsive, and OS-native dark mode experience.

---

### 📥 Installation & Usage

**Prerequisites:**
*   Python 3.10 or higher
*   MySQL Server (local or remote)

**Steps:**

1.  **Clone the repository:**
    ```bash
    git clone [https://github.com/yourusername/sentryvault-desktop.git](https://github.com/yourusername/sentryvault-desktop.git)
    cd sentryvault-desktop
    ```

2.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Configure Database:**
    *   Ensure your MySQL server is running.
    *   Update [config.py](cci:7://file:///c:/Dev/PasswordManager/config.py:0:0-0:0) with your database credentials (URI format): `mysql+pymysql://user:password@localhost/db_name`

4.  **Run the Application:**
    ```bash
    python main.py
    ```

---

### 🗺️ Future Roadmap

*   **Cloud Sync:** Implement a secure REST API (Flask/FastAPI) to allow syncing passwords between multiple devices.
*   **Biometric Auth:** Add Windows Hello / TouchID integration for faster unlocking.
*   **Browser Extension:** Build a companion Chrome extension that communicates with the desktop app to auto-fill credentials.
*   **Deep Learning:** Upgrade the Random Forest model to a lightweight LSTM neural network for even better pattern recognition on password checking.
