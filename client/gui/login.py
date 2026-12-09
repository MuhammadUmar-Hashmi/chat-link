"""
login.py  —  Login screen and Register screen as two separate views.

Fixes in this version
─────────────────────
1. Register: on success → clear all fields → switch to login screen
             → show "Account created! Please log in." in green on login screen
2. Register form is inside a scrollable canvas so buttons are always
   reachable even when the window is small / not maximised.
3. LoginFrame swaps screens cleanly and can pass a pre-filled success
   message to the login screen after registration.
"""

import tkinter as tk
from tkinter import ttk
import re

# ── palette ───────────────────────────────────────────────────────────────────
BG      = "#1e1e2e"
CARD    = "#313244"
SURFACE = "#45475a"
ACCENT  = "#cba6f7"
TEXT    = "#cdd6f4"
MUTED   = "#6c7086"
GREEN   = "#a6e3a1"
RED     = "#f38ba8"
YELLOW  = "#f9e2af"


# ── small helpers ─────────────────────────────────────────────────────────────

def _lbl(parent, text, size=10, bold=False, color=TEXT, anchor="w"):
    return tk.Label(parent, text=text,
                    font=("Segoe UI", size, "bold" if bold else "normal"),
                    bg=CARD, fg=color, anchor=anchor)


def _entry(parent, var, show=None):
    return tk.Entry(parent, textvariable=var, show=show,
                    font=("Segoe UI", 11), bg=SURFACE, fg=TEXT,
                    relief="flat", bd=0, insertbackground=TEXT,
                    highlightthickness=2,
                    highlightbackground=SURFACE,
                    highlightcolor=ACCENT)


def _btn(parent, text, command, primary=True):
    bg = ACCENT  if primary else SURFACE
    fg = "#1e1e2e" if primary else TEXT
    b  = tk.Button(parent, text=text, command=command,
                   font=("Segoe UI", 11, "bold" if primary else "normal"),
                   bg=bg, fg=fg, relief="flat", cursor="hand2",
                   padx=20, pady=9,
                   activebackground=bg, activeforeground=fg)
    hover = {"#cba6f7": "#d9b8ff", "#45475a": "#585b70"}
    b.bind("<Enter>", lambda _: b.config(bg=hover.get(bg, bg)))
    b.bind("<Leave>", lambda _: b.config(bg=bg))
    return b


def _check_strength(pw: str):
    """Return (score 1-4, label, colour)."""
    if not pw:
        return 0, "", MUTED
    if len(pw) < 4:
        return 1, "Too short", RED
    s = sum([
        len(pw) >= 8,
        bool(re.search(r"[A-Z]", pw)),
        bool(re.search(r"\d",    pw)),
        bool(re.search(r"[^A-Za-z0-9]", pw)),
    ])
    s = max(s, 1)
    return s, *{1: ("Weak", RED), 2: ("Fair", YELLOW),
                3: ("Good", GREEN), 4: ("Strong", GREEN)}[s]


# ── scrollable container ──────────────────────────────────────────────────────

class _ScrollableFrame(tk.Frame):
    """
    A Frame whose content scrolls vertically when the window is too short.
    Usage: add widgets to self.inner instead of self.
    """
    def __init__(self, master, bg=BG):
        super().__init__(master, bg=bg)
        self._canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        self._vsb    = tk.Scrollbar(self, orient="vertical",
                                    command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=self._vsb.set)

        self._canvas.pack(side="left", fill="both", expand=True)
        self._vsb.pack(side="right", fill="y")

        self.inner = tk.Frame(self._canvas, bg=bg)
        self._win  = self._canvas.create_window((0, 0), window=self.inner,
                                                anchor="n")

        self.inner.bind("<Configure>", self._on_inner_configure)
        self._canvas.bind("<Configure>", self._on_canvas_configure)
        self._canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _on_inner_configure(self, _e):
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))
        # Hide scrollbar when content fits
        req_h = self.inner.winfo_reqheight()
        can_h = self._canvas.winfo_height()
        if req_h <= can_h:
            self._vsb.pack_forget()
            self._canvas.configure(yscrollcommand=lambda *a: None)
        else:
            self._vsb.pack(side="right", fill="y")
            self._canvas.configure(yscrollcommand=self._vsb.set)

    def _on_canvas_configure(self, e):
        self._canvas.itemconfig(self._win, width=e.width)
        self._on_inner_configure(None)

    def _on_mousewheel(self, e):
        self._canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")


# ═══════════════════════════════════════════════════════════════════════════════
#  Base screen
# ═══════════════════════════════════════════════════════════════════════════════

