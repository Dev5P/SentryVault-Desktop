import customtkinter as ctk
from ml_engine import PasswordStrengthAI, PasswordSuggester
import threading

class AddPasswordDialog(ctk.CTkToplevel):
    def __init__(self, parent, on_save):
        super().__init__(parent)
        self.on_save = on_save
        self.title("Add Password")
        self.geometry("400x550")
        
        # ML Engine (Lazy Init or shared? Better shared, but init here for simplicity if lightweight)
        # Ideally, main app should pass this in. For now, init weak ref or singleton pattern.
        # We'll just instantiate. It handles its own training check.
        self.ai = PasswordStrengthAI()
        self.suggester = PasswordSuggester(self.ai)
        
        self.grid_columnconfigure(0, weight=1)
        
        self.app_entry = ctk.CTkEntry(self, placeholder_text="Application (e.g. Facebook)")
        self.app_entry.pack(pady=(20, 10), padx=20, fill="x")
        
        self.user_entry = ctk.CTkEntry(self, placeholder_text="Username")
        self.user_entry.pack(pady=10, padx=20, fill="x")
        
        # Password Row
        self.pwd_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.pwd_frame.pack(pady=10, padx=20, fill="x")
        
        self.pwd_entry = ctk.CTkEntry(self.pwd_frame, placeholder_text="Password")
        self.pwd_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.pwd_entry.bind("<KeyRelease>", self.check_strength)
        
        self.btn_suggest = ctk.CTkButton(self.pwd_frame, text="Suggest", width=80, command=self.suggest)
        self.btn_suggest.pack(side="right")
        
        # Strength Meter
        self.strength_bar = ctk.CTkProgressBar(self)
        self.strength_bar.pack(pady=5, padx=20, fill="x")
        self.strength_bar.set(0)
        
        self.strength_lbl = ctk.CTkLabel(self, text="Strength: Unknown")
        self.strength_lbl.pack(pady=(0, 10))
        
        self.notes_entry = ctk.CTkTextbox(self, height=100)
        self.notes_entry.pack(pady=10, padx=20, fill="x")
        self.notes_entry.insert("0.0", "Notes...")

        self.btn_save = ctk.CTkButton(self, text="Save Password", command=self.save)
        self.btn_save.pack(pady=20, padx=20, fill="x")

    def check_strength(self, event=None):
        pwd = self.pwd_entry.get()
        score = self.ai.predict(pwd)
        self.strength_bar.set(score)
        
        if score < 0.4:
            self.strength_bar.configure(progress_color="red")
            self.strength_lbl.configure(text="Strength: Weak", text_color="red")
        elif score < 0.7:
            self.strength_bar.configure(progress_color="orange")
            self.strength_lbl.configure(text="Strength: Moderate", text_color="orange")
        else:
            self.strength_bar.configure(progress_color="green")
            self.strength_lbl.configure(text="Strength: Strong", text_color="green")

    def suggest(self):
        app = self.app_entry.get()
        user = self.user_entry.get()
        if not app: app = "App"
        
        suggestions = self.suggester.suggest(app, user)
        if suggestions:
            self.pwd_entry.delete(0, 'end')
            self.pwd_entry.insert(0, suggestions[0])
            self.check_strength()

    def save(self):
        app = self.app_entry.get()
        user = self.user_entry.get()
        pwd = self.pwd_entry.get()
        notes = self.notes_entry.get("0.0", "end").strip()
        
        if not app or not pwd:
            return
            
        self.on_save(app, user, pwd, notes)
        self.destroy()
