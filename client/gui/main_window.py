"""
main_window.py — the main application window shown after login.
Left panel: online users list.
Right panel: chat area (one tab-like frame per conversation).
"""

import tkinter as tk
from tkinter import scrolledtext
from datetime import datetime


COLORS = {
    "bg":        "#1e1e2e",
    "sidebar":   "#181825",
    "card":      "#313244",
    "accent":    "#cba6f7",
    "text":      "#cdd6f4",
    "muted":     "#6c7086",
    "me_bubble": "#45475a",
    "them_bubble":"#313244",
    "online_dot":"#a6e3a1",
    "error":     "#f38ba8",
    "input_bg":  "#45475a",
}


class MainWindow(tk.Frame):
    """
    on_send(to: str, text: str) — called when the user presses Send.
    """

    def __init__(self, master, username: str, on_send):
        super().__init__(master, bg=COLORS["bg"])
        self.username  = username
        self._on_send  = on_send
        self._chats: dict[str, dict] = {}   # peer -> {frame, text_widget, input_var}
        self._active_peer: str | None = None
        self._online: list[str] = []
        self._build()

    # ── layout ───────────────────────────────────────────────────────────────

    def _build(self):
        # Left sidebar
        sidebar = tk.Frame(self, bg=COLORS["sidebar"], width=200)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(
            sidebar, text="💬 ChatLink", font=("Segoe UI", 13, "bold"),
            bg=COLORS["sidebar"], fg=COLORS["accent"]
        ).pack(pady=(16, 4), padx=12, anchor="w")

        tk.Label(
            sidebar, text=f"@{self.username}", font=("Segoe UI", 9),
            bg=COLORS["sidebar"], fg=COLORS["muted"]
        ).pack(padx=12, anchor="w")

        tk.Frame(sidebar, bg=COLORS["card"], height=1).pack(fill="x", pady=12, padx=8)

        tk.Label(
            sidebar, text="ONLINE", font=("Segoe UI", 8, "bold"),
            bg=COLORS["sidebar"], fg=COLORS["muted"]
        ).pack(anchor="w", padx=14)

        self._user_listbox = tk.Listbox(
            sidebar, bg=COLORS["sidebar"], fg=COLORS["text"],
            selectbackground=COLORS["card"], selectforeground=COLORS["accent"],
            font=("Segoe UI", 11), relief="flat", bd=0,
            highlightthickness=0, activestyle="none", cursor="hand2"
        )
        self._user_listbox.pack(fill="both", expand=True, padx=6, pady=4)
        self._user_listbox.bind("<<ListboxSelect>>", self._on_user_select)

        # Right chat area
        self._chat_container = tk.Frame(self, bg=COLORS["bg"])
        self._chat_container.pack(side="left", fill="both", expand=True)

        self._placeholder = tk.Label(
            self._chat_container,
            text="Select a user from the list to start chatting.",
            font=("Segoe UI", 12), bg=COLORS["bg"], fg=COLORS["muted"]
        )
        self._placeholder.place(relx=0.5, rely=0.5, anchor="center")

    # ── user list ────────────────────────────────────────────────────────────

    def update_user_list(self, online: list[str]):
        self._online = [u for u in online if u != self.username]
        self._user_listbox.delete(0, "end")
        for u in self._online:
            self._user_listbox.insert("end", f"  ● {u}")

    def _on_user_select(self, _event=None):
        sel = self._user_listbox.curselection()
        if not sel:
            return
        # Strip the leading "  ● "
        raw = self._user_listbox.get(sel[0]).strip()
        peer = raw.lstrip("● ").strip()
        self._open_chat(peer)

    # ── chat panels ──────────────────────────────────────────────────────────

    def _open_chat(self, peer: str):
        if peer not in self._chats:
            self._create_chat_panel(peer)
        self._show_chat(peer)

    def _create_chat_panel(self, peer: str):
        frame = tk.Frame(self._chat_container, bg=COLORS["bg"])

        # Header
        header = tk.Frame(frame, bg=COLORS["sidebar"], height=46)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header, text=f"  💬 {peer}", font=("Segoe UI", 12, "bold"),
            bg=COLORS["sidebar"], fg=COLORS["text"]
        ).pack(side="left", padx=10, pady=8)

        # Message area
        msg_area = scrolledtext.ScrolledText(
            frame, bg=COLORS["bg"], fg=COLORS["text"],
            font=("Segoe UI", 11), relief="flat", bd=0,
            wrap="word", state="disabled", padx=12, pady=8,
            insertbackground=COLORS["text"],
        )
        msg_area.pack(fill="both", expand=True)

        # Tag styles
        msg_area.tag_config("me",      foreground=COLORS["accent"],  justify="right")
        msg_area.tag_config("me_text", foreground=COLORS["text"],    justify="right")
        msg_area.tag_config("them",    foreground=COLORS["online_dot"])
        msg_area.tag_config("them_text", foreground=COLORS["text"])
        msg_area.tag_config("system",  foreground=COLORS["muted"],   justify="center")
        msg_area.tag_config("ts",      foreground=COLORS["muted"])

        # Input row
        input_row = tk.Frame(frame, bg=COLORS["sidebar"], pady=10)
        input_row.pack(fill="x", side="bottom")

        input_var = tk.StringVar()
        entry = tk.Entry(
            input_row, textvariable=input_var,
            font=("Segoe UI", 11), bg=COLORS["input_bg"],
            fg=COLORS["text"], relief="flat", bd=0,
            insertbackground=COLORS["text"]
        )
        entry.pack(side="left", fill="x", expand=True, padx=(12, 6), ipady=6)
        entry.bind("<Return>", lambda _: self._send(peer))

        tk.Button(
            input_row, text="Send ➤", font=("Segoe UI", 10, "bold"),
            bg=COLORS["accent"], fg=COLORS["sidebar"],
            relief="flat", cursor="hand2", padx=14, pady=6,
            command=lambda: self._send(peer)
        ).pack(side="right", padx=(0, 12))

        self._chats[peer] = {
            "frame":     frame,
            "msg_area":  msg_area,
            "input_var": input_var,
            "entry":     entry,
        }

    def _show_chat(self, peer: str):
        # Hide all panels
        for p, d in self._chats.items():
            d["frame"].pack_forget()
        self._placeholder.place_forget()

        # Show selected
        self._chats[peer]["frame"].pack(fill="both", expand=True)
        self._active_peer = peer
        self._chats[peer]["entry"].focus_set()

    # ── messaging ────────────────────────────────────────────────────────────

    def _send(self, peer: str):
        text = self._chats[peer]["input_var"].get().strip()
        if not text:
            return
        self._chats[peer]["input_var"].set("")
        self._append_message(peer, self.username, text, outgoing=True)
        self._on_send(peer, text)

    def receive_message(self, from_user: str, text: str, ts: str = "", offline: bool = False):
        """Called by client.py when a private message arrives."""
        if from_user not in self._chats:
            self._create_chat_panel(from_user)
        prefix = "📦 " if offline else ""
        self._append_message(from_user, from_user, f"{prefix}{text}", outgoing=False, ts=ts)

        # Flash the sidebar entry if this chat is not currently visible
        if self._active_peer != from_user:
            self._highlight_user(from_user)

    def show_system_note(self, peer: str, note: str):
        """Show a grey system line inside a chat (e.g. 'User is offline')."""
        if peer not in self._chats:
            self._create_chat_panel(peer)
        area = self._chats[peer]["msg_area"]
        area.config(state="normal")
        area.insert("end", f"\n  ⚠  {note}\n", "system")
        area.config(state="disabled")
        area.see("end")

    def _append_message(self, peer: str, speaker: str, text: str,
                        outgoing: bool, ts: str = ""):
        area = self._chats[peer]["msg_area"]
        ts   = ts or datetime.now().strftime("%H:%M")
        area.config(state="normal")
        if outgoing:
            area.insert("end", f"\n  You  ", "me")
            area.insert("end", f"{ts}\n", "ts")
            area.insert("end", f"  {text}\n", "me_text")
        else:
            area.insert("end", f"\n  {speaker}  ", "them")
            area.insert("end", f"{ts}\n", "ts")
            area.insert("end", f"  {text}\n", "them_text")
        area.config(state="disabled")
        area.see("end")

    def _highlight_user(self, peer: str):
        """Bold the user's name in the listbox to indicate unread message."""
        # Tkinter Listbox doesn't support per-item fonts easily;
        # we append a dot indicator instead.
        for i in range(self._user_listbox.size()):
            item = self._user_listbox.get(i)
            stripped = item.strip().lstrip("● ").strip()
            if stripped == peer and "🔴" not in item:
                self._user_listbox.delete(i)
                self._user_listbox.insert(i, f"  🔴 {peer}")
                break

    def clear_highlight(self, peer: str):
        for i in range(self._user_listbox.size()):
            item = self._user_listbox.get(i)
            stripped = item.strip().lstrip("🔴● ").strip()
            if stripped == peer:
                self._user_listbox.delete(i)
                self._user_listbox.insert(i, f"  ● {peer}")
                break
