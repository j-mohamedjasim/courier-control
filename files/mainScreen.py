import customtkinter as ct
from tkinter import messagebox
import requests
import threading

def main_screen(root, goBack, email=None, username=None, company=None, name=None, job_title=None, subscription=None):

    for widget in root.winfo_children():
        widget.destroy()

    root.title("Main Window")
    root.geometry("900x900")

    