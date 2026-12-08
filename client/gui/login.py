"""
login.py  —  Login screen and Register screen as two separate views.

LoginScreen  : username + password + Log In button
               has a "No account? Register" link
RegisterScreen: username + password + confirm password + Register button
               has a "Already have one? Log In" link
               Validates password strength live as the user types.

The parent (client.py) passes two callbacks:
    on_login(ip, username, password)
    on_register(ip, username, password)
"""

import tkinter as tk
from tkinter import ttk
import re


# ── colour palette ────────────────────────────────────────────────────────────
BG       = "#1e1e2e"
CARD     = "#313244"
SURFACE  = "#45475a"
ACCENT   = "#cba6f7"
TEXT     = "#cdd6f4"
MUTED    = "#6c7086"
GREEN    = "#a6e3a1"
RED      = "#f38ba8"
YELLOW   = "#f9e2af"


def _label(parent, text, size=10, bold=False, color=TEXT, anchor="w"):
    weight = "bold" if bold else "normal"
    return tk.Label(parent, text=text, font=("Segoe UI", size, weight),
                    bg=CARD, fg=color, anchor=anchor)


def _entry(parent, var, show=None):
    e = tk.Entry(parent, textvariable=var, show=show,
                 font=("Segoe UI", 11), bg=SURFACE, fg=TEXT,
                 relief="flat", bd=0, insertbackground=TEXT,
                 highlightthickness=2, highlightbackground=SURFACE,
                 highlightcolor=ACCENT)
    return e


def _button(parent, text, command, primary=True):
    bg = ACCENT if primary else SURFACE
    fg = "#1e1e2e" if primary else TEXT
    b = tk.Button(parent, text=text, command=command,
                  font=("Segoe UI", 11, "bold" if primary else "normal"),
                  bg=bg, fg=fg, relief="flat", cursor="hand2",
                  padx=20, pady=9, activebackground=bg, activeforeground=fg)
    # Hover effect
    b.bind("<Enter>", lambda _: b.config(bg=_lighten(bg)))
    b.bind("<Leave>", lambda _: b.config(bg=bg))
    return b


def _lighten(hex_color: str) -> str:
    """Return a slightly lighter shade for hover."""
    _map = {
        ACCENT:  "#d9b8ff",
        SURFACE: "#585b70",
    }
    return _map.get(hex_color, hex_color)


# ── password strength helper ──────────────────────────────────────────────────

def _check_strength(pw: str) -> tuple[int, str, str]:
    """
    Returns (score 0-4, label, colour).
    score 0 = empty / too short
    score 1 = weak, 2 = fair, 3 = good, 4 = strong
    """
    if len(pw) == 0:
        return 0, "", MUTED
    if len(pw) < 4:
        return 1, "Too short", RED
    score = 0
    if len(pw) >= 8:            score += 1
    if re.search(r"[A-Z]", pw): score += 1
    if re.search(r"\d", pw):    score += 1
    if re.search(r"[^A-Za-z0-9]", pw): score += 1
    score = max(score, 1)
    labels = {1: ("Weak", RED), 2: ("Fair", YELLOW), 3: ("Good", GREEN), 4: ("Strong", GREEN)}
    lbl, col = labels[score]
    return score, lbl, col


# ═════════════════════════════════════════════════════════════════════════════
#  Base class shared by both screens
# ═════════════════════════════════════════════════════════════════════════════

class _BaseScreen(tk.Frame):
    def __init__(self, master, server_ip: str):
        super().__init__(master, bg=BG)
        self._server_ip = server_ip
        self._show_ip   = (server_ip == "127.0.0.1")
        self._ip_var    = tk.StringVar(value=server_ip)

    def _make_header(self, subtitle: str):
        tk.Label(self, text="💬 ChatLink",
                 font=("Segoe UI", 30, "bold"),
                 bg=BG, fg=ACCENT).pack(pady=(44, 4))
        tk.Label(self, text=subtitle,
                 font=("Segoe UI", 10),
                 bg=BG, fg=MUTED).pack(pady=(0, 28))

    def _make_card(self) -> tk.Frame:
        card = tk.Frame(self, bg=CARD, padx=40, pady=32)
        card.pack(ipadx=10, ipady=4)
        return card

    def _make_ip_field(self, card: tk.Frame):
        if self._show_ip:
            _label(card, "Server IP").pack(fill="x", pady=(0, 2))
            ip_e = _entry(card, self._ip_var)
            ip_e.pack(fill="x", ipady=5, pady=(0, 10))

    def _make_status(self, card: tk.Frame) -> tk.Label:
        var = tk.StringVar()
        lbl = tk.Label(card, textvariable=var,
                       font=("Segoe UI", 9), bg=CARD, fg=RED,
                       wraplength=320, justify="center")
        lbl.pack(pady=(10, 0))
        lbl._var = var   # attach so callers can set it
        return lbl

    def show_error(self, msg: str):
        self._status_lbl.config(fg=RED)
        self._status_lbl._var.set(msg)

    def show_success(self, msg: str):
        self._status_lbl.config(fg=GREEN)
        self._status_lbl._var.set("✅  " + msg)

    def clear_status(self):
        self._status_lbl._var.set("")


