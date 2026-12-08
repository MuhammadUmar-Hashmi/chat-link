"""
main_window.py — Chat UI shown after login.

WhatsApp-style layout
─────────────────────
• Sent messages   → right-aligned, purple bubble
• Received msgs   → left-aligned,  dark card bubble
• Timestamps      → small grey text below each bubble
• System notes    → centred italic grey line

Tkinter's Text widget does not support floating bubbles natively,
so we simulate them with right/left-justify tags and carefully
spaced padding characters.  Each message is rendered as three lines:
  line 1 — invisible padding line (creates the indent)
  line 2 — the bubble text
  line 3 — the timestamp

For sent messages the right-justify tag pushes everything to the
right edge.  A fixed left-margin spacer (spaces) gives the bubble
its max-width appearance for received messages.
"""

import tkinter as tk
from tkinter import scrolledtext
from datetime import datetime

from gui.toast import ToastManager

# ── palette ───────────────────────────────────────────────────────────────────
C = {
    "bg":          "#1e1e2e",
    "sidebar":     "#181825",
    "card":        "#313244",
    "surface":     "#45475a",
    "accent":      "#cba6f7",   # sent bubble colour
    "sent_text":   "#1e1e2e",   # text on sent bubble
    "recv_bubble": "#313244",   # received bubble colour
    "recv_text":   "#cdd6f4",   # text on received bubble
    "text":        "#cdd6f4",
    "muted":       "#6c7086",
    "green":       "#a6e3a1",
    "red":         "#f38ba8",
    "yellow":      "#f9e2af",
}


