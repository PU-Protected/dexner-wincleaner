"""
Dexner BotForge - Update Window
Okno s progress barom pri aktualizácii.
"""

import customtkinter as ctk
import threading
from tkinter import messagebox
from updater import Updater
from i18n import t


ACCENT = "#00d4ff"
ACCENT_HOVER = "#00a8cc"
BG_DARK = "#0a0e1a"
BG_CARD = "#1a2036"
TEXT_MAIN = "#e6f1ff"
TEXT_DIM = "#7a8ba8"
SUCCESS_GREEN = "#2ed573"


class UpdateWindow(ctk.CTkToplevel):
    """Okno s informáciou o novej verzii a progress barom."""

    def __init__(self, parent, updater: Updater):
        super().__init__(parent)
        self.updater = updater

        self.title(f"{t('uw_title')} — Dexner Ultimate Tool")
        self.geometry("500x700")
        self.resizable(False, False)
        self.configure(fg_color=BG_DARK)

        # Vždy navrchu + modal
        self.transient(parent)
        self.grab_set()
        self.attributes("-topmost", True)

        # Vycentrovať
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - 275
        y = (self.winfo_screenheight() // 2) - 350
        self.geometry(f"500x700+{x}+{y}")

        self.build_ui()

    def build_ui(self):
        # Logo
        ctk.CTkLabel(self, text="⚡", font=("Segoe UI", 40),
                     text_color=ACCENT).pack(pady=(30, 0))
        ctk.CTkLabel(self, text="DEXNER", font=("Segoe UI", 22, "bold"),
                     text_color=ACCENT).pack()
        ctk.CTkLabel(self, text=t("uw_new_available"), font=("Segoe UI", 13),
                     text_color=TEXT_DIM).pack(pady=(5, 20))

        # Karta s informáciami
        card = ctk.CTkFrame(self, fg_color=BG_CARD, corner_radius=12)
        card.pack(fill="x", padx=30, pady=10)

        # Verzie
        versions_frame = ctk.CTkFrame(card, fg_color="transparent")
        versions_frame.pack(fill="x", padx=20, pady=(20, 10))

        ctk.CTkLabel(versions_frame, text=t("uw_current"), font=("Segoe UI", 12),
                     text_color=TEXT_DIM).pack(side="left")
        ctk.CTkLabel(versions_frame, text=self.updater.get_current_version(),
                     font=("Consolas", 14, "bold"),
                     text_color=TEXT_MAIN).pack(side="left", padx=(5, 30))

        ctk.CTkLabel(versions_frame, text=f"→  {t('uw_new')}", font=("Segoe UI", 12),
                     text_color=TEXT_DIM).pack(side="left")
        ctk.CTkLabel(versions_frame, text=self.updater.get_latest_version(),
                     font=("Consolas", 14, "bold"),
                     text_color=SUCCESS_GREEN).pack(side="left", padx=5)

        # Release notes
        ctk.CTkLabel(card, text=t("uw_whats_new"), font=("Segoe UI", 11, "bold"),
                     text_color=TEXT_MAIN, anchor="w").pack(fill="x", padx=20, pady=(10, 3))

        notes_box = ctk.CTkTextbox(card, height=200, fg_color=BG_DARK,
                                    text_color=TEXT_MAIN, font=("Segoe UI", 10),
                                    wrap="word")
        notes_box.pack(fill="x", padx=20, pady=(0, 15))
        notes_box.insert("1.0", self.updater.get_release_notes())
        notes_box.configure(state="disabled")

        # Progress bar (skrytý na začiatok)
        self.progress_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.progress_frame.pack(fill="x", padx=30, pady=(15, 10))

        self.progress_label = ctk.CTkLabel(self.progress_frame, text="",
                                            font=("Segoe UI", 11),
                                            text_color=TEXT_DIM)
        self.progress_label.pack(anchor="w")

        self.progress_bar = ctk.CTkProgressBar(self.progress_frame,
                                                progress_color=ACCENT,
                                                fg_color=BG_CARD, height=15)
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", pady=5)

        # Skry progress na začiatok
        self.progress_frame.pack_forget()

        # Tlačidlá
        self.buttons = ctk.CTkFrame(self, fg_color="transparent")
        self.buttons.pack(fill="x", padx=30, pady=(20, 30))

        self.update_btn = ctk.CTkButton(self.buttons, text=f"⬇️  {t('uw_update_now')}",
                                         height=45, font=("Segoe UI", 13, "bold"),
                                         fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                         text_color=BG_DARK,
                                         command=self.start_update)
        self.update_btn.pack(side="left", fill="x", expand=True, padx=(0, 5))

        self.later_btn = ctk.CTkButton(self.buttons, text=t("uw_later"),
                                        height=45, font=("Segoe UI", 12),
                                        fg_color=BG_CARD, hover_color=BG_DARK,
                                        text_color=TEXT_DIM,
                                        command=self.destroy)
        self.later_btn.pack(side="right", padx=(5, 0))

    # ---------- UPDATE PROCES ----------
    def start_update(self):
        self.update_btn.configure(state="disabled", text=f"⏳  {t('uw_downloading_btn')}")
        self.later_btn.configure(state="disabled")

        self.progress_frame.pack(fill="x", padx=30, pady=(10, 5))
        self.progress_label.configure(text=t("uw_preparing"))

        threading.Thread(target=self.do_download, daemon=True).start()

    def do_download(self):
        def progress(percent):
            self.after(0, lambda: self.update_progress(percent))

        try:
            path = self.updater.download_update(progress_callback=progress)
            self.after(0, lambda: self.install(path))
        except Exception as e:
            self.after(0, lambda err=str(e): messagebox.showerror(t("msg_error"), t("uw_download_failed", e=err)))
            self.after(0, lambda: self.update_btn.configure(state="normal",
                                                              text=f"⬇️  {t('uw_update_now')}"))

    def update_progress(self, percent):
        self.progress_bar.set(percent / 100)
        self.progress_label.configure(text=t("uw_progress", percent=percent))

    def install(self, path):
        self.progress_label.configure(text="✅ " + t("uw_done"),
                                       text_color=SUCCESS_GREEN)
        self.update()
        # Malá pauza, nech user vidí 100%
        self.after(1500, lambda: self.updater.apply_update(path))