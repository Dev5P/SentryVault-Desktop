import customtkinter as ctk
import pyperclip
from tkinter import messagebox

from crypto import DecryptionError
from gui.popups import AddPasswordDialog, ChangeMasterPasswordDialog


class DashboardFrame(ctk.CTkFrame):
    CLIPBOARD_CLEAR_MS = 15000  # a copied password is wiped from the clipboard after 15 seconds

    def __init__(self, master, auth_service, vault, ai, suggester, on_logout, **kwargs):
        super().__init__(master, **kwargs)
        self.auth_service = auth_service
        self.vault = vault
        self.ai = ai
        self.suggester = suggester
        self.on_logout = on_logout

        # Header
        header = ctk.CTkFrame(self, height=60)
        header.pack(fill="x", padx=10, pady=10)
        ctk.CTkLabel(header, text=f"Welcome, {vault.username}", font=("Roboto Medium", 20)).pack(side="left", padx=20)
        ctk.CTkButton(header, text="Logout", width=100, command=on_logout, fg_color="gray").pack(side="right", padx=20)
        ctk.CTkButton(header, text="+ Add Password", command=self.open_add_dialog).pack(side="right", padx=20)
        ctk.CTkButton(header, text="Change Master Password", width=170, fg_color="transparent", border_width=1,
                      command=self.open_change_password_dialog).pack(side="right", padx=5)

        # Search
        self.search_entry = ctk.CTkEntry(self, placeholder_text="Search vault...")
        self.search_entry.pack(pady=10, padx=20, fill="x")
        self.search_entry.bind("<KeyRelease>", lambda event: self.load_passwords())

        # Scrollable list of entries
        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)

        self.load_passwords()

    def load_passwords(self):
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
        for entry in self.vault.list_entries(self.search_entry.get()):
            self.create_entry_card(entry)

    def create_entry_card(self, entry):
        card = ctk.CTkFrame(self.scroll_frame)
        card.pack(fill="x", pady=5)

        ctk.CTkLabel(card, text=entry.application, font=("Roboto Medium", 16)).pack(side="left", padx=10)
        ctk.CTkLabel(card, text=entry.username, text_color="gray").pack(side="left", padx=10)

        ctk.CTkButton(card, text="Delete", width=60, fg_color="red",
                      command=lambda: self.delete_entry(entry)).pack(side="right", padx=10, pady=10)
        ctk.CTkButton(card, text="Copy", width=60,
                      command=lambda: self.copy_password(entry)).pack(side="right", padx=5)

    def open_add_dialog(self):
        AddPasswordDialog(self, self.ai, self.suggester, self.save_new_entry)

    def open_change_password_dialog(self):
        # When the change succeeds the dialog logs the user out, so they sign in with the new password.
        ChangeMasterPasswordDialog(self, self.auth_service, self.vault.username, self.on_logout)

    def save_new_entry(self, application, username, password, notes):
        # May raise ValidationError; the dialog shows the message and stays open.
        self.vault.add_entry(application, username, password, notes)
        self.load_passwords()

    def delete_entry(self, entry):
        if messagebox.askyesno("Confirm", f"Delete the password for {entry.application}?"):
            self.vault.delete_entry(entry.id)
            self.load_passwords()

    def copy_password(self, entry):
        try:
            password = self.vault.reveal_password(entry.id)
        except (DecryptionError, LookupError):
            messagebox.showerror("Error", "This password could not be decrypted.")
            return

        pyperclip.copy(password)
        # Use the main window for the timer so it still fires after a logout.
        self.winfo_toplevel().after(self.CLIPBOARD_CLEAR_MS, lambda: self.clear_clipboard(password))
        messagebox.showinfo("Copied", "Password copied. The clipboard will be cleared in 15 seconds.")

    @staticmethod
    def clear_clipboard(copied_password):
        try:
            if pyperclip.paste() == copied_password:  # don't wipe something else the user copied since
                pyperclip.copy("")
        except pyperclip.PyperclipException:
            pass