class MainWindow(tk.Frame):
    """
    on_send(to: str, text: str) — called when the user sends a message.
    """

    def __init__(self, master, username: str, on_send):
        super().__init__(master, bg=C["bg"])
        self.username      = username
        self._on_send      = on_send
        self._chats:       dict[str, dict] = {}
        self._active_peer: str | None      = None
        self._unread:      dict[str, int]  = {}
        self._online:      list[str]       = []
        # Toast manager — passes _open_chat so clicking a toast opens the chat
        self._toasts = ToastManager(master, on_click=self._open_chat)
        self._build()

    # ── layout ────────────────────────────────────────────────────────────────

    def _build(self):
        # ── sidebar ───────────────────────────────────────────────────────────
        sidebar = tk.Frame(self, bg=C["sidebar"], width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # Brand + current user
        tk.Label(sidebar, text="💬 ChatLink",
                 font=("Segoe UI", 14, "bold"),
                 bg=C["sidebar"], fg=C["accent"]).pack(
            anchor="w", padx=14, pady=(18, 0))

        tk.Label(sidebar, text=f"● {self.username}",
                 font=("Segoe UI", 9),
                 bg=C["sidebar"], fg=C["green"]).pack(
            anchor="w", padx=14, pady=(3, 0))

        tk.Frame(sidebar, bg=C["card"], height=1).pack(
            fill="x", padx=10, pady=12)

        tk.Label(sidebar, text="ONLINE NOW",
                 font=("Segoe UI", 8, "bold"),
                 bg=C["sidebar"], fg=C["muted"]).pack(
            anchor="w", padx=14, pady=(0, 6))

        list_wrap = tk.Frame(sidebar, bg=C["sidebar"])
        list_wrap.pack(fill="both", expand=True, padx=6)

        self._listbox = tk.Listbox(
            list_wrap,
            bg=C["sidebar"], fg=C["text"],
            selectbackground=C["card"],
            selectforeground=C["accent"],
            font=("Segoe UI", 11),
            relief="flat", bd=0,
            highlightthickness=0,
            activestyle="none",
            cursor="hand2",
        )
        self._listbox.pack(fill="both", expand=True)
        self._listbox.bind("<<ListboxSelect>>", self._on_user_click)

        self._empty_lbl = tk.Label(
            list_wrap,
            text="Waiting for others\nto come online…",
            font=("Segoe UI", 9),
            bg=C["sidebar"], fg=C["muted"],
            justify="center",
        )

        # ── right chat area ───────────────────────────────────────────────────
        self._chat_area = tk.Frame(self, bg=C["bg"])
        self._chat_area.pack(side="left", fill="both", expand=True)

        self._placeholder = tk.Label(
            self._chat_area,
            text="👈  Select someone from the list to start chatting",
            font=("Segoe UI", 12),
            bg=C["bg"], fg=C["muted"],
        )
        self._placeholder.place(relx=0.5, rely=0.5, anchor="center")

    # ── user list ─────────────────────────────────────────────────────────────

    def update_user_list(self, online: list[str]):
        self._online = [u for u in online if u != self.username]
        self._refresh_list()

    def _refresh_list(self):
        self._listbox.delete(0, "end")
        if not self._online:
            self._empty_lbl.pack(pady=10)
            return
        self._empty_lbl.pack_forget()
        for u in self._online:
            count = self._unread.get(u, 0)
            badge = f"  ({count})" if count > 0 else ""
            dot   = "🔴" if count > 0 else "🟢"
            self._listbox.insert("end", f"  {dot} {u}{badge}")

    def _on_user_click(self, _=None):
        sel = self._listbox.curselection()
        if not sel:
            return
        raw   = self._listbox.get(sel[0])
        parts = raw.strip().split()
        peer  = next((p for p in parts
                      if not p.startswith("(") and p not in ("🟢", "🔴")), None)
        if peer:
            self._open_chat(peer)

    # ── chat panels ───────────────────────────────────────────────────────────

    def _open_chat(self, peer: str):
        if self._unread.get(peer, 0):
            self._unread[peer] = 0
            self._refresh_list()
        if peer not in self._chats:
            self._create_panel(peer)
        self._show_panel(peer)

    def _create_panel(self, peer: str):
        frame = tk.Frame(self._chat_area, bg=C["bg"])

        # ── header bar ────────────────────────────────────────────────────────
        hdr = tk.Frame(frame, bg=C["sidebar"], height=52)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        avatar = tk.Label(hdr, text=peer[0].upper(),
                          font=("Segoe UI", 13, "bold"),
                          bg=C["accent"], fg="#1e1e2e",
                          width=2, relief="flat")
        avatar.pack(side="left", padx=(14, 8), pady=10)

        name_col = tk.Frame(hdr, bg=C["sidebar"])
        name_col.pack(side="left", pady=10)
        tk.Label(name_col, text=peer,
                 font=("Segoe UI", 12, "bold"),
                 bg=C["sidebar"], fg=C["text"]).pack(anchor="w")
        tk.Label(name_col, text="● online",
                 font=("Segoe UI", 8),
                 bg=C["sidebar"], fg=C["green"]).pack(anchor="w")

        tk.Frame(frame, bg=C["surface"], height=1).pack(fill="x")

        # ── message canvas (Text widget) ──────────────────────────────────────
        msg_area = tk.Text(
            frame,
            bg=C["bg"], fg=C["text"],
            font=("Segoe UI", 11),
            relief="flat", bd=0,
            wrap="word",
            state="disabled",
            padx=0, pady=8,
            insertbackground=C["text"],
            spacing1=0, spacing2=0, spacing3=6,
            cursor="arrow",
        )
        # Scrollbar for message area
        vsb = tk.Scrollbar(frame, orient="vertical",
                           command=msg_area.yview)
        msg_area.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        msg_area.pack(fill="both", expand=True)

        # ── text tags ─────────────────────────────────────────────────────────
        # SENT (right side) ── purple bubble, right-justified
        msg_area.tag_config("sent_pad",
                            justify="right")
        msg_area.tag_config("sent_bubble",
                            background=C["accent"],
                            foreground=C["sent_text"],
                            font=("Segoe UI", 11),
                            justify="right",
                            lmargin1=120, lmargin2=120,
                            rmargin=14,
                            spacing1=4, spacing3=2)
        msg_area.tag_config("sent_ts",
                            foreground=C["muted"],
                            font=("Segoe UI", 8),
                            justify="right",
                            rmargin=14,
                            spacing3=8)

        # RECEIVED (left side) ── dark card bubble, left-justified
        msg_area.tag_config("recv_name",
                            foreground=C["green"],
                            font=("Segoe UI", 9, "bold"),
                            lmargin1=14, lmargin2=14,
                            spacing1=6, spacing3=1)
        msg_area.tag_config("recv_bubble",
                            background=C["recv_bubble"],
                            foreground=C["recv_text"],
                            font=("Segoe UI", 11),
                            justify="left",
                            lmargin1=14, lmargin2=14,
                            rmargin=120,
                            spacing1=4, spacing3=2)
        msg_area.tag_config("recv_ts",
                            foreground=C["muted"],
                            font=("Segoe UI", 8),
                            justify="left",
                            lmargin1=14,
                            spacing3=8)

        # SYSTEM notes
        msg_area.tag_config("system",
                            foreground=C["muted"],
                            font=("Segoe UI", 9, "italic"),
                            justify="center",
                            spacing1=6, spacing3=6)

        # Offline delivery label
        msg_area.tag_config("offline_note",
                            foreground=C["yellow"],
                            font=("Segoe UI", 9, "italic"),
                            justify="left",
                            lmargin1=14, lmargin2=14,
                            rmargin=120,
                            spacing3=2)

        # ── input row ─────────────────────────────────────────────────────────
        input_bar = tk.Frame(frame, bg=C["sidebar"], pady=10)
        input_bar.pack(fill="x", side="bottom")

        tk.Frame(input_bar, bg=C["surface"], height=1).pack(fill="x", pady=(0, 8))

        inner = tk.Frame(input_bar, bg=C["sidebar"])
        inner.pack(fill="x", padx=12)

        input_var = tk.StringVar()
        entry = tk.Entry(
            inner, textvariable=input_var,
            font=("Segoe UI", 11),
            bg=C["surface"], fg=C["text"],
            relief="flat", bd=0,
            insertbackground=C["text"],
            highlightthickness=2,
            highlightbackground=C["surface"],
            highlightcolor=C["accent"],
        )
        entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 10))

        send_btn = tk.Button(
            inner, text="Send  ➤",
            font=("Segoe UI", 10, "bold"),
            bg=C["accent"], fg="#1e1e2e",
            relief="flat", cursor="hand2",
            padx=16, pady=8,
            command=lambda p=peer: self._send(p),    # default-arg closure fix
        )
        send_btn.pack(side="right")
        send_btn.bind("<Enter>", lambda _: send_btn.config(bg="#d9b8ff"))
        send_btn.bind("<Leave>", lambda _: send_btn.config(bg=C["accent"]))

        entry.bind("<Return>", lambda _, p=peer: self._send(p))

        self._chats[peer] = {
            "frame":     frame,
            "msg_area":  msg_area,
            "input_var": input_var,
            "entry":     entry,
        }

    def _show_panel(self, peer: str):
        for d in self._chats.values():
            d["frame"].pack_forget()
        self._placeholder.place_forget()
        self._chats[peer]["frame"].pack(fill="both", expand=True)
        self._active_peer = peer
        self._chats[peer]["entry"].focus_set()

    # ── messaging ─────────────────────────────────────────────────────────────

    def _send(self, peer: str):
        text = self._chats[peer]["input_var"].get().strip()
        if not text:
            return
        self._chats[peer]["input_var"].set("")
        self._draw_sent(peer, text)
        self._on_send(peer, text)

    def receive_message(self, from_user: str, text: str,
                        ts: str = "", offline: bool = False):
        if from_user not in self._chats:
            self._create_panel(from_user)
        self._draw_received(from_user, from_user, text, ts, offline)
        if self._active_peer != from_user:
            self._unread[from_user] = self._unread.get(from_user, 0) + 1
            self._refresh_list()
            # Show toast notification — only when this chat is not in focus
            preview = f"📦 {text}" if offline else text
            self._toasts.show(sender=from_user, preview=preview)

    def show_system_note(self, peer: str, note: str):
        if peer not in self._chats:
            self._create_panel(peer)
        area = self._chats[peer]["msg_area"]
        area.config(state="normal")
        area.insert("end", f"\n  ⚠  {note}\n", "system")
        area.config(state="disabled")
        area.see("end")

    # ── bubble renderers ──────────────────────────────────────────────────────

    def _draw_sent(self, peer: str, text: str, ts: str = ""):
        """Right-aligned purple bubble."""
        area = self._chats[peer]["msg_area"]
        ts   = ts or datetime.now().strftime("%H:%M")
        area.config(state="normal")
        area.insert("end", f"  {text}  \n", "sent_bubble")
        area.insert("end", f"{ts}  \n",     "sent_ts")
        area.config(state="disabled")
        area.see("end")

    def _draw_received(self, peer: str, speaker: str, text: str,
                       ts: str = "", offline: bool = False):
        """Left-aligned dark bubble with sender name above it."""
        area = self._chats[peer]["msg_area"]
        ts   = ts or datetime.now().strftime("%H:%M")
        area.config(state="normal")
        area.insert("end", f"{speaker}\n", "recv_name")
        if offline:
            area.insert("end", f"  📦 {text}  \n", "offline_note")
        else:
            area.insert("end", f"  {text}  \n", "recv_bubble")
        area.insert("end", f"  {ts}\n", "recv_ts")
        area.config(state="disabled")
        area.see("end")
