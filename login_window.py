"""
Dexner BotForge - Login & Register Window
"""

import customtkinter as ctk
from tkinter import messagebox
import threading
from auth import FirebaseAuth
from i18n import t

# ---------- FARBY (dexner.xyz štýl) ----------
ACCENT = "#00d4ff"
ACCENT_HOVER = "#00a8cc"
BG_DARK = "#0a0e1a"
BG_CARD = "#1a2036"
BG_INPUT = "#131829"
TEXT_MAIN = "#e6f1ff"
TEXT_DIM = "#7a8ba8"
ERROR_RED = "#ff4757"
SUCCESS_GREEN = "#2ed573"


class LoginWindow(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.auth = FirebaseAuth()
        self.logged_in_user = None  # email prihláseného používateľa

        self.title(f"⚡ Dexner Ultimate Tool — {t('lw_login')}")
        self.geometry("500x650")
        self.resizable(False, False)
        self.configure(fg_color=BG_DARK)

        # Vycentrovať okno
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (500 // 2)
        y = (self.winfo_screenheight() // 2) - (650 // 2)
        self.geometry(f"500x650+{x}+{y}")

        self.build_ui()
        self.try_auto_login()

    # ---------- UI ----------
    def build_ui(self):
        # Logo / title
        logo_frame = ctk.CTkFrame(self, fg_color="transparent")
        logo_frame.pack(pady=(50, 10))

        ctk.CTkLabel(logo_frame, text="⚡", font=("Segoe UI", 48),
                     text_color=ACCENT).pack()
        ctk.CTkLabel(logo_frame, text="DEXNER", font=("Segoe UI", 28, "bold"),
                     text_color=ACCENT).pack()
        ctk.CTkLabel(logo_frame, text="Ultimate Tool", font=("Segoe UI", 16),
                     text_color=TEXT_DIM).pack()

        # Card
        self.card = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=16,
                                  width=420, height=380)
        self.card.pack(pady=30, padx=40, fill="both", expand=False)

        # Title
        self.title_label = ctk.CTkLabel(self.card, text=t("lw_login"),
                                         font=("Segoe UI", 20, "bold"),
                                         text_color=TEXT_MAIN)
        self.title_label.pack(pady=(25, 20))

        # Email
        ctk.CTkLabel(self.card, text=f"📧  {t('lw_email')}", font=("Segoe UI", 12),
                     text_color=TEXT_DIM, anchor="w").pack(fill="x", padx=30, pady=(5, 3))
        self.email_entry = ctk.CTkEntry(self.card, height=40,
                                         placeholder_text=t("lw_email_ph"),
                                         fg_color=BG_INPUT, border_color=ACCENT,
                                         border_width=1, text_color=TEXT_MAIN,
                                         font=("Segoe UI", 13))
        self.email_entry.pack(fill="x", padx=30, pady=(0, 12))

        # Password
        ctk.CTkLabel(self.card, text=f"🔒  {t('lw_password')}", font=("Segoe UI", 12),
                     text_color=TEXT_DIM, anchor="w").pack(fill="x", padx=30, pady=(5, 3))
        self.pass_entry = ctk.CTkEntry(self.card, height=40, show="•",
                                        placeholder_text="••••••••",
                                        fg_color=BG_INPUT, border_color=ACCENT,
                                        border_width=1, text_color=TEXT_MAIN,
                                        font=("Segoe UI", 13))
        self.pass_entry.pack(fill="x", padx=30, pady=(0, 12))
        self.pass_entry.bind("<Return>", lambda e: self.do_login())

        # Zapamätať si ma
        self.remember_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(self.card, text=t("lw_remember"),
                        variable=self.remember_var,
                        fg_color=ACCENT, hover_color=ACCENT_HOVER,
                        text_color=TEXT_DIM, font=("Segoe UI", 11)).pack(anchor="w", padx=30, pady=(0, 5))

        # Hlavné tlačidlo
        self.main_btn = ctk.CTkButton(self.card, text=f"🔓  {t('lw_btn_login')}",
                                       height=45, font=("Segoe UI", 14, "bold"),
                                       fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                       text_color=BG_DARK,
                                       command=self.do_login)
        self.main_btn.pack(fill="x", padx=30, pady=(15, 10))

        # Linky pod tlačidlom
        links = ctk.CTkFrame(self.card, fg_color="transparent")
        links.pack(fill="x", padx=30, pady=(0, 20))

        self.switch_btn = ctk.CTkButton(links, text=t("lw_to_register"),
                                         fg_color="transparent", hover_color=BG_INPUT,
                                         text_color=ACCENT, font=("Segoe UI", 11),
                                         command=self.switch_mode)
        self.switch_btn.pack(side="left")

        self.forgot_btn = ctk.CTkButton(links, text=t("lw_forgot"),
                                         fg_color="transparent", hover_color=BG_INPUT,
                                         text_color=TEXT_DIM, font=("Segoe UI", 11),
                                         command=self.do_forgot)
        self.forgot_btn.pack(side="right")

        # Status label
        self.status_label = ctk.CTkLabel(self, text="", font=("Segoe UI", 12))
        self.status_label.pack(pady=(0, 10))

        # Footer
        ctk.CTkLabel(self, text="dexner.xyz",
                     font=("Segoe UI", 10), text_color=TEXT_DIM).pack(side="bottom", pady=10)

        self.mode = "login"  # alebo "register"

    # ---------- LOGIN / REGISTER ----------
    def do_login(self):
        email = self.email_entry.get().strip()
        password = self.pass_entry.get()

        if not email or not password:
            self.show_status(t("lw_fill_both"), ERROR_RED)
            return

        self.main_btn.configure(state="disabled", text=f"⏳  {t('lw_logging_in')}")
        self.update()

        # Spustiť v samostatnom vlákne (aby appka nezamrzla)
        def run():
            ok, msg = self.auth.login(email, password)
            self.after(0, lambda: self.on_login_result(ok, msg))

        threading.Thread(target=run, daemon=True).start()

    def on_login_result(self, ok, msg):
        self.main_btn.configure(state="normal", text=f"🔓  {t('lw_btn_login')}")

        if ok:
            self.show_status(f"✅ {msg}", SUCCESS_GREEN)
            if self.remember_var.get():
                self.auth.save_session()
            self.logged_in_user = self.auth.email
            self.after(500, self.close_and_proceed)
        else:
            self.show_status(f"❌ {msg}", ERROR_RED)

    def do_register(self):
        email = self.email_entry.get().strip()
        password = self.pass_entry.get()

        if not email or not password:
            self.show_status(t("lw_fill_both"), ERROR_RED)
            return
        if len(password) < 6:
            self.show_status(t("lw_pw_short"), ERROR_RED)
            return

        self.main_btn.configure(state="disabled", text=f"⏳  {t('lw_registering')}")
        self.update()

        def run():
            ok, msg = self.auth.register(email, password)
            self.after(0, lambda: self.on_register_result(ok, msg))

        threading.Thread(target=run, daemon=True).start()

    def on_register_result(self, ok, msg):
        self.main_btn.configure(state="normal", text=f"✍️  {t('lw_btn_register')}")

        if ok:
            self.show_status(f"✅ {msg}", SUCCESS_GREEN)
            self.auth.save_session()
            self.logged_in_user = self.auth.email
            self.after(800, self.close_and_proceed)
        else:
            self.show_status(f"❌ {msg}", ERROR_RED)

    # ---------- FORGOT PASSWORD ----------
    def do_forgot(self):
        email = self.email_entry.get().strip()
        if not email:
            self.show_status(t("lw_enter_email_first"), ERROR_RED)
            return

        self.show_status(f"⏳ {t('lw_sending')}", TEXT_DIM)
        self.update()

        def run():
            ok, msg = self.auth.send_password_reset(email)
            self.after(0, lambda: self.show_status(
                ("✅ " if ok else "❌ ") + msg,
                SUCCESS_GREEN if ok else ERROR_RED
            ))

        threading.Thread(target=run, daemon=True).start()

    # ---------- SWITCH MODE ----------
    def switch_mode(self):
        if self.mode == "login":
            self.mode = "register"
            self.title_label.configure(text=t("lw_register_title"))
            self.main_btn.configure(text=f"✍️  {t('lw_btn_register')}", command=self.do_register)
            self.switch_btn.configure(text=t("lw_to_login"))
            self.forgot_btn.configure(state="disabled")
        else:
            self.mode = "login"
            self.title_label.configure(text=t("lw_login"))
            self.main_btn.configure(text=f"🔓  {t('lw_btn_login')}", command=self.do_login)
            self.switch_btn.configure(text=t("lw_to_register"))
            self.forgot_btn.configure(state="normal")

        self.show_status("", TEXT_DIM)

    # ---------- AUTO LOGIN ----------
    def try_auto_login(self):
        """Skús obnoviť session pri spustení."""
        def run():
            if self.auth.load_session():
                self.after(0, self.on_auto_login)
        threading.Thread(target=run, daemon=True).start()

    def on_auto_login(self):
        self.show_status(f"✅ {t('lw_welcome_back', email=self.auth.email)}", SUCCESS_GREEN)
        self.logged_in_user = self.auth.email
        self.after(800, self.close_and_proceed)

    # ---------- POMOCNÉ ----------
    def show_status(self, text, color=TEXT_DIM):
        self.status_label.configure(text=text, text_color=color)

    def close_and_proceed(self):
        self.destroy()