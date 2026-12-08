"""
login.py — Login / Register screen.

If SERVER_IP in config.py is set to a real IP (not 127.0.0.1),
the IP field is hidden — users on other laptops never see or type it.
When running locally for development, the IP field is shown.
"""

import tkinter as tk
from tkinter import ttk


class LoginFrame(tk.Frame):
    def __init__(self, master, on_login, on_register, server_ip: str = "127.0.0.1"):
        super().__init__(master, bg="#1e1e2e")
        self._on_login    = on_login
        self._on_register = on_register
        self._server_ip   = server_ip
        # Show IP field only during local dev (127.0.0.1)
        self._show_ip_field = (server_ip == "127.0.0.1")
        self._build()

    def _build(self):
        # ── title ────────────────────────────────────────────────────────────
        tk.Label(
            self, text="💬 ChatLink",
            font=("Segoe UI", 28, "bold"),
            bg="#1e1e2e", fg="#cba6f7"
        ).pack(pady=(50, 4))

        tk.Label(
            self, text="Private Messaging  •  FAST-NUCES CN Lab",
            font=("Segoe UI", 10),
            bg="#1e1e2e", fg="#6c7086"
        ).pack(pady=(0, 30))

        # ── form card ────────────────────────────────────────────────────────
        card = tk.Frame(self, bg="#313244", padx=36, pady=30)
        card.pack(ipadx=10, ipady=10)

        def lbl(text):
            tk.Label(
                card, text=text,
                font=("Segoe UI", 10),
                bg="#313244", fg="#cdd6f4", anchor="w"
            ).pack(fill="x", pady=(10, 2))

        # Server IP — only shown when running locally
        self._ip_var = tk.StringVar(value=self._server_ip)
        if self._show_ip_field:
            lbl("Server IP")
            ttk.Entry(
                card, textvariable=self._ip_var,
                width=34, font=("Segoe UI", 11)
            ).pack(fill="x")

        # Username
        lbl("Username")
        self._user_var = tk.StringVar()
        user_entry = ttk.Entry(
            card, textvariable=self._user_var,
            width=34, font=("Segoe UI", 11)
        )
        user_entry.pack(fill="x")
        user_entry.focus_set()

        # Password
        lbl("Password")
        self._pass_var = tk.StringVar()
        pass_entry = ttk.Entry(
            card, textvariable=self._pass_var,
            show="•", width=34, font=("Segoe UI", 11)
        )
        pass_entry.pack(fill="x")
        pass_entry.bind("<Return>", lambda _: self._do_login())

        # Status label (errors in red, success in green)
        self._status_var = tk.StringVar()
        self._status_lbl = tk.Label(
            card, textvariable=self._status_var,
            font=("Segoe UI", 9),
            bg="#313244", fg="#f38ba8",
            wraplength=300, justify="center"
        )
        self._status_lbl.pack(pady=(12, 0))

        # ── buttons ──────────────────────────────────────────────────────────
        btn_row = tk.Frame(card, bg="#313244")
        btn_row.pack(fill="x", pady=(14, 0))

        tk.Button(
            btn_row, text="Log In",
            font=("Segoe UI", 11, "bold"),
            bg="#cba6f7", fg="#1e1e2e",
            relief="flat", cursor="hand2",
            padx=20, pady=8,
            command=self._do_login
        ).pack(side="left", expand=True, fill="x", padx=(0, 8))

        tk.Button(
            btn_row, text="Register",
            font=("Segoe UI", 11),
            bg="#45475a", fg="#cdd6f4",
            relief="flat", cursor="hand2",
            padx=20, pady=8,
            command=self._do_register
        ).pack(side="left", expand=True, fill="x")

    # ── actions ──────────────────────────────────────────────────────────────

    def _do_login(self):
        self._status_var.set("")
        self._on_login(
            self._ip_var.get().strip(),
            self._user_var.get().strip(),
            self._pass_var.get(),
        )

    def _do_register(self):
        self._status_var.set("")
        self._on_register(
            self._ip_var.get().strip(),
            self._user_var.get().strip(),
            self._pass_var.get(),
        )

    # ── called by client.py ──────────────────────────────────────────────────

    def show_error(self, msg: str):
        self._status_lbl.config(fg="#f38ba8")   # red
        self._status_var.set(msg)

    def show_success(self, msg: str):
        self._status_lbl.config(fg="#a6e3a1")   # green
        self._status_var.set("✅  " + msg)
