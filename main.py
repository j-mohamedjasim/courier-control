from tkinter import *
import customtkinter as ct
from tkinter import messagebox
import requests

#import files:
from files.account_setup import SetupAccountWindow
from files.forgetPassword import forget_password
from files.mainScreen import main_screen

ct.set_appearance_mode("System")  # Modes: "System" (default), "Dark", "Light"
ct.set_default_color_theme("dark-blue")

def setupAccount(goBack, event=None):

    for widget in root.winfo_children():
        widget.destroy()
    SetupAccountWindow(root, goBack)

def forget_password_link(goBack, event=None):
    for widget in root.winfo_children():
        widget.destroy()
    forget_password(root, goBack)

def main_screen_link(goBack, event=None, email=None, username=None, company=None, name=None, job_title=None, subscription=None):
    for widget in root.winfo_children():
        widget.destroy()
    main_screen(root, goBack, email=email, username=username, company=company, name=name, job_title=job_title, subscription=subscription)

root = ct.CTk()

def show_login_screen():
    for widget in root.winfo_children():
        widget.destroy()

    def loginChecks(event=None):

        passwordError = 0

        login_id = loginId.get().lower().strip()
        password = passwordEntry.get().strip()

        if not login_id or not password:
            if not login_id:
                messagebox.showerror("Error", "Please enter your login.")
                loginId.focus_set()
                return
            if not password:
                messagebox.showerror("Error", "Please enter your password")
                passwordEntry.focus_set()
                return

        response = requests.post(
            "https://courier-control.onrender.com/login",
            json={
                "email": login_id,
                "password": password,
            },
            timeout=60,
        )

        if response.status_code == 404:
            passwordError += 1
            if passwordError == 1:
                messagebox.showerror("Error", "You have entered incorrect password. Please try again.")
                return
            elif passwordError == 2:
                messagebox.showerror("Error", f"You have entered incorrect password {passwordError} times. The account will be locked on the third attempt.")
                return
            elif passwordError > 2:
                requests.post(
                    "https://courier-control.onrender.com/lock-account",
                    json={"login": login_id,},
                    timeout=60,
                )
                messagebox.showerror("Account Locked", f"You have entered incorrect password {passwordError} times. The account is now locked. Please click on forgot password to reset.")
                return

        response.raise_for_status()
        data = response.json()

        if data.get("success") is True:
            emails = data.get("email")
            username = data.get("username")
            company = data.get("company")
            name = data.get("name")
            job_title = data.get("job_title")
            subscription = data.get("subscription")

            passwordError = 0
            root.after(0, lambda: main_screen_link(show_login_screen, event=None, email=emails, username=username, company=company, name=name, job_title=job_title, subscription=subscription))
        elif data.get("success") is False:
            messagebox.showerror("Account Locked", "The account is locked please go to forgot password to reset.")
            return

    root.title("Driver Control")
    root.geometry("600x350")

    loginId = ct.CTkEntry(root, width=200, placeholder_text="Enter Your Login")
    loginId.pack(pady=(40,5))
    loginId.focus_set()

    passwordEntry = ct.CTkEntry(root, width=200, placeholder_text="Password", show="*")
    passwordEntry.pack(pady=5)
    passwordEntry.bind('<Return>', loginChecks)

    loginButton = ct.CTkButton(root, text='LogIn', command= loginChecks)
    loginButton.pack(pady=20)
    

    forgotPassword = ct.CTkLabel(root, text='Forgot Password?', cursor='hand2')
    forgotPassword.pack(pady=(20,0), padx=(20,5))
    forgotPassword.bind("<Button-1>", lambda event: forget_password_link(show_login_screen, event))

    create_account = ct.CTkLabel(root, text="Setup Account", cursor='hand2')
    create_account.pack(pady=(5,5), padx=(20,5))
    create_account.bind("<Button-1>", lambda event: setupAccount(show_login_screen, event))

#show_login_screen()
main_screen(root, "goBack", email="j@jasim.com", username="jasim", company="Onemail", name="Jasim", job_title="Manager", subscription="One Time")

root.mainloop()