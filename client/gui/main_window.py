"""
main_window.py — Chat UI shown after login.

Left sidebar : online users list with green dots + unread badge
Right area   : per-conversation chat panel

BUG FIX: lambda closure in _create_chat_panel
  WRONG:  command=lambda: self._send(peer)       # all close over same 'peer'
  RIGHT:  command=lambda p=peer: self._send(p)   # default-arg captures current value
"""

import tkinter as tk
from tkinter import scrolledtext
from datetime import datetime

# ── palette ───────────────────────────────────────────────────────────────────
C = {
    "bg":       "#1e1e2e",
    "sidebar":  "#181825",
    "card":     "#313244",
    "surface":  "#45475a",
    "accent":   "#cba6f7",
    "text":     "#cdd6f4",
    "muted":    "#6c7086",
    "green":    "#a6e3a1",
    "red":      "#f38ba8",
    "yellow":   "#f9e2af",
}


class MainWindow(tk.Frame):
    """
    on_send(to: str, text: str) — called when the user sends a message.
    """

    def __init__(self, master, username: str, on_send):
        super().__init__(master, bg=C["bg"])
        self.username     = username
        self._on_send     = on_send
        self._chats:      dict[str, dict] = {}
        self._active_peer: str | None     = None
        self._unread:     dict[str, int]  = {}   # peer -> unread count
        self._online:     list[str]       = []
        self._build()

    # ── layout ────────────────────────────────────────────────────────────────

    def _build(self):
        # ── left sidebar ─────────────────────────────────────────────────────
        self._sidebar = tk.Frame(self, bg=C["sidebar"], width=220)
        self._sidebar.pack(side="left", fill="y")
        self._sidebar.pack_propagate(False)

        # App name + logged-in user
        top = tk.Frame(self._sidebar, bg=C["sidebar"])
        top.pack(fill="x", padx=14, pady=(18, 0))

        tk.Label(top, text="💬 ChatLink",
                 font=("Segoe UI", 14, "bold"),
                 bg=C["sidebar"], fg=C["accent"]).pack(anchor="w")

        self._me_label = tk.Label(top,
                 text=f"● {self.username}",
                 font=("Segoe UI", 9),
                 bg=C["sidebar"], fg=C["green"])
        self._me_label.pack(anchor="w", pady=(2, 0))

        # Divider
        tk.Frame(self._sidebar, bg=C["card"], height=1).pack(
            fill="x", padx=10, pady=12)

        # Section header
        tk.Label(self._sidebar, text="ONLINE NOW",
                 font=("Segoe UI", 8, "bold"),
                 bg=C["sidebar"], fg=C["muted"]).pack(
            anchor="w", padx=14, pady=(0, 6))

        # Users list (canvas + scrollbar for future-proofing)
        list_frame = tk.Frame(self._sidebar, bg=C["sidebar"])
        list_frame.pack(fill="both", expand=True, padx=6)

        self._user_listbox = tk.Listbox(
            list_frame,
            bg=C["sidebar"], fg=C["text"],
            selectbackground=C["card"],
            selectforeground=C["accent"],
            font=("Segoe UI", 11),
            relief="flat", bd=0,
            highlightthickness=0,
            activestyle="none",
            cursor="hand2",
        )
        self._user_listbox.pack(fill="both", expand=True)
        self._user_listbox.bind("<<ListboxSelect>>", self._on_user_click)

        # Empty state hint
        self._empty_lbl = tk.Label(
            list_frame,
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

    # ── user list updates ─────────────────────────────────────────────────────

    def update_user_list(self, online: list[str]):
        self._online = [u for u in online if u != self.username]
        self._refresh_listbox()

    def _refresh_listbox(self):
        self._user_listbox.delete(0, "end")
        if not self._online:
            self._empty_lbl.pack(pady=10)
            return
        self._empty_lbl.pack_forget()
        for u in self._online:
            badge = f"  ({self._unread[u]})" if self._unread.get(u, 0) > 0 else ""
            dot   = "🔴" if self._unread.get(u, 0) > 0 else "🟢"
            self._user_listbox.insert("end", f"  {dot} {u}{badge}")

    def _on_user_click(self, _event=None):
        sel = self._user_listbox.curselection()
        if not sel:
            return
        # Extract peer name safely regardless of leading emoji/spaces
        raw  = self._user_listbox.get(sel[0])
        # Strip everything before the actual name
        # Format is "  🟢 username  (3)" or "  🔴 username"
        # Split on space, take the last token that is not a badge like "(3)"
        parts = raw.strip().split()
        peer  = None
        for part in parts:
            if not part.startswith("(") and part not in ("🟢", "🔴"):
                peer = part
                break
        if not peer:
            return
        self._open_chat(peer)

    # ── chat panels ───────────────────────────────────────────────────────────

    def _open_chat(self, peer: str):
        # Clear unread badge
        if self._unread.get(peer, 0) > 0:
            self._unread[peer] = 0
            self._refresh_listbox()

        if peer not in self._chats:
            self._create_chat_panel(peer)
        self._show_panel(peer)

    def _create_chat_panel(self, peer: str):
        frame = tk.Frame(self._chat_area, bg=C["bg"])

        # ── header ───────────────────────────────────────────────────────────
        header = tk.Frame(frame, bg=C["sidebar"], height=50)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text=f"  💬  {peer}",
                 font=("Segoe UI", 13, "bold"),
                 bg=C["sidebar"], fg=C["text"]).pack(
            side="left", padx=12, pady=8)

        self._status_dot = tk.Label(header, text="● online",
                 font=("Segoe UI", 9),
                 bg=C["sidebar"], fg=C["green"])
        self._status_dot.pack(side="right", padx=16)

        tk.Frame(frame, bg=C["card"], height=1).pack(fill="x")

        # ── message area ──────────────────────────────────────────────────────
        msg_area = scrolledtext.ScrolledText(
            frame,
            bg=C["bg"], fg=C["text"],
            font=("Segoe UI", 11),
            relief="flat", bd=0,
            wrap="word",
            state="disabled",
            padx=16, pady=10,
            insertbackground=C["text"],
            spacing3=4,
        )
        msg_area.pack(fill="both", expand=True)

        # Text tags
        msg_area.tag_config("time",      foreground=C["muted"],  font=("Segoe UI", 8))
        msg_area.tag_config("me_name",   foreground=C["accent"], font=("Segoe UI", 10, "bold"))
        msg_area.tag_config("them_name", foreground=C["green"],  font=("Segoe UI", 10, "bold"))
        msg_area.tag_config("msg_text",  foreground=C["text"],   font=("Segoe UI", 11))
        msg_area.tag_config("system",    foreground=C["muted"],  font=("Segoe UI", 9, "italic"),
                            justify="center")
        msg_area.tag_config("offline_note", foreground=C["yellow"], font=("Segoe UI", 9, "italic"))

        # ── input row ────────────────────────────────────────────────────────
        input_bg = tk.Frame(frame, bg=C["sidebar"], pady=12)
        input_bg.pack(fill="x", side="bottom")

        tk.Frame(input_bg, bg=C["card"], height=1).pack(fill="x", pady=(0, 10))

        inner = tk.Frame(input_bg, bg=C["sidebar"])
        inner.pack(fill="x", padx=14)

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

        # ── KEY FIX: use default arg p=peer to capture current peer value ────
        send_btn = tk.Button(
            inner, text="Send  ➤",
            font=("Segoe UI", 10, "bold"),
            bg=C["accent"], fg="#1e1e2e",
            relief="flat", cursor="hand2",
            padx=16, pady=8,
            command=lambda p=peer: self._send(p),          # ← fixed
        )
        send_btn.pack(side="right")
        send_btn.bind("<Enter>", lambda _: send_btn.config(bg="#d9b8ff"))
        send_btn.bind("<Leave>", lambda _: send_btn.config(bg=C["accent"]))

        # Also fix the Return binding
        entry.bind("<Return>", lambda _, p=peer: self._send(p))  # ← fixed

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
        self._append_msg(peer, speaker="You", text=text, outgoing=True)
        self._on_send(peer, text)

    def receive_message(self, from_user: str, text: str,
                        ts: str = "", offline: bool = False):
        """Called by client.py when a private message arrives from the server."""
        if from_user not in self._chats:
            self._create_chat_panel(from_user)

        tag = "offline_note" if offline else "msg_text"
        prefix = "📦 [offline]  " if offline else ""
        self._append_msg(from_user, speaker=from_user,
                         text=prefix + text, outgoing=False,
                         ts=ts, text_tag=tag)

        # Unread badge if this chat is not currently open
        if self._active_peer != from_user:
            self._unread[from_user] = self._unread.get(from_user, 0) + 1
            self._refresh_listbox()

    def show_system_note(self, peer: str, note: str):
        """Grey italic line inside a chat window."""
        if peer not in self._chats:
            self._create_chat_panel(peer)
        area = self._chats[peer]["msg_area"]
        area.config(state="normal")
        area.insert("end", f"\n  ⚠  {note}\n", "system")
        area.config(state="disabled")
        area.see("end")

    def _append_msg(self, peer: str, speaker: str, text: str,
                    outgoing: bool, ts: str = "", text_tag: str = "msg_text"):
        area = self._chats[peer]["msg_area"]
        ts   = ts or datetime.now().strftime("%H:%M")
        name_tag = "me_name" if outgoing else "them_name"

        area.config(state="normal")
        area.insert("end", "\n")
        area.insert("end", f"  {speaker}", name_tag)
        area.insert("end", f"  {ts}\n", "time")
        area.insert("end", f"  {text}\n", text_tag)
        area.config(state="disabled")
        area.see("end")
