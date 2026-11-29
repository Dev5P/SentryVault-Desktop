import sys
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk
from sqlalchemy.exc import SQLAlchemyError

from autolock import AutoLock
from config import Config
from gui.auth import LoginFrame, RegisterFrame
from gui.dashboard import DashboardFrame
from ml_engine import PasswordStrengthAI, PasswordSuggester
from models import Database
from services import AuthService

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class PasswordManagerApp(ctk.CTk):
    def __init__(self, database):
        super().__init__()
        self.title("SentryVault Desktop")
        self.geometry("900x600")

        # Created once and shared by every screen.
        self.auth = AuthService(database)
        self.ai = PasswordStrengthAI()
        self.suggester = PasswordSuggester(self.ai)

        self.container = ctk.CTkFrame(self)
        self.container.pack(fill="both", expand=True)

        # Locks the vault after a few idle minutes. Any key press or mouse movement restarts the countdown.
        self.autolock = AutoLock(self, Config.auto_lock_minutes(), self.lock)
        for event_name in ("<Any-KeyPress>", "<Any-ButtonPress>", "<Motion>"):
            self.bind_all(event_name, self.autolock.reset, add="+")

        self.show_login()

    def show_login(self, notice=""):
        self.autolock.stop()
        self.clear_container()
        LoginFrame(self.container, self.auth, self.on_login_success, self.show_register,
                   notice=notice).pack(fill="both", expand=True)

    def lock(self):
        minutes = Config.auto_lock_minutes()
        self.show_login(notice=f"Vault locked after {minutes:g} minutes of inactivity.")

    def show_register(self):
        self.clear_container()
        RegisterFrame(self.container, self.auth, self.show_login).pack(fill="both", expand=True)

    def on_login_success(self, vault):
        self.clear_container()
        DashboardFrame(self.container, self.auth, vault, self.ai, self.suggester,
                       self.show_login).pack(fill="both", expand=True)
        self.autolock.start()

    def clear_container(self):
        # Close any open dialogs too, so nothing from the old session stays on screen.
        for child in self.winfo_children():
            if isinstance(child, ctk.CTkToplevel):
                child.destroy()
        for widget in self.container.winfo_children():
            widget.destroy()


def connect_to_database():
    database = Database()
    try:
        database.create_tables()
    except SQLAlchemyError as error:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Database error",
            "Could not connect to the database.\nCheck that MySQL is running and your .env settings are correct.\n\n"
            f"{error.__class__.__name__}",
        )
        sys.exit(1)
    return database


if __name__ == "__main__":
    PasswordManagerApp(connect_to_database()).mainloop()
