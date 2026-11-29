import customtkinter as ctk
from tkinter import messagebox

from services import AuthError, ValidationError


class LoginFrame(ctk.CTkFrame):
    def __init__(self, master, auth_service, on_login_success, on_switch_register, notice="", **kwargs):
        super().__init__(master, **kwargs)
        self.auth_service = auth_service
        self.on_login_success = on_login_success

        ctk.CTkLabel(self, text="SentryVault Login", font=("Roboto Medium", 24)).pack(pady=(30, 10))
        if notice:
            ctk.CTkLabel(self, text=notice, text_color="orange").pack(pady=(0, 10))

        self.username = ctk.CTkEntry(self, placeholder_text="Username", width=250)
        self.username.pack(pady=10)

        self.password = ctk.CTkEntry(self, placeholder_text="Master Password", show="*", width=250)
        self.password.pack(pady=10)
        self.password.bind("<Return>", lambda event: self.login())

        ctk.CTkButton(self, text="Unlock Vault", command=self.login, width=250).pack(pady=20)
        ctk.CTkButton(self, text="Create Account", command=on_switch_register,
                      fg_color="transparent", border_width=1, width=250).pack(pady=5)

    def login(self):
        try:
            vault = self.auth_service.login(self.username.get(), self.password.get())
        except AuthError as error:
            messagebox.showerror("Error", str(error))
            self.password.delete(0, "end")
            return
        self.on_login_success(vault)


class RegisterFrame(ctk.CTkFrame):
    def __init__(self, master, auth_service, on_switch_login, **kwargs):
        super().__init__(master, **kwargs)
        self.auth_service = auth_service
        self.on_switch_login = on_switch_login

        ctk.CTkLabel(self, text="Create Vault", font=("Roboto Medium", 24)).pack(pady=30)

        self.username = ctk.CTkEntry(self, placeholder_text="Username", width=250)
        self.username.pack(pady=10)

        self.password = ctk.CTkEntry(self, placeholder_text="Master Password", show="*", width=250)
        self.password.pack(pady=10)

        hint = f"At least {auth_service.MIN_MASTER_LENGTH} characters. If you forget it, your saved\npasswords cannot be recovered."
        ctk.CTkLabel(self, text=hint, text_color="gray").pack(pady=5)

        ctk.CTkButton(self, text="Register", command=self.register, width=250).pack(pady=20)
        ctk.CTkButton(self, text="Back to Login", command=on_switch_login,
                      fg_color="transparent", border_width=1, width=250).pack(pady=5)

    def register(self):
        try:
            self.auth_service.register(self.username.get(), self.password.get())
        except ValidationError as error:
            messagebox.showerror("Error", str(error))
            return
        messagebox.showinfo("Success", "Account created! Please log in.")
        self.on_switch_login()