class _BaseScreen(tk.Frame):
    def __init__(self, master, server_ip: str, port: int = 5000):
        super().__init__(master, bg=BG)
        self._server_ip  = server_ip
        self._show_ip    = (server_ip == "127.0.0.1")
        self._ip_var     = tk.StringVar(value=server_ip)
        self._port_var   = tk.StringVar(value=str(port))
        self._status_lbl: tk.Label | None = None

    def _make_ip_field(self, card):
        if self._show_ip:
            _lbl(card, "Server IP").pack(fill="x", pady=(0, 2))
            _entry(card, self._ip_var).pack(fill="x", ipady=5, pady=(0, 8))

            _lbl(card, "Port").pack(fill="x", pady=(0, 2))
            _entry(card, self._port_var).pack(fill="x", ipady=5, pady=(0, 12))

    def _make_status(self, card) -> tk.Label:
        var = tk.StringVar()
        lbl = tk.Label(card, textvariable=var,
                       font=("Segoe UI", 9), bg=CARD, fg=RED,
                       wraplength=320, justify="center")
        lbl.pack(pady=(10, 0))
        lbl._var = var
        return lbl

    def show_error(self, msg: str):
        if self._status_lbl:
            self._status_lbl.config(fg=RED)
            self._status_lbl._var.set(msg)

    def show_success(self, msg: str):
        if self._status_lbl:
            self._status_lbl.config(fg=GREEN)
            self._status_lbl._var.set("✅  " + msg)

    def clear_status(self):
        if self._status_lbl:
            self._status_lbl._var.set("")


# ═══════════════════════════════════════════════════════════════════════════════
#  LOGIN screen
# ═══════════════════════════════════════════════════════════════════════════════

class LoginScreen(_BaseScreen):
    def __init__(self, master, on_login, on_go_register,
                 server_ip="127.0.0.1", port=5000, prefill_success=""):
        super().__init__(master, server_ip, port)
        self._on_login        = on_login
        self._on_go_register  = on_go_register
        self._prefill_success = prefill_success
        self._build()

    def _build(self):
        # ── scrollable wrapper ────────────────────────────────────────────────
        scroller = _ScrollableFrame(self, bg=BG)
        scroller.pack(fill="both", expand=True)
        body = scroller.inner

        # ── header ────────────────────────────────────────────────────────────
        tk.Label(body, text="💬 ChatLink",
                 font=("Segoe UI", 30, "bold"),
                 bg=BG, fg=ACCENT).pack(pady=(44, 4))
        tk.Label(body, text="Private Messaging  •  FAST-NUCES CN Lab",
                 font=("Segoe UI", 10), bg=BG, fg=MUTED).pack(pady=(0, 28))

        # ── card ──────────────────────────────────────────────────────────────
        card = tk.Frame(body, bg=CARD, padx=40, pady=32)
        card.pack(ipadx=10, ipady=4, pady=(0, 30))

        self._make_ip_field(card)

        _lbl(card, "Username").pack(fill="x", pady=(0, 2))
        self._user_var = tk.StringVar()
        user_e = _entry(card, self._user_var)
        user_e.pack(fill="x", ipady=5, pady=(0, 14))
        user_e.focus_set()

        _lbl(card, "Password").pack(fill="x", pady=(0, 2))
        pw_row = tk.Frame(card, bg=CARD)
        pw_row.pack(fill="x", pady=(0, 4))
        self._pass_var  = tk.StringVar()
        self._pass_show = tk.BooleanVar(value=False)
        self._pass_e    = _entry(pw_row, self._pass_var, show="•")
        self._pass_e.pack(side="left", fill="x", expand=True, ipady=5)
        self._pass_e.bind("<Return>", lambda _: self._submit())
        tk.Button(pw_row, text="👁", bg=SURFACE, fg=TEXT,
                  relief="flat", cursor="hand2", padx=6,
                  command=self._toggle_pw).pack(side="left", padx=(4, 0))

        # status (shows success message after registration)
        self._status_lbl = self._make_status(card)
        if self._prefill_success:
            self.show_success(self._prefill_success)

        _btn(card, "Log In", self._submit, primary=True).pack(
            fill="x", pady=(14, 0))

        # link to register
        link_row = tk.Frame(card, bg=CARD)
        link_row.pack(pady=(12, 4))
        tk.Label(link_row, text="No account?",
                 font=("Segoe UI", 9), bg=CARD, fg=MUTED).pack(side="left")
        lnk = tk.Label(link_row, text="  Create one",
                       font=("Segoe UI", 9, "underline"),
                       bg=CARD, fg=ACCENT, cursor="hand2")
        lnk.pack(side="left")
        lnk.bind("<Button-1>", lambda _: self._on_go_register())

    def _toggle_pw(self):
        cur = self._pass_show.get()
        self._pass_show.set(not cur)
        self._pass_e.config(show="" if not cur else "•")

    def _submit(self):
        self.clear_status()
        u  = self._user_var.get().strip()
        p  = self._pass_var.get()
        ip = self._ip_var.get().strip()
        try:
            port = int(self._port_var.get().strip())
        except ValueError:
            self.show_error("Port must be a number.")
            return
        if not u:
            self.show_error("Enter your username.")
            return
        if not p:
            self.show_error("Enter your password.")
            return
        self._on_login(ip, u, p, port)


