import customtkinter as ctk
from models import Session, PasswordEntry
from utils import encrypt_password, decrypt_password
from gui.popups import AddPasswordDialog
from tkinter import messagebox
import pyperclip

class DashboardFrame(ctk.CTkFrame):
    def __init__(self, master, current_user, on_logout, **kwargs):
        super().__init__(master, **kwargs)
        self.current_user = current_user
        self.on_logout = on_logout
        self.session = Session()
        
        # Header
        self.header = ctk.CTkFrame(self, height=60)
        self.header.pack(fill="x", padx=10, pady=10)
        
        self.title_lbl = ctk.CTkLabel(self.header, text=f"Welcome, {current_user.username}", font=("Roboto Medium", 20))
        self.title_lbl.pack(side="left", padx=20)
        
        self.btn_logout = ctk.CTkButton(self.header, text="Logout", width=100, command=on_logout, fg_color="gray")
        self.btn_logout.pack(side="right", padx=20)
        
        self.btn_add = ctk.CTkButton(self.header, text="+ Add Password", command=self.open_add_dialog)
        self.btn_add.pack(side="right", padx=20)

        # Search
        self.search_entry = ctk.CTkEntry(self, placeholder_text="Search vault...")
        self.search_entry.pack(pady=10, padx=20, fill="x")
        self.search_entry.bind("<KeyRelease>", self.filter_passwords)

        # Content Area (Scrollable)
        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.load_passwords()

    def load_passwords(self, filter_text=""):
        # Clear existing
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
            
        passwords = self.session.query(PasswordEntry).filter_by(user_id=self.current_user.id).all()
        
        for entry in passwords:
            if filter_text.lower() in entry.application.lower() or filter_text.lower() in entry.username.lower():
                self.create_entry_card(entry)

    def create_entry_card(self, entry):
        card = ctk.CTkFrame(self.scroll_frame)
        card.pack(fill="x", pady=5)
        
        lbl_app = ctk.CTkLabel(card, text=entry.application, font=("Roboto Medium", 16))
        lbl_app.pack(side="left", padx=10)
        
        lbl_user = ctk.CTkLabel(card, text=entry.username, text_color="gray")
        lbl_user.pack(side="left", padx=10)
        
        btn_del = ctk.CTkButton(card, text="Delete", width=60, fg_color="red", command=lambda e=entry: self.delete_entry(e))
        btn_del.pack(side="right", padx=10, pady=10)
        
        btn_copy = ctk.CTkButton(card, text="Copy", width=60, command=lambda e=entry: self.copy_password(e))
        btn_copy.pack(side="right", padx=5)

    def filter_passwords(self, event):
        self.load_passwords(self.search_entry.get())

    def open_add_dialog(self):
        AddPasswordDialog(self, self.save_new_entry)

    def save_new_entry(self, app, username, password, notes):
        encrypted = encrypt_password(password)
        new_entry = PasswordEntry(
            user_id=self.current_user.id,
            application=app,
            username=username,
            encrypted_password=encrypted,
            notes=notes
        )
        self.session.add(new_entry)
        self.session.commit()
        self.load_passwords()

    def delete_entry(self, entry):
        if messagebox.askyesno("Confirm", "Delete this password?"):
            self.session.delete(entry)
            self.session.commit()
            self.load_passwords()

    def copy_password(self, entry):
        decrypted = decrypt_password(entry.encrypted_password)
        pyperclip.copy(decrypted)
        messagebox.showinfo("Copied", "Password copied to clipboard")
