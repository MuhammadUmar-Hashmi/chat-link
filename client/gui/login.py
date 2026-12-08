"""
login.py — Login / Register screen.
Calls back into client.py via the action callbacks passed at construction.
"""

import tkinter as tk
from tkinter import ttk


class LoginFrame(tk.Frame):
    def __init__(self, master, on_login, on_register):
        super().__init__(master, bg="#1e1e2e")
        self._on_login    = on_login
        self._on_register = on_register
        self._build()

    def _build(self):
        # ── title ────────────────────────────────────────────────────────────
        tk.Label(
            self, text="💬 ChatLink", font=("Segoe UI", 28, "bold"),
            bg="#1e1e2e", fg="#cba6f7"
        ).pack(pady=(50, 4))

        tk.Label(
            self, text="Private Messaging over TCP/IP",
            font=("Segoe UI", 10), bg="#1e1e2e", fg="#6c7086"
        ).pack(pady=(0, 30))

        # ── form card ────────────────────────────────────────────────────────
        card = tk.Frame(self, bg="#313244", padx=30, pady=30)
        card.pack(ipadx=10, ipady=10)

        def label(parent, text):
            tk.Label(
                parent, text=text, font=("Segoe UI", 10),
                bg="#313244", fg="#cdd6f4", anchor="w"
            ).pack(fill="x", pady=(8, 2))

        label(card, "Server IP")
        self._ip_var = tk.StringVar(value="127.0.0.1")
        self._ip_entry = ttk.Entry(card, textvariable=self._ip_var, width=32, font=("Segoe UI", 11))
        self._ip_entry.pack(fill="x")

        label(card, "Username")
        self._user_var = tk.StringVar()
        self._user_entry = ttk.Entry(card, textvariable=self._user_var, width=32, font=("Segoe UI", 11))
        self._user_entry.pack(fill="x")
        self._user_entry.focus_set()

        label(card, "Password")
        self._pass_var = tk.StringVar()
        self._pass_entry = ttk.Entry(
            card, textvariable=self._pass_var, show="•",
            width=32, font=("Segoe UI", 11)
        )
        self._pass_entry.pack(fill="x")
        self._pass_entry.bind("<Return>", lambda _: self._do_login())

        # ── error label ──────────────────────────────────────────────────────
        self._error_var = tk.StringVar()
        self._error_label = tk.Label(
            card, textvariable=self._error_var,
            font=("Segoe UI", 9), bg="#313244", fg="#f38ba8", wraplength=280
        )
        self._error_label.pack(pady=(10, 0))

        # ── buttons ──────────────────────────────────────────────────────────
        btn_frame = tk.Frame(card, bg="#313244")
        btn_frame.pack(fill="x", pady=(14, 0))

        tk.Button(
            btn_frame, text="Log In", font=("Segoe UI", 11, "bold"),
            bg="#cba6f7", fg="#1e1e2e", relief="flat", cursor="hand2",
            padx=20, pady=6, command=self._do_login
        ).pack(side="left", expand=True, fill="x", padx=(0, 6))

        tk.Button(
            btn_frame, text="Register", font=("Segoe UI", 11),
            bg="#45475a", fg="#cdd6f4", relief="flat", cursor="hand2",
            padx=20, pady=6, command=self._do_register
        ).pack(side="left", expand=True, fill="x")

    # ── internal ─────────────────────────────────────────────────────────────

    def _do_login(self):
        self.show_error("")
        self._on_login(
            self._ip_var.get().strip(),
            self._user_var.get().strip(),
            self._pass_var.get(),
        )

    def _do_register(self):
        self.show_error("")
        self._on_register(
            self._ip_var.get().strip(),
            self._user_var.get().strip(),
            self._pass_var.get(),
        )

    def show_error(self, msg: str):
        self._error_var.set(msg)

    def set_ip(self, ip: str):
        self._ip_var.set(ip)
