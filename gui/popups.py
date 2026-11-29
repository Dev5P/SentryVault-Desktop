import customtkinter as ctk
from tkinter import messagebox

from crypto import DecryptionError
from services import AuthError, ValidationError

STRENGTH_COLORS = {"Weak": "red", "Moderate": "orange", "Strong": "green"}


class AddPasswordDialog(ctk.CTkToplevel):
    def __init__(self, parent, ai, suggester, on_save):
        super().__init__(parent)
        self.ai = ai
        self.suggester = suggester
        self.on_save = on_save
        self.title("Add Password")
        self.geometry("400x550")

        self.app_entry = ctk.CTkEntry(self, placeholder_text="Application (e.g. Facebook)")
        self.app_entry.pack(pady=(20, 10), padx=20, fill="x")

        self.user_entry = ctk.CTkEntry(self, placeholder_text="Username")
        self.user_entry.pack(pady=10, padx=20, fill="x")

        # Password row: entry + Suggest button
        pwd_frame = ctk.CTkFrame(self, fg_color="transparent")
        pwd_frame.pack(pady=10, padx=20, fill="x")

        self.pwd_entry = ctk.CTkEntry(pwd_frame, placeholder_text="Password")
        self.pwd_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.pwd_entry.bind("<KeyRelease>", self.check_strength)

        ctk.CTkButton(pwd_frame, text="Suggest", width=80, command=self.suggest).pack(side="right")

        # Strength meter
        self.strength_bar = ctk.CTkProgressBar(self)
        self.strength_bar.pack(pady=5, padx=20, fill="x")
        self.strength_bar.set(0)

        self.strength_lbl = ctk.CTkLabel(self, text="Strength: Unknown")
        self.strength_lbl.pack(pady=(0, 10))

        ctk.CTkLabel(self, text="Notes (optional, stored encrypted)", text_color="gray").pack()
        self.notes_entry = ctk.CTkTextbox(self, height=100)
        self.notes_entry.pack(pady=(0, 10), padx=20, fill="x")

        ctk.CTkButton(self, text="Save Password", command=self.save).pack(pady=20, padx=20, fill="x")

    def check_strength(self, event=None):
        score = self.ai.predict(self.pwd_entry.get())
        label = self.ai.describe(score)
        color = STRENGTH_COLORS[label]
        self.strength_bar.set(score)
        self.strength_bar.configure(progress_color=color)
        self.strength_lbl.configure(text=f"Strength: {label}", text_color=color)

    def suggest(self):
        suggestions = self.suggester.suggest(self.app_entry.get())
        if suggestions:
            self.pwd_entry.delete(0, "end")
            self.pwd_entry.insert(0, suggestions[0])
            self.check_strength()

    def save(self):
        notes = self.notes_entry.get("0.0", "end").strip()
        try:
            self.on_save(self.app_entry.get(), self.user_entry.get(), self.pwd_entry.get(), notes)
        except ValidationError as error:
            messagebox.showerror("Error", str(error), parent=self)
            return
        self.destroy()


class ChangeMasterPasswordDialog(ctk.CTkToplevel):
    """Asks for the current and the new master password, then re-encrypts the whole vault."""

    def __init__(self, parent, auth_service, username, on_done):
        super().__init__(parent)
        self.auth_service = auth_service
        self.username = username
        self.on_done = on_done
        self.title("Change Master Password")
        self.geometry("380x360")

        self.current = ctk.CTkEntry(self, placeholder_text="Current master password", show="*")
        self.current.pack(pady=(25, 10), padx=20, fill="x")

        self.new = ctk.CTkEntry(self, placeholder_text="New master password", show="*")
        self.new.pack(pady=10, padx=20, fill="x")

        self.confirm = ctk.CTkEntry(self, placeholder_text="Repeat the new master password", show="*")
        self.confirm.pack(pady=10, padx=20, fill="x")

        hint = f"At least {auth_service.MIN_MASTER_LENGTH} characters. All your saved passwords\nare re-encrypted. You will be logged out afterwards."
        ctk.CTkLabel(self, text=hint, text_color="gray").pack(pady=10)

        ctk.CTkButton(self, text="Change Password", command=self.change).pack(pady=15, padx=20, fill="x")

    def change(self):
        if self.new.get() != self.confirm.get():
            messagebox.showerror("Error", "The two new passwords do not match.", parent=self)
            return
        try:
            self.auth_service.change_master_password(self.username, self.current.get(), self.new.get())
        except (ValidationError, AuthError) as error:
            messagebox.showerror("Error", str(error), parent=self)
            return
        except DecryptionError:
            messagebox.showerror(
                "Error",
                "Some saved entries could not be read, so nothing was changed.",
                parent=self,
            )
            return
        messagebox.showinfo("Done", "Master password changed. Please log in again.", parent=self)
        self.destroy()
        self.on_done()
