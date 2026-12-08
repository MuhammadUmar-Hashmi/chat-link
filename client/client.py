"""
client.py — ChatLink client entry point.
Run directly:   python client.py
Or as the .exe built by PyInstaller.

Architecture:
  - Main thread  : Tkinter GUI
  - after() loop : polls the queue every 100ms (runs on main thread, safe for Tkinter)
  - Receiver thread: blocking recv() — puts parsed JSON into the queue
                     starts as soon as the TCP connection is made (not after login)
"""

import socket
import threading
import json
import queue
import tkinter as tk
from tkinter import messagebox

import config
from gui.login import LoginFrame
from gui.main_window import MainWindow


class ChatLinkApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(config.APP_TITLE)
        self.root.geometry("900x600")
        self.root.minsize(700, 480)
        self.root.configure(bg="#1e1e2e")
        self._apply_style()

        self._sock:        socket.socket | None = None
        self._queue:       queue.Queue          = queue.Queue()
        self._username:    str | None           = None
        self._receiver_started: bool            = False

        self._login_frame: LoginFrame | None = None
        self._main_window: MainWindow | None = None

        self._show_login()
        # Poll queue from the very start — needed to receive register/login responses
        self.root.after(100, self._poll_queue)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    # ── style ─────────────────────────────────────────────────────────────────

    def _apply_style(self):
        from tkinter import ttk
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TEntry",
                        fieldbackground="#45475a",
                        foreground="#cdd6f4",
                        bordercolor="#313244",
                        lightcolor="#313244",
                        darkcolor="#313244",
                        insertcolor="#cdd6f4")

    # ── screen switching ──────────────────────────────────────────────────────

    def _show_login(self):
        if self._main_window:
            self._main_window.pack_forget()
            self._main_window = None
        self._login_frame = LoginFrame(
            self.root,
            on_login=self._handle_login_click,
            on_register=self._handle_register_click,
            server_ip=config.SERVER_IP,
        )
        self._login_frame.pack(fill="both", expand=True)

    def _show_main(self):
        if self._login_frame:
            self._login_frame.pack_forget()
            self._login_frame = None
        self._main_window = MainWindow(
            self.root,
            username=self._username,
            on_send=self._send_private,
        )
        self._main_window.pack(fill="both", expand=True)
        self.root.title(f"{config.APP_TITLE}  —  {self._username}")

    # ── connection ────────────────────────────────────────────────────────────

    def _connect(self, ip: str, port: int = 5000) -> bool:
        """Open TCP connection and start the receiver thread."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            sock.connect((ip, port))
            sock.settimeout(None)
            self._sock = sock
            self._start_receiver()
            return True
        except (ConnectionRefusedError, TimeoutError, OSError):
            return False

    def _start_receiver(self):
        if self._receiver_started:
            return
        self._receiver_started = True
        t = threading.Thread(target=self._receiver_loop, daemon=True)
        t.start()

    def _receiver_loop(self):
        """Background thread: reads lines from socket, puts JSON into queue."""
        buffer = ""
        try:
            while True:
                chunk = self._sock.recv(config.BUFFER)
                if not chunk:
                    break
                buffer += chunk.decode("utf-8")
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    if line:
                        try:
                            self._queue.put(json.loads(line))
                        except json.JSONDecodeError:
                            pass
        except (OSError, ConnectionResetError):
            pass
        finally:
            self._queue.put({"type": "_disconnected"})

    # ── send ──────────────────────────────────────────────────────────────────

    def _send_json(self, payload: dict):
        if self._sock:
            try:
                self._sock.sendall((json.dumps(payload) + "\n").encode("utf-8"))
            except OSError:
                pass

    def _send_private(self, to: str, text: str):
        self._send_json({"type": "private", "to": to, "text": text})

    # ── login / register clicks ───────────────────────────────────────────────

    def _ensure_connected(self, ip: str, port: int = 5000) -> bool:
        """Connect if not already connected. Shows error on the login frame."""
        if self._sock:
            return True
        if self._connect(ip, port):
            return True
        self._login_frame.show_error(
            f"Cannot reach server at {ip}:{port}\n"
            "Make sure the server is running and you are on the same network."
        )
        return False

    def _handle_login_click(self, ip: str, username: str, password: str, port: int = 5000):
        if not username or not password:
            self._login_frame.show_error("Username and password are required.")
            return
        if not self._ensure_connected(ip, port):
            return
        self._send_json({"type": "login", "username": username, "password": password})

    def _handle_register_click(self, ip: str, username: str, password: str, port: int = 5000):
        if not username or not password:
            self._login_frame.show_error("Username and password are required.")
            return
        if len(password) < 4:
            self._login_frame.show_error("Password must be at least 4 characters.")
            return
        if not self._ensure_connected(ip, port):
            return
        self._send_json({"type": "register", "username": username, "password": password})

    # ── queue poll ────────────────────────────────────────────────────────────

    def _poll_queue(self):
        """Runs on the main thread every 100ms. Safe to update Tkinter here."""
        try:
            while True:
                msg = self._queue.get_nowait()
                self._dispatch(msg)
        except queue.Empty:
            pass
        self.root.after(100, self._poll_queue)

    def _dispatch(self, msg: dict):
        t = msg.get("type")

        if t == "register_ok":
            if self._login_frame:
                self._login_frame.show_success(msg.get("message", "Registered! Now log in."))

        elif t == "login_ok":
            self._username = msg.get("username")
            self._show_main()

        elif t == "error":
            if self._login_frame:
                self._login_frame.show_error(msg.get("message", "Error."))
            elif self._main_window:
                messagebox.showerror("Error", msg.get("message", "Error."))

        elif t == "users":
            if self._main_window:
                self._main_window.update_user_list(msg.get("online", []))

        elif t == "private":
            if self._main_window:
                self._main_window.receive_message(
                    from_user=msg.get("from", "?"),
                    text=msg.get("text", ""),
                    ts=msg.get("ts", ""),
                    offline=msg.get("offline", False),
                )

        elif t == "offline":
            if self._main_window:
                peer = msg.get("username", "?")
                self._main_window.show_system_note(peer, msg.get("message", f"{peer} is offline."))

        elif t == "_disconnected":
            self._receiver_started = False
            self._sock = None
            if self._main_window:
                messagebox.showerror(
                    "Connection Lost",
                    "Lost connection to the server.\nPlease restart ChatLink."
                )
            self._show_login()

    # ── close ─────────────────────────────────────────────────────────────────

    def _on_close(self):
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass
        self.root.destroy()


if __name__ == "__main__":
    ChatLinkApp()
