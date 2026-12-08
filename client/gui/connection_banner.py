"""
connection_banner.py — thin status bar shown at the top of the chat window.

Hidden by default. Shows:
  • Red   — connection lost / reconnecting
  • Green — just reconnected (auto-hides after 3 seconds)
  • Grey  — informational

Usage:
    banner = ConnectionBanner(root)
    banner.pack(fill="x")          # pack BEFORE main_window
    banner.show_warning("Reconnecting… (1/5)")
    banner.show_success("Reconnected ✓")   # auto-hides after 3s
    banner.show_error("Could not reconnect. Please restart.")
    banner.hide()
"""

import tkinter as tk

BG_WARN    = "#f9e2af"
BG_SUCCESS = "#a6e3a1"
BG_ERROR   = "#f38ba8"
FG_DARK    = "#1e1e2e"


class ConnectionBanner(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=BG_WARN, height=0)
        self._label = tk.Label(self, text="", font=("Segoe UI", 9),
                               bg=BG_WARN, fg=FG_DARK, pady=4)
        self._label.pack()
        self._after_id = None
        self.pack_forget()   # hidden by default

    def show_warning(self, msg: str):
        self._cancel()
        self.configure(bg=BG_WARN)
        self._label.configure(text=msg, bg=BG_WARN, fg=FG_DARK)
        self.pack(fill="x")

    def show_success(self, msg: str):
        self._cancel()
        self.configure(bg=BG_SUCCESS)
        self._label.configure(text=msg, bg=BG_SUCCESS, fg=FG_DARK)
        self.pack(fill="x")
        self._after_id = self.after(3000, self.hide)

    def show_error(self, msg: str):
        self._cancel()
        self.configure(bg=BG_ERROR)
        self._label.configure(text=msg, bg=BG_ERROR, fg=FG_DARK)
        self.pack(fill="x")

    def hide(self):
        self._cancel()
        self.pack_forget()

    def _cancel(self):
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
