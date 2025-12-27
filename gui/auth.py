import customtkinter as ctk
from werkzeug.security import generate_password_hash, check_password_hash
from models import Session, User
from tkinter import messagebox

class LoginFrame(ctk.CTkFrame):
    def __init__(self, master, on_login_success, on_switch_register, **kwargs):
        super().__init__(master, **kwargs)
        self.on_login_success = on_login_success
        self.session = Session()

        self.label = ctk.CTkLabel(self, text="SentryVault Login", font=("Roboto Medium", 24))
        self.label.pack(pady=30)

        self.username = ctk.CTkEntry(self, placeholder_text="Username", width=250)
        self.username.pack(pady=10)

        self.password = ctk.CTkEntry(self, placeholder_text="Master Password", show="*", width=250)
        self.password.pack(pady=10)

        self.btn_login = ctk.CTkButton(self, text="Unlock Vault", command=self.login, width=250)
        self.btn_login.pack(pady=20)
        
        self.btn_reg = ctk.CTkButton(self, text="Create Account", command=on_switch_register, 
                                     fg_color="transparent", border_width=1, width=250)
        self.btn_reg.pack(pady=5)

    def login(self):
        username = self.username.get()
        pwd = self.password.get()
        
        user = self.session.query(User).filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, pwd):
            self.on_login_success(user)
        else:
            messagebox.showerror("Error", "Invalid username or password")

class RegisterFrame(ctk.CTkFrame):
    def __init__(self, master, on_switch_login, **kwargs):
        super().__init__(master, **kwargs)
        self.session = Session()
        self.on_switch_login = on_switch_login

        self.label = ctk.CTkLabel(self, text="Create Vault", font=("Roboto Medium", 24))
        self.label.pack(pady=30)

        self.username = ctk.CTkEntry(self, placeholder_text="Username", width=250)
        self.username.pack(pady=10)

        self.password = ctk.CTkEntry(self, placeholder_text="Master Password", show="*", width=250)
        self.password.pack(pady=10)

        self.btn_reg = ctk.CTkButton(self, text="Register", command=self.register, width=250)
        self.btn_reg.pack(pady=20)
        
        self.btn_back = ctk.CTkButton(self, text="Back to Login", command=on_switch_login, 
                                      fg_color="transparent", border_width=1, width=250)
        self.btn_back.pack(pady=5)

    def register(self):
        username = self.username.get()
        pwd = self.password.get()
        
        if not username or not pwd:
            messagebox.showerror("Error", "Fields cannot be empty")
            return

        if self.session.query(User).filter_by(username=username).first():
            messagebox.showerror("Error", "Username already exists")
            return

        hashed_pw = generate_password_hash(pwd, method='scrypt')
        new_user = User(username=username, password_hash=hashed_pw)
        
        try:
            self.session.add(new_user)
            self.session.commit()
            messagebox.showinfo("Success", "Account created! Please log in.")
            self.on_switch_login()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create account: {e}")
