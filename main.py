import customtkinter as ctk
from models import init_db
from gui.auth import LoginFrame, RegisterFrame
from gui.dashboard import DashboardFrame

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class PasswordManagerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SentryVault Desktop")
        self.geometry("900x600")
        
        init_db()
        
        self.current_user = None
        self.container = ctk.CTkFrame(self)
        self.container.pack(fill="both", expand=True)
        
        self.show_login()

    def show_login(self):
        self.clear_container()
        LoginFrame(self.container, self.on_login_success, self.show_register).pack(fill="both", expand=True)

    def show_register(self):
        self.clear_container()
        RegisterFrame(self.container, self.show_login).pack(fill="both", expand=True)

    def on_login_success(self, user):
        self.current_user = user
        self.clear_container()
        DashboardFrame(self.container, self.current_user, self.logout).pack(fill="both", expand=True)

    def logout(self):
        self.current_user = None
        self.show_login()

    def clear_container(self):
        for widget in self.container.winfo_children():
            widget.destroy()

if __name__ == "__main__":
    app = PasswordManagerApp()
    app.mainloop()