# ═════════════════════════════════════════════════════════════════════════════
#  LOGIN screen
# ═════════════════════════════════════════════════════════════════════════════

class LoginScreen(_BaseScreen):
    def __init__(self, master, on_login, on_go_register, server_ip="127.0.0.1"):
        super().__init__(master, server_ip)
        self._on_login       = on_login
        self._on_go_register = on_go_register
        self._build()

    def _build(self):
        self._make_header("Private Messaging  •  FAST-NUCES CN Lab")
        card = self._make_card()
        self._make_ip_field(card)

        # Username
        _label(card, "Username").pack(fill="x", pady=(0, 2))
        self._user_var = tk.StringVar()
        user_e = _entry(card, self._user_var)
        user_e.pack(fill="x", ipady=5, pady=(0, 12))
        user_e.focus_set()

        # Password row (with show/hide toggle)
        _label(card, "Password").pack(fill="x", pady=(0, 2))
        pw_row = tk.Frame(card, bg=CARD)
        pw_row.pack(fill="x", pady=(0, 4))

        self._pass_var  = tk.StringVar()
        self._pass_show = tk.BooleanVar(value=False)
        self._pass_entry = _entry(pw_row, self._pass_var, show="•")
        self._pass_entry.pack(side="left", fill="x", expand=True, ipady=5)
        self._pass_entry.bind("<Return>", lambda _: self._submit())

        eye_btn = tk.Button(pw_row, text="👁", bg=SURFACE, fg=TEXT,
                            relief="flat", cursor="hand2", padx=6,
                            command=self._toggle_pw)
        eye_btn.pack(side="left", padx=(4, 0))

        # Status
        self._status_lbl = self._make_status(card)

        # Login button
        _button(card, "Log In", self._submit, primary=True).pack(
            fill="x", pady=(14, 0))

        # Switch to register
        link_row = tk.Frame(card, bg=CARD)
        link_row.pack(pady=(12, 0))
        tk.Label(link_row, text="No account?", font=("Segoe UI", 9),
                 bg=CARD, fg=MUTED).pack(side="left")
        reg_link = tk.Label(link_row, text=" Create one",
                            font=("Segoe UI", 9, "underline"),
                            bg=CARD, fg=ACCENT, cursor="hand2")
        reg_link.pack(side="left")
        reg_link.bind("<Button-1>", lambda _: self._on_go_register())

    def _toggle_pw(self):
        show = self._pass_show.get()
        self._pass_show.set(not show)
        self._pass_entry.config(show="" if not show else "•")

    def _submit(self):
        self.clear_status()
        u = self._user_var.get().strip()
        p = self._pass_var.get()
        ip = self._ip_var.get().strip()
        if not u:
            self.show_error("Enter your username.")
            return
        if not p:
            self.show_error("Enter your password.")
            return
        self._on_login(ip, u, p)


# ═════════════════════════════════════════════════════════════════════════════
#  REGISTER screen
# ═════════════════════════════════════════════════════════════════════════════

