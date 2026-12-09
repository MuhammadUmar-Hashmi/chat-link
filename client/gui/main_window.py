"""
main_window.py — Chat UI shown after login.

Features
────────
• Sent messages   → right side, purple bubble + tick marks
• Received msgs   → left side, dark card bubble
• Date separators → Today / Yesterday / date
• Typing indicator→ peer is typing…
• Read receipts   → ✓ ✓✓ grey ✓✓ purple
• All users shown → online (🟢) and offline (⚫) in sidebar
• Delete message  → right-click a sent bubble → Delete for me
                    deleted messages show 🗑 "This message was deleted"
"""

import tkinter as tk
from tkinter import scrolledtext
from datetime import datetime, date

from gui.toast import ToastManager

C = {
    "bg":          "#1e1e2e",
    "sidebar":     "#181825",
    "card":        "#313244",
    "surface":     "#45475a",
    "accent":      "#cba6f7",
    "sent_text":   "#1e1e2e",
    "recv_bubble": "#313244",
    "recv_text":   "#cdd6f4",
    "text":        "#cdd6f4",
    "muted":       "#6c7086",
    "green":       "#a6e3a1",
    "red":         "#f38ba8",
    "yellow":      "#f9e2af",
    "blue":        "#89dceb",
    "offline_dot": "#585b70",
}