# ═══════════════════════════════════════════════════════════════════════════════
#  REGISTER screen
# ═══════════════════════════════════════════════════════════════════════════════

class RegisterScreen(_BaseScreen):
    def __init__(self, master, on_register, on_go_login, server_ip="127.0.0.1", port=5000):
        super().__init__(master, server_ip, port)
        self._on_register = on_register
        self._on_go_login = on_go_login
        self._build()

    def _build(self):
        # ── scrollable wrapper ────────────────────────────────────────────────
        scroller = _ScrollableFrame(self, bg=BG)
        scroller.pack(fill="both", expand=True)
        body = scroller.inner

        # ── header ────────────────────────────────────────────────────────────
        tk.Label(body, text="💬 ChatLink",
                 font=("Segoe UI", 30, "bold"),
                 bg=BG, fg=ACCENT).pack(pady=(36, 4))
        tk.Label(body, text="Create your account",
                 font=("Segoe UI", 10), bg=BG, fg=MUTED).pack(pady=(0, 24))

        # ── card ──────────────────────────────────────────────────────────────
        card = tk.Frame(body, bg=CARD, padx=40, pady=28)
        card.pack(ipadx=10, ipady=4, pady=(0, 30))

        self._make_ip_field(card)

        # Username
        _lbl(card, "Username").pack(fill="x", pady=(0, 2))
        self._user_var  = tk.StringVar()
        self._user_e    = _entry(card, self._user_var)
        self._user_e.pack(fill="x", ipady=5, pady=(0, 2))
        self._user_hint = tk.Label(card,
                                   text="3–32 characters, letters, numbers and _ only",
                                   font=("Segoe UI", 8), bg=CARD, fg=MUTED)
        self._user_hint.pack(anchor="w", pady=(0, 10))
        self._user_e.focus_set()
        self._user_e.bind("<FocusOut>", lambda _: self._validate_username())

        # Password
        _lbl(card, "Password").pack(fill="x", pady=(0, 2))
        pw_row = tk.Frame(card, bg=CARD)
        pw_row.pack(fill="x")
        self._pass_var  = tk.StringVar()
        self._pass_show = tk.BooleanVar(value=False)
        self._pass_e    = _entry(pw_row, self._pass_var, show="•")
        self._pass_e.pack(side="left", fill="x", expand=True, ipady=5)
        tk.Button(pw_row, text="👁", bg=SURFACE, fg=TEXT,
                  relief="flat", cursor="hand2", padx=6,
                  command=self._toggle_pw).pack(side="left", padx=(4, 0))

        # Strength bar
        sbar = tk.Frame(card, bg=CARD)
        sbar.pack(fill="x", pady=(6, 10))
        self._bars = []
        for _ in range(4):
            b = tk.Frame(sbar, bg=SURFACE, height=5, width=58)
            b.pack(side="left", padx=2)
            self._bars.append(b)
        self._str_lbl = tk.Label(sbar, text="", font=("Segoe UI", 8),
                                 bg=CARD, fg=MUTED)
        self._str_lbl.pack(side="left", padx=(8, 0))
        self._pass_var.trace_add("write", lambda *_: self._update_strength())

        # Confirm password
        _lbl(card, "Confirm Password").pack(fill="x", pady=(0, 2))
        self._conf_var = tk.StringVar()
        conf_e = _entry(card, self._conf_var, show="•")
        conf_e.pack(fill="x", ipady=5, pady=(0, 2))
        self._match_lbl = tk.Label(card, text="",
                                   font=("Segoe UI", 8), bg=CARD, fg=MUTED)
        self._match_lbl.pack(anchor="w", pady=(0, 6))
        self._conf_var.trace_add("write", lambda *_: self._check_match())
        conf_e.bind("<Return>", lambda _: self._submit())

        # Status label
        self._status_lbl = self._make_status(card)

        # Create Account button
        _btn(card, "Create Account", self._submit, primary=True).pack(
            fill="x", pady=(14, 0))

        # Link to login
        link_row = tk.Frame(card, bg=CARD)
        link_row.pack(pady=(12, 4))
        tk.Label(link_row, text="Already have an account?",
                 font=("Segoe UI", 9), bg=CARD, fg=MUTED).pack(side="left")
        lnk = tk.Label(link_row, text="  Log In",
                       font=("Segoe UI", 9, "underline"),
                       bg=CARD, fg=ACCENT, cursor="hand2")
        lnk.pack(side="left")
        lnk.bind("<Button-1>", lambda _: self._on_go_login())

    # ── live validators ───────────────────────────────────────────────────────

    def _toggle_pw(self):
        cur = self._pass_show.get()
        self._pass_show.set(not cur)
        self._pass_e.config(show="" if not cur else "•")

    def _update_strength(self):
        s, label, color = _check_strength(self._pass_var.get())
        for i, bar in enumerate(self._bars):
            bar.config(bg=color if i < s else SURFACE)
        self._str_lbl.config(text=label, fg=color)

    def _check_match(self):
        p, c = self._pass_var.get(), self._conf_var.get()
        if not c:
            self._match_lbl.config(text="", fg=MUTED)
        elif p == c:
            self._match_lbl.config(text="✓ Passwords match", fg=GREEN)
        else:
            self._match_lbl.config(text="✗ Do not match", fg=RED)

    def _validate_username(self) -> bool:
        u = self._user_var.get().strip()
        if not u:
            self._user_hint.config(text="Username is required.", fg=RED); return False
        if len(u) < 3:
            self._user_hint.config(text="At least 3 characters.", fg=RED); return False
        if len(u) > 32:
            self._user_hint.config(text="Maximum 32 characters.", fg=RED); return False
        if not re.match(r"^[A-Za-z0-9_]+$", u):
            self._user_hint.config(text="Letters, numbers and _ only.", fg=RED); return False
        self._user_hint.config(text="✓ Looks good", fg=GREEN)
        return True

    def _clear_fields(self):
        self._user_var.set("")
        self._pass_var.set("")
        self._conf_var.set("")
        self._user_hint.config(text="3–32 characters, letters, numbers and _ only",
                               fg=MUTED)
        self._match_lbl.config(text="", fg=MUTED)
        for bar in self._bars:
            bar.config(bg=SURFACE)
        self._str_lbl.config(text="")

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
            self.show_error("Password too weak — use 8+ chars with uppercase and numbers.")
            return
        if p != c:
            self.show_error("Passwords do not match.")
            return

        # Pass the callback — LoginFrame will clear fields and switch on success
        try:
            port = int(self._port_var.get().strip())
        except ValueError:
            self.show_error("Port must be a number.")
            return
        self._on_register(ip, u, p, port)