class RegisterScreen(_BaseScreen):
    def __init__(self, master, on_register, on_go_login, server_ip="127.0.0.1"):
        super().__init__(master, server_ip)
        self._on_register = on_register
        self._on_go_login = on_go_login
        self._build()

    def _build(self):
        self._make_header("Create your ChatLink account")
        card = self._make_card()
        self._make_ip_field(card)

        # Username
        _label(card, "Username").pack(fill="x", pady=(0, 2))
        self._user_var = tk.StringVar()
        user_e = _entry(card, self._user_var)
        user_e.pack(fill="x", ipady=5, pady=(0, 2))
        self._user_hint = tk.Label(card, text="3–32 characters, letters and numbers only",
                                   font=("Segoe UI", 8), bg=CARD, fg=MUTED)
        self._user_hint.pack(anchor="w", pady=(0, 10))
        user_e.focus_set()
        user_e.bind("<FocusOut>", lambda _: self._validate_username())

        # Password
        _label(card, "Password").pack(fill="x", pady=(0, 2))
        pw_row = tk.Frame(card, bg=CARD)
        pw_row.pack(fill="x")

        self._pass_var  = tk.StringVar()
        self._pass_show = tk.BooleanVar(value=False)
        self._pass_entry = _entry(pw_row, self._pass_var, show="•")
        self._pass_entry.pack(side="left", fill="x", expand=True, ipady=5)
        tk.Button(pw_row, text="👁", bg=SURFACE, fg=TEXT,
                  relief="flat", cursor="hand2", padx=6,
                  command=self._toggle_pw).pack(side="left", padx=(4, 0))

        # Strength bar
        strength_row = tk.Frame(card, bg=CARD)
        strength_row.pack(fill="x", pady=(4, 10))
        self._strength_bars = []
        for _ in range(4):
            bar = tk.Frame(strength_row, bg=SURFACE, height=4, width=60)
            bar.pack(side="left", padx=2)
            self._strength_bars.append(bar)
        self._strength_lbl = tk.Label(strength_row, text="",
                                      font=("Segoe UI", 8), bg=CARD, fg=MUTED)
        self._strength_lbl.pack(side="left", padx=(8, 0))
        self._pass_var.trace_add("write", lambda *_: self._update_strength())

        # Confirm password
        _label(card, "Confirm Password").pack(fill="x", pady=(0, 2))
        self._conf_var = tk.StringVar()
        conf_e = _entry(card, self._conf_var, show="•")
        conf_e.pack(fill="x", ipady=5, pady=(0, 4))
        self._match_lbl = tk.Label(card, text="",
                                   font=("Segoe UI", 8), bg=CARD, fg=MUTED)
        self._match_lbl.pack(anchor="w", pady=(0, 6))
        self._conf_var.trace_add("write", lambda *_: self._check_match())
        conf_e.bind("<Return>", lambda _: self._submit())

        # Status
        self._status_lbl = self._make_status(card)

        # Register button
        _button(card, "Create Account", self._submit, primary=True).pack(
            fill="x", pady=(14, 0))

        # Switch to login
        link_row = tk.Frame(card, bg=CARD)
        link_row.pack(pady=(12, 0))
        tk.Label(link_row, text="Already have an account?",
                 font=("Segoe UI", 9), bg=CARD, fg=MUTED).pack(side="left")
        login_link = tk.Label(link_row, text=" Log In",
                              font=("Segoe UI", 9, "underline"),
                              bg=CARD, fg=ACCENT, cursor="hand2")
        login_link.pack(side="left")
        login_link.bind("<Button-1>", lambda _: self._on_go_login())

    def _toggle_pw(self):
        show = self._pass_show.get()
        self._pass_show.set(not show)
        self._pass_entry.config(show="" if not show else "•")

    def _update_strength(self):
        pw = self._pass_var.get()
        score, label, color = _check_strength(pw)
        for i, bar in enumerate(self._strength_bars):
            bar.config(bg=color if i < score else SURFACE)
        self._strength_lbl.config(text=label, fg=color)

    def _check_match(self):
        p  = self._pass_var.get()
        c  = self._conf_var.get()
        if not c:
            self._match_lbl.config(text="", fg=MUTED)
            return
        if p == c:
            self._match_lbl.config(text="✓ Passwords match", fg=GREEN)
        else:
            self._match_lbl.config(text="✗ Passwords do not match", fg=RED)

    def _validate_username(self) -> bool:
        u = self._user_var.get().strip()
        if not u:
            self._user_hint.config(text="Username is required.", fg=RED)
            return False
        if len(u) < 3:
            self._user_hint.config(text="At least 3 characters.", fg=RED)
            return False
        if len(u) > 32:
            self._user_hint.config(text="Maximum 32 characters.", fg=RED)
            return False
        if not re.match(r"^[A-Za-z0-9_]+$", u):
            self._user_hint.config(text="Letters, numbers and _ only.", fg=RED)
            return False
        self._user_hint.config(text="✓ Looks good", fg=GREEN)
        return True

    def _submit(self):
        self.clear_status()
        u  = self._user_var.get().strip()
        p  = self._pass_var.get()
        c  = self._conf_var.get()
        ip = self._ip_var.get().strip()

        if not self._validate_username():
            return
        score, _, _ = _check_strength(p)
        if score < 2:
            self.show_error("Password is too weak. Use at least 8 characters.")
            return
        if p != c:
            self.show_error("Passwords do not match.")
            return

        self._on_register(ip, u, p)


# ═════════════════════════════════════════════════════════════════════════════
#  LoginFrame — thin wrapper kept for backwards compat with client.py
#  client.py calls show_error() / show_success() on whatever is on screen
# ═════════════════════════════════════════════════════════════════════════════

class LoginFrame(tk.Frame):
    """
    Hosts either LoginScreen or RegisterScreen and swaps between them.
    client.py only talks to this class.
    """

    def __init__(self, master, on_login, on_register, server_ip="127.0.0.1"):
        super().__init__(master, bg=BG)
        self._on_login    = on_login
        self._on_register = on_register
        self._server_ip   = server_ip
        self._current: _BaseScreen | None = None
        self._show_login_screen()

    def _show_login_screen(self):
        if self._current:
            self._current.destroy()
        self._current = LoginScreen(
            self,
            on_login=self._on_login,
            on_go_register=self._show_register_screen,
            server_ip=self._server_ip,
        )
        self._current.pack(fill="both", expand=True)

    def _show_register_screen(self):
        if self._current:
            self._current.destroy()
        self._current = RegisterScreen(
            self,
            on_register=self._on_register,
            on_go_login=self._show_login_screen,
            server_ip=self._server_ip,
        )
        self._current.pack(fill="both", expand=True)

    # ── called by client.py ──────────────────────────────────────────────────
    def show_error(self, msg: str):
        if self._current:
            self._current.show_error(msg)

    def show_success(self, msg: str):
        if self._current:
            self._current.show_success(msg)

    def set_ip(self, ip: str):
        self._server_ip = ip