class MainWindow(tk.Frame):
    def __init__(self, master, username: str, on_send,
                 on_request_history, on_read_receipt, on_delete_message):
        super().__init__(master, bg=C["bg"])
        self.username           = username
        self._on_send           = on_send
        self._on_req_history    = on_request_history
        self._on_read_receipt   = on_read_receipt
        self._on_delete         = on_delete_message
        self._chats:            dict[str, dict] = {}
        self._active_peer:      str | None      = None
        self._unread:           dict[str, int]  = {}
        self._all_users:        list[dict]      = []   # {username, online}
        self._msg_marks:        dict[int, tuple[str, str]] = {}
        self._toasts = ToastManager(master, on_click=self._open_chat)
        self._build()

    # ── layout ────────────────────────────────────────────────────────────────

    def _build(self):
        sidebar = tk.Frame(self, bg=C["sidebar"], width=230)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="💬 ChatLink",
                 font=("Segoe UI", 14, "bold"),
                 bg=C["sidebar"], fg=C["accent"]).pack(anchor="w", padx=14, pady=(18, 0))
        tk.Label(sidebar, text=f"● {self.username}",
                 font=("Segoe UI", 9),
                 bg=C["sidebar"], fg=C["green"]).pack(anchor="w", padx=14, pady=(3, 0))

        tk.Frame(sidebar, bg=C["card"], height=1).pack(fill="x", padx=10, pady=12)
        tk.Label(sidebar, text="ALL USERS",
                 font=("Segoe UI", 8, "bold"),
                 bg=C["sidebar"], fg=C["muted"]).pack(anchor="w", padx=14, pady=(0, 6))

        list_wrap = tk.Frame(sidebar, bg=C["sidebar"])
        list_wrap.pack(fill="both", expand=True, padx=6)

        self._listbox = tk.Listbox(
            list_wrap, bg=C["sidebar"], fg=C["text"],
            selectbackground=C["card"], selectforeground=C["accent"],
            font=("Segoe UI", 11), relief="flat", bd=0,
            highlightthickness=0, activestyle="none", cursor="hand2",
        )
        self._listbox.pack(fill="both", expand=True)
        self._listbox.bind("<<ListboxSelect>>", self._on_user_click)

        self._empty_lbl = tk.Label(
            list_wrap, text="No other users yet",
            font=("Segoe UI", 9), bg=C["sidebar"], fg=C["muted"], justify="center",
        )

        self._chat_area = tk.Frame(self, bg=C["bg"])
        self._chat_area.pack(side="left", fill="both", expand=True)

        self._placeholder = tk.Label(
            self._chat_area,
            text="👈  Select someone from the list to start chatting",
            font=("Segoe UI", 12), bg=C["bg"], fg=C["muted"],
        )
        self._placeholder.place(relx=0.5, rely=0.5, anchor="center")

    # ── user list ─────────────────────────────────────────────────────────────

    def update_user_list(self, users: list[dict]):
        """
        Accepts list of {username, online} dicts.
        Online users shown first with 🟢, offline with ⚫.
        """
        self._all_users = users
        self._refresh_list()

    def _refresh_list(self):
        self._listbox.delete(0, "end")
        if not self._all_users:
            self._empty_lbl.pack(pady=10)
            return
        self._empty_lbl.pack_forget()

        # Sort: online first, then offline, both alphabetical
        online_users  = sorted([u for u in self._all_users if u["online"]],
                               key=lambda x: x["username"])
        offline_users = sorted([u for u in self._all_users if not u["online"]],
                               key=lambda x: x["username"])

        for u in online_users + offline_users:
            name   = u["username"]
            count  = self._unread.get(name, 0)
            badge  = f"  ({count})" if count > 0 else ""
            if count > 0:
                dot = "🔴"
            elif u["online"]:
                dot = "🟢"
            else:
                dot = "⚫"
            self._listbox.insert("end", f"  {dot} {name}{badge}")

    def _on_user_click(self, _=None):
        sel = self._listbox.curselection()
        if not sel:
            return
        raw   = self._listbox.get(sel[0])
        parts = raw.strip().split()
        peer  = next((p for p in parts
                      if not p.startswith("(") and p not in ("🟢", "🔴", "⚫")), None)
        if peer:
            self._open_chat(peer)

    # ── chat panels ───────────────────────────────────────────────────────────

    def _open_chat(self, peer: str):
        if self._unread.get(peer, 0):
            self._unread[peer] = 0
            self._refresh_list()
        if peer not in self._chats:
            self._create_panel(peer)
            self._on_req_history(peer)
        self._show_panel(peer)
        self._on_read_receipt(peer)

    def _create_panel(self, peer: str):
        frame = tk.Frame(self._chat_area, bg=C["bg"])

        hdr = tk.Frame(frame, bg=C["sidebar"], height=52)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        tk.Label(hdr, text=peer[0].upper(),
                 font=("Segoe UI", 13, "bold"),
                 bg=C["accent"], fg="#1e1e2e",
                 width=2).pack(side="left", padx=(14, 8), pady=10)

        name_col = tk.Frame(hdr, bg=C["sidebar"])
        name_col.pack(side="left", pady=10)
        tk.Label(name_col, text=peer,
                 font=("Segoe UI", 12, "bold"),
                 bg=C["sidebar"], fg=C["text"]).pack(anchor="w")
        status_lbl = tk.Label(name_col, text="● online",
                              font=("Segoe UI", 8),
                              bg=C["sidebar"], fg=C["green"])
        status_lbl.pack(anchor="w")

        tk.Frame(frame, bg=C["surface"], height=1).pack(fill="x")

        msg_area = tk.Text(
            frame, bg=C["bg"], fg=C["text"],
            font=("Segoe UI", 11), relief="flat", bd=0,
            wrap="word", state="disabled", padx=0, pady=8,
            insertbackground=C["text"],
            spacing1=0, spacing2=0, spacing3=6, cursor="arrow",
        )
        vsb = tk.Scrollbar(frame, orient="vertical", command=msg_area.yview)
        msg_area.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        msg_area.pack(fill="both", expand=True)

        # Tags
        msg_area.tag_config("sent_bubble",
                            background=C["accent"], foreground=C["sent_text"],
                            font=("Segoe UI", 11), justify="right",
                            lmargin1=120, lmargin2=120, rmargin=14,
                            spacing1=4, spacing3=2)
        msg_area.tag_config("sent_ts",
                            foreground=C["muted"], font=("Segoe UI", 8),
                            justify="right", rmargin=14, spacing3=2)
        msg_area.tag_config("sent_tick_grey",
                            foreground=C["muted"], font=("Segoe UI", 8),
                            justify="right", rmargin=14, spacing3=8)
        msg_area.tag_config("sent_tick_blue",
                            foreground=C["accent"], font=("Segoe UI", 8),
                            justify="right", rmargin=14, spacing3=8)
        msg_area.tag_config("recv_name",
                            foreground=C["green"], font=("Segoe UI", 9, "bold"),
                            lmargin1=14, lmargin2=14, spacing1=6, spacing3=1)
        msg_area.tag_config("recv_bubble",
                            background=C["recv_bubble"], foreground=C["recv_text"],
                            font=("Segoe UI", 11), justify="left",
                            lmargin1=14, lmargin2=14, rmargin=120,
                            spacing1=4, spacing3=2)
        msg_area.tag_config("recv_ts",
                            foreground=C["muted"], font=("Segoe UI", 8),
                            justify="left", lmargin1=14, spacing3=8)
        msg_area.tag_config("system",
                            foreground=C["muted"], font=("Segoe UI", 9, "italic"),
                            justify="center", spacing1=6, spacing3=6)
        msg_area.tag_config("deleted",
                            foreground=C["muted"], font=("Segoe UI", 10, "italic"),
                            justify="right", lmargin1=120, rmargin=14,
                            spacing1=4, spacing3=8)
        msg_area.tag_config("offline_note",
                            foreground=C["yellow"], font=("Segoe UI", 9, "italic"),
                            justify="left", lmargin1=14, lmargin2=14,
                            rmargin=120, spacing3=2)
        msg_area.tag_config("date_sep",
                            foreground=C["muted"], font=("Segoe UI", 8, "italic"),
                            justify="center", spacing1=10, spacing3=10)

        # Right-click context menu for deletion
        ctx_menu = tk.Menu(frame, tearoff=0, bg=C["card"], fg=C["text"],
                           activebackground=C["accent"], activeforeground="#1e1e2e",
                           relief="flat", bd=1)
        ctx_menu.add_command(label="🗑  Delete message",
                             command=lambda p=peer: self._delete_selected(p))

        msg_area.bind("<Button-3>", lambda e, p=peer: self._show_ctx_menu(e, p, ctx_menu))

        # Input row
        input_bar = tk.Frame(frame, bg=C["sidebar"], pady=10)
        input_bar.pack(fill="x", side="bottom")
        tk.Frame(input_bar, bg=C["surface"], height=1).pack(fill="x", pady=(0, 8))
        inner = tk.Frame(input_bar, bg=C["sidebar"])
        inner.pack(fill="x", padx=12)

        input_var = tk.StringVar()
        entry = tk.Entry(
            inner, textvariable=input_var,
            font=("Segoe UI", 11), bg=C["surface"], fg=C["text"],
            relief="flat", bd=0, insertbackground=C["text"],
            highlightthickness=2, highlightbackground=C["surface"],
            highlightcolor=C["accent"],
        )
        entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 10))

        send_btn = tk.Button(
            inner, text="Send  ➤",
            font=("Segoe UI", 10, "bold"),
            bg=C["accent"], fg="#1e1e2e",
            relief="flat", cursor="hand2", padx=16, pady=8,
            command=lambda p=peer: self._send(p),
        )
        send_btn.pack(side="right")
        send_btn.bind("<Enter>", lambda _: send_btn.config(bg="#d9b8ff"))
        send_btn.bind("<Leave>", lambda _: send_btn.config(bg=C["accent"]))
        entry.bind("<Return>", lambda _, p=peer: self._send(p))

        self._chats[peer] = {
            "frame":           frame,
            "msg_area":        msg_area,
            "input_var":       input_var,
            "entry":           entry,
            "status_lbl":      status_lbl,
            "last_date":       None,
            "typing_after":    None,
            "ctx_menu":        ctx_menu,
            "selected_msg_id": None,  # tracks which msg was right-clicked
        }

    def _show_panel(self, peer: str):
        for d in self._chats.values():
            d["frame"].pack_forget()
        self._placeholder.place_forget()
        self._chats[peer]["frame"].pack(fill="both", expand=True)
        self._active_peer = peer
        self._chats[peer]["entry"].focus_set()

    # ── context menu / delete ─────────────────────────────────────────────────

    def _show_ctx_menu(self, event, peer: str, menu: tk.Menu):
        """Show right-click menu. Only show delete for sent messages."""
        area = self._chats[peer]["msg_area"]
        # Get the index at click position
        idx  = area.index(f"@{event.x},{event.y}")
        # Check if this position has a sent tag (only sender can delete)
        tags = area.tag_names(idx)
        if "sent_bubble" in tags or "sent_ts" in tags or "sent_tick_grey" in tags or "sent_tick_blue" in tags:
            # Find the nearest msg_id by scanning marks near this position
            self._chats[peer]["selected_msg_id"] = self._find_msg_id_at(area, idx, peer)
            if self._chats[peer]["selected_msg_id"]:
                menu.tk_popup(event.x_root, event.y_root)

    def _find_msg_id_at(self, area: tk.Text, idx: str, peer: str) -> int | None:
        """Find the msg_id whose mark is closest to the clicked line."""
        click_line = int(idx.split(".")[0])
        best_id    = None
        best_dist  = 999
        for msg_id, (p, mark_name) in self._msg_marks.items():
            if p != peer:
                continue
            try:
                mark_idx  = area.index(mark_name)
                mark_line = int(mark_idx.split(".")[0])
                dist = abs(mark_line - click_line)
                if dist < best_dist:
                    best_dist = dist
                    best_id   = msg_id
            except Exception:
                pass
        return best_id if best_dist <= 4 else None

    def _delete_selected(self, peer: str):
        msg_id = self._chats[peer].get("selected_msg_id")
        if msg_id:
            self._on_delete(msg_id, peer)

    def mark_message_deleted(self, msg_id: int):
        """Replace a message bubble with the deleted placeholder."""
        if msg_id not in self._msg_marks:
            return
        peer, mark_name = self._msg_marks[msg_id]
        if peer not in self._chats:
            return
        area = self._chats[peer]["msg_area"]
        try:
            area.config(state="normal")
            # Find the bubble line (3 lines before the mark: bubble, ts, tick)
            tick_start = area.index(mark_name)
            tick_line  = int(tick_start.split(".")[0])
            # Delete bubble (3 lines) + tick line
            start = f"{tick_line - 2}.0"
            end   = f"{tick_line + 1}.0"
            area.delete(start, end)
            area.insert(start, "  🗑  This message was deleted\n", "deleted")
            area.config(state="disabled")
        except Exception:
            pass

    # ── date separator ────────────────────────────────────────────────────────

    def _maybe_draw_date(self, peer: str, ts_str: str):
        try:
            msg_date = date.fromisoformat(str(ts_str)[:10])
        except Exception:
            msg_date = date.today()
        last = self._chats[peer]["last_date"]
        if last == msg_date:
            return
        self._chats[peer]["last_date"] = msg_date
        today     = date.today()
        yesterday = date.fromordinal(today.toordinal() - 1)
        if msg_date == today:
            label = "Today"
        elif msg_date == yesterday:
            label = "Yesterday"
        else:
            label = msg_date.strftime("%d %B %Y")
        area = self._chats[peer]["msg_area"]
        area.insert("end", f"\n── {label} ──\n", "date_sep")

    # ── messaging ─────────────────────────────────────────────────────────────

    def _send(self, peer: str):
        text = self._chats[peer]["input_var"].get().strip()
        if not text:
            return
        self._chats[peer]["input_var"].set("")
        ts   = datetime.now().strftime("%H:%M")
        mark = self._draw_sent(peer, text, ts, msg_id=None)
        self._on_send(peer, text, mark)

    def receive_message(self, from_user: str, text: str,
                        ts: str = "", offline: bool = False, msg_id: int = None):
        if from_user not in self._chats:
            self._create_panel(from_user)
            self._on_req_history(from_user)
        self._draw_received(from_user, from_user, text, ts, offline)
        if self._active_peer != from_user:
            self._unread[from_user] = self._unread.get(from_user, 0) + 1
            self._refresh_list()
            preview = f"📦 {text}" if offline else text
            self._toasts.show(sender=from_user, preview=preview)
        else:
            self._on_read_receipt(from_user)

    def show_system_note(self, peer: str, note: str):
        if peer not in self._chats:
            self._create_panel(peer)
            self._on_req_history(peer)
        area = self._chats[peer]["msg_area"]
        area.config(state="normal")
        area.insert("end", f"\n  ⚠  {note}\n", "system")
        area.config(state="disabled")
        area.see("end")

    def load_history(self, peer: str, messages: list[dict]):
        if peer not in self._chats:
            self._create_panel(peer)
        area = self._chats[peer]["msg_area"]
        area.config(state="normal")
        if area.get("1.0", "end").strip():
            area.config(state="disabled")
            return
        area.config(state="disabled")
        for m in messages:
            ts      = str(m.get("ts", ""))
            text    = m.get("text", "")
            deleted = m.get("deleted", False)
            msg_id  = m.get("msg_id")
            if m.get("sent_by_me"):
                if deleted:
                    self._draw_deleted_sent(peer)
                else:
                    self._draw_sent(peer, text, ts, msg_id=msg_id, history=True)
            else:
                self._draw_received(peer, m.get("from", peer), text, ts, history=True)
        if messages:
            self._chats[peer]["msg_area"].see("end")

    # ── receipts / typing ─────────────────────────────────────────────────────

    def update_receipt(self, msg_id: int, status: str):
        if msg_id not in self._msg_marks:
            return
        peer, mark_name = self._msg_marks[msg_id]
        if peer not in self._chats:
            return
        area = self._chats[peer]["msg_area"]
        try:
            area.config(state="normal")
            start = mark_name
            end   = f"{mark_name}+1line"
            area.delete(start, end)
            if status == "delivered":
                area.insert(start, "✓✓  \n", "sent_tick_grey")
            elif status == "read":
                area.insert(start, "✓✓  \n", "sent_tick_blue")
            area.config(state="disabled")
        except Exception:
            pass

    def update_all_read(self, peer: str):
        for msg_id, (p, _) in list(self._msg_marks.items()):
            if p == peer:
                self.update_receipt(msg_id, "read")

    def show_typing(self, peer: str):
        if peer not in self._chats:
            return
        chat = self._chats[peer]
        chat["status_lbl"].config(text="✏️  typing…", fg=C["accent"])
        if chat["typing_after"]:
            try:
                self.after_cancel(chat["typing_after"])
            except Exception:
                pass
        chat["typing_after"] = self.after(3000, lambda p=peer: self._hide_typing(p))

    def _hide_typing(self, peer: str):
        if peer in self._chats:
            self._chats[peer]["status_lbl"].config(text="● online", fg=C["green"])
            self._chats[peer]["typing_after"] = None

    def update_peer_status(self, peer: str, online: bool):
        """Update the online/offline label in a chat header."""
        if peer in self._chats:
            lbl = self._chats[peer]["status_lbl"]
            if online:
                lbl.config(text="● online", fg=C["green"])
            else:
                lbl.config(text="⚫ offline", fg=C["offline_dot"])

    # ── bubble renderers ──────────────────────────────────────────────────────

    def _draw_sent(self, peer: str, text: str, ts: str = "",
                   msg_id: int = None, history: bool = False) -> str:
        area = self._chats[peer]["msg_area"]
        ts   = ts or datetime.now().strftime("%H:%M")
        self._maybe_draw_date(peer, ts if history else datetime.now().isoformat())
        area.config(state="normal")
        area.insert("end", f"  {text}  \n", "sent_bubble")
        area.insert("end", f"{ts}  \n",     "sent_ts")
        tick_text = "✓✓  \n" if history else "✓  \n"
        tick_tag  = "sent_tick_grey"
        area.insert("end", tick_text, tick_tag)
        mark_name = f"tick_{id(text)}_{str(ts).replace(':','').replace(' ','')}"
        area.mark_set(mark_name, "end-1line")
        area.mark_gravity(mark_name, "left")
        area.config(state="disabled")
        area.see("end")
        if msg_id is not None:
            self._msg_marks[msg_id] = (peer, mark_name)
        return mark_name

    def _draw_deleted_sent(self, peer: str):
        area = self._chats[peer]["msg_area"]
        area.config(state="normal")
        area.insert("end", "  🗑  This message was deleted\n", "deleted")
        area.config(state="disabled")

    def _draw_received(self, peer: str, speaker: str, text: str,
                       ts: str = "", offline: bool = False, history: bool = False):
        area = self._chats[peer]["msg_area"]
        ts   = ts or datetime.now().strftime("%H:%M")
        self._maybe_draw_date(peer, ts if history else datetime.now().isoformat())
        area.config(state="normal")
        area.insert("end", f"{speaker}\n", "recv_name")
        if offline:
            area.insert("end", f"  📦 {text}  \n", "offline_note")
        else:
            area.insert("end", f"  {text}  \n", "recv_bubble")
        area.insert("end", f"  {ts}\n", "recv_ts")
        area.config(state="disabled")
        if not history:
            area.see("end")
