import os
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk
import requests

APP_NAME = "ExampleApp"
VERSION_URL = "https://example.com/version.txt"  # This is the link to the .txt file. It should be in plain text and say only the version number. Ex: "1.1.0"
EXE_URL = "https://example.com/file.exe"    # This is the link where the actual .exe file is hosted. It should have the latest version hosted on it.

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

TARGET_EXE = os.path.join(BASE_DIR, f"{APP_NAME}.exe")
LOCAL_VERSION_FILE = os.path.join(BASE_DIR, "version.txt")


class UpdaterUI(tk.Tk):
    def __init__(self):
        super().__init__()

        # Window Setup
        self.title(f"{APP_NAME} Launcher")
        width, height = 460, 230
        self.geometry(f"{width}x{height}")
        self.resizable(False, False)
        self.configure(bg="#121212")

        # Center window on screen
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f"+{x}+{y}")

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "Blue.Horizontal.TProgressbar",
            troughcolor="#2C2C2C",
            background="#3B82F6",
            bordercolor="#2C2C2C",
            lightcolor="#3B82F6",
            darkcolor="#3B82F6",
            thickness=10,
        )

        # UI 
        self.card = tk.Frame(
            self,
            bg="#1E1E1E",
            highlightbackground="#2E2E2E",
            highlightthickness=1,
        )
        self.card.pack(fill="both", expand=True, padx=16, pady=16)

        self.title_label = tk.Label(
            self.card,
            text=APP_NAME,
            font=("Segoe UI", 18, "bold"),
            bg="#1E1E1E",
            fg="#FFFFFF",
        )
        self.title_label.pack(pady=(20, 2))

        self.version_badge = tk.Label(
            self.card,
            text=f"v{self.get_local_version() or '0.0.0'}",
            font=("Segoe UI", 9, "bold"),
            bg="#1E1E1E",
            fg="#60A5FA",
        )
        self.version_badge.pack(pady=(0, 12))

        self.status_label = tk.Label(
            self.card,
            text="Initializing...",
            font=("Segoe UI", 10),
            bg="#1E1E1E",
            fg="#CCCCCC",
            wraplength=390,
        )
        self.status_label.pack(pady=(0, 12))

        self.progress_bar = ttk.Progressbar(
            self.card,
            style="Blue.Horizontal.TProgressbar",
            orient="horizontal",
            length=370,
            mode="determinate",
            maximum=100,
        )
        self.progress_bar["value"] = 0
        self.progress_bar.pack(pady=(0, 8))

        self.percent_label = tk.Label(
            self.card,
            text="",
            font=("Segoe UI", 9, "bold"),
            bg="#1E1E1E",
            fg="#888888",
        )
        self.percent_label.pack()

        threading.Thread(target=self.run_check, daemon=True).start()

    def update_status(self, status_text=None, percent_text=None, progress=None, version_text=None):
        def _apply():
            if status_text is not None:
                self.status_label.config(text=status_text)
            if percent_text is not None:
                self.percent_label.config(text=percent_text)
            if progress is not None:
                self.progress_bar["value"] = progress * 100
            if version_text is not None:
                self.version_badge.config(text=version_text)

        self.after(0, _apply)

    def get_local_version(self):
        if os.path.exists(LOCAL_VERSION_FILE):
            with open(LOCAL_VERSION_FILE, "r", encoding="utf-8") as f:
                return f.read().strip()
        return None

    def run_check(self):
        time.sleep(0.5)
        is_installed = os.path.exists(TARGET_EXE)

        try:
            self.update_status("Checking for updates...", progress=0.1)
            response = requests.get(VERSION_URL, timeout=5)
            response.raise_for_status()
            latest_version = response.text.strip()
        except Exception:
            if is_installed:
                self.update_status("Offline mode. Launching...", progress=1.0)
                time.sleep(1)
                self.launch_app()
            else:
                self.update_status("Connection failed. Cannot install.", "Check your internet connection.")
            return

        # First Time Installing
        if not is_installed:
            status = f"Thank you for installing {APP_NAME}! Downloading (v{latest_version})..."
            self.update_status(status, version_text=f"v{latest_version}")
            self.download_file(latest_version, status)

        # Already Installed & Needs Updated
        else:
            local_version = self.get_local_version()
            if local_version != latest_version:
                status = f"New version available (v{latest_version}). Updating..."
                self.update_status(status, version_text=f"v{local_version} → v{latest_version}")
                self.download_file(latest_version, status)
            else:
                self.update_status("You're up to date! Launching...", progress=1.0)
                time.sleep(0.8)
                self.launch_app()

    def download_file(self, version_to_save, status_msg):
        temp_exe = TARGET_EXE + ".tmp"

        try:
            with requests.get(EXE_URL, stream=True, timeout=30) as r:
                r.raise_for_status()
                total_size = int(r.headers.get("content-length", 0))
                downloaded = 0

                if total_size == 0:
                    self.after(0, lambda: self.progress_bar.config(mode="indeterminate"))
                    self.after(0, lambda: self.progress_bar.start(12))

                with open(temp_exe, "wb") as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
                            if total_size > 0:
                                pct = downloaded / total_size
                                mb_done = downloaded / (1024 * 1024)
                                mb_total = total_size / (1024 * 1024)
                                self.update_status(
                                    status_msg,
                                    f"{int(pct * 100)}% ({mb_done:.1f} / {mb_total:.1f} MB)",
                                    pct,
                                )
                            else:
                                mb_done = downloaded / (1024 * 1024)
                                self.update_status(status_msg, f"{mb_done:.1f} MB downloaded")

            if total_size == 0:
                self.after(0, self.progress_bar.stop)
                self.after(0, lambda: self.progress_bar.config(mode="determinate"))

            os.replace(temp_exe, TARGET_EXE)

            with open(LOCAL_VERSION_FILE, "w", encoding="utf-8") as f:
                f.write(version_to_save)

            self.update_status("Complete! Starting application...", "100%", 1.0, f"v{version_to_save}")
            time.sleep(0.8)
            self.launch_app()

        except PermissionError:
            self.cleanup_temp(temp_exe)
            self.update_status("Permission denied!", "Close the app or move out of Program Files.")
        except Exception as e:
            self.cleanup_temp(temp_exe)
            self.update_status("Download failed. Please try again.", str(e)[:45])

    def cleanup_temp(self, temp_path):
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass

    def launch_app(self):
        def _launch():
            try:
                subprocess.Popen([TARGET_EXE], cwd=BASE_DIR)
            except Exception as e:
                self.status_label.config(text="Failed to launch application.")
                self.percent_label.config(text=str(e)[:45])
                return
            self.destroy()

        self.after(0, _launch)


if __name__ == "__main__":
    app = UpdaterUI()
    app.mainloop()