# ═══════════════════════════════════════════════════════════════════════════════
#  LoginFrame — container that swaps between Login and Register screens
#  This is the only class client.py touches.
# ═══════════════════════════════════════════════════════════════════════════════

class LoginFrame(tk.Frame):
    def __init__(self, master, on_login, on_register, server_ip="127.0.0.1", port=5000):
        super().__init__(master, bg=BG)
        self._on_login     = on_login
        self._on_register  = on_register
        self._server_ip    = server_ip
        self._port         = port
        self._current: _BaseScreen | None = None
        self._show_login()

    # ── screen switches ───────────────────────────────────────────────────────

    def _show_login(self, success_msg: str = ""):
        if self._current:
            self._current.destroy()
        self._current = LoginScreen(
            self,
            on_login=self._on_login,
            on_go_register=self._show_register,
            server_ip=self._server_ip,
            port=self._port,
            prefill_success=success_msg,
        )
        self._current.pack(fill="both", expand=True)

    def _show_register(self):
        if self._current:
            self._current.destroy()
        self._current = RegisterScreen(
            self,
            on_register=self._on_register_wrap,
            on_go_login=self._show_login,
            server_ip=self._server_ip,
            port=self._port,
        )
        self._current.pack(fill="both", expand=True)

    def _on_register_wrap(self, ip, username, password, port=5000):
        """Intercept: store the register screen ref so we can clear it on success."""
        self._pending_register_screen = self._current
        self._on_register(ip, username, password, port)

    # ── called by client.py ───────────────────────────────────────────────────

    def show_error(self, msg: str):
        if self._current:
            self._current.show_error(msg)

    def show_success(self, msg: str):
        """
        Called when server returns register_ok.
        Clear the register form and switch to login with the success message.
        """
        # If we're on the register screen, clear fields first
        if hasattr(self._current, "_clear_fields"):
            self._current._clear_fields()
        # Switch to login screen showing the success message
        self._show_login(success_msg="Account created! You can now log in.")

    def set_ip(self, ip: str):
        self._server_ip = ip
