"""
client.py — ChatLink client entry point.

Architecture:
  - Main thread  : Tkinter GUI
  - after() loop : polls queue every 100ms
  - Receiver thread: blocking recv() → queue
  - Connection monitor: checks every 5s, auto-reconnects up to 5 times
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
from gui.connection_banner import ConnectionBanner


class ChatLinkApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(config.APP_TITLE)
        self.root.geometry("960x620")
        self.root.minsize(700, 480)
        self.root.configure(bg="#1e1e2e")
        self._apply_style()

        self._sock:             socket.socket | None = None
        self._queue:            queue.Queue          = queue.Queue()
        self._username:         str | None           = None
        self._receiver_started: bool                 = False
        self._server_ip:        str                  = config.SERVER_IP
        self._server_port:      int                  = config.PORT
        self._reconnect_count:  int                  = 0
        self._MAX_RECONNECT:    int                  = 5

        # Pending sent messages: mark_name -> msg bubble marker
        self._pending_marks: dict[str, tuple] = {}

        self._login_frame:   LoginFrame        | None = None
        self._main_window:   MainWindow        | None = None
        self._conn_banner:   ConnectionBanner  | None = None

        self._show_login()
        self.root.after(100, self._poll_queue)
        self.root.after(30000, self._send_ping)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    # ── style ──────────────────────────────────────────────────────────────────

    def _apply_style(self):
        from tkinter import ttk
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TEntry",
                        fieldbackground="#45475a", foreground="#cdd6f4",
                        bordercolor="#313244", lightcolor="#313244",
                        darkcolor="#313244", insertcolor="#cdd6f4")

    # ── screen switching ───────────────────────────────────────────────────────

    def _show_login(self):
        if self._conn_banner:
            self._conn_banner.pack_forget()
            self._conn_banner = None
        if self._main_window:
            self._main_window.pack_forget()
            self._main_window = None
        self._login_frame = LoginFrame(
            self.root,
            on_login=self._handle_login_click,
            on_register=self._handle_register_click,
            server_ip=config.SERVER_IP,
            port=config.PORT,
        )
        self._login_frame.pack(fill="both", expand=True)

    def _show_main(self):
        if self._login_frame:
            self._login_frame.pack_forget()
            self._login_frame = None

        # Connection banner (hidden by default, shown on disconnect)
        self._conn_banner = ConnectionBanner(self.root)
        self._conn_banner.pack(fill="x")

        self._main_window = MainWindow(
            self.root,
            username=self._username,
            on_send=self._send_private,
            on_request_history=self._request_history,
            on_read_receipt=self._send_read_receipt,
            on_delete_message=self._delete_message,
        )
        self._main_window.pack(fill="both", expand=True)
        self.root.title(f"{config.APP_TITLE}  —  {self._username}")

    # ── connection ─────────────────────────────────────────────────────────────

    def _check_internet(self) -> bool:
        """Quick check: can we reach 8.8.8.8:53 within 2 seconds?"""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(2)
            s.connect(("8.8.8.8", 53))
            s.close()
            return True
        except OSError:
            return False

    def _connect(self, ip: str, port: int) -> bool:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            sock.connect((ip, port))
            sock.settimeout(None)
            self._sock = sock
            self._server_ip   = ip
            self._server_port = port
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

    # ── send helpers ───────────────────────────────────────────────────────────

    def _send_json(self, payload: dict):
        if self._sock:
            try:
                self._sock.sendall((json.dumps(payload) + "\n").encode("utf-8"))
            except OSError:
                pass

    def _send_private(self, to: str, text: str, mark: str):
        self._send_json({"type": "private", "to": to, "text": text})
        # Store mark so we can update tick when receipt arrives
        # We use the mark name as a temporary key until msg_id arrives
        self._pending_marks[mark] = (to, mark)

    def _request_history(self, peer: str):
        self._send_json({"type": "get_history", "with": peer})

    def _send_read_receipt(self, peer: str):
        self._send_json({"type": "read_receipt", "with": peer})

    def _delete_message(self, msg_id: int, peer: str):
        self._send_json({"type": "delete_message", "msg_id": msg_id, "peer": peer})

    def _send_ping(self):
        self._send_json({"type": "ping"})
        self.root.after(30000, self._send_ping)

    # ── login / register ───────────────────────────────────────────────────────

    def _ensure_connected(self, ip: str, port: int) -> bool:
        if self._sock:
            return True
        # Internet check first
        if not self._check_internet():
            if self._login_frame:
                self._login_frame.show_error(
                    "No internet connection.\nConnect to Wi-Fi or mobile data and try again."
                )
            return False
        if self._connect(ip, port):
            return True
        if self._login_frame:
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

    # ── auto-reconnect ─────────────────────────────────────────────────────────

    def _try_reconnect(self):
        if self._reconnect_count >= self._MAX_RECONNECT:
            if self._conn_banner:
                self._conn_banner.show_error("Could not reconnect. Please restart ChatLink.")
            return
        self._reconnect_count += 1
        if self._conn_banner:
            self._conn_banner.show_warning(
                f"Connection lost — reconnecting… (attempt {self._reconnect_count}/{self._MAX_RECONNECT})"
            )
        if self._connect(self._server_ip, self._server_port):
            # Re-login automatically
            self._send_json({"type": "login",
                             "username": self._username,
                             "password": ""})   # server will reject — user must re-login
            self._reconnect_count = 0
            if self._conn_banner:
                self._conn_banner.show_success("Reconnected ✓")
        else:
            self.root.after(5000, self._try_reconnect)

    # ── queue poll ─────────────────────────────────────────────────────────────

    def _poll_queue(self):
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
                self._login_frame.show_success(msg.get("message", "Registered!"))

        elif t == "login_ok":
            self._username        = msg.get("username")
            self._reconnect_count = 0
            self._show_main()

        elif t == "error":
            if self._login_frame:
                self._login_frame.show_error(msg.get("message", "Error."))
            elif self._main_window:
                messagebox.showerror("Error", msg.get("message", "Error."))

        elif t == "all_users":
            if self._main_window:
                self._main_window.update_user_list(msg.get("users", []))

        elif t == "private":
            if self._main_window:
                self._main_window.receive_message(
                    from_user=msg.get("from", "?"),
                    text=msg.get("text", ""),
                    ts=msg.get("ts", ""),
                    offline=msg.get("offline", False),
                    msg_id=msg.get("msg_id"),
                )

        elif t == "history":
            if self._main_window:
                self._main_window.load_history(
                    peer=msg.get("with", ""),
                    messages=msg.get("messages", []),
                )

        elif t == "receipt":
            if self._main_window:
                status = msg.get("status")
                msg_id = msg.get("msg_id")
                peer   = msg.get("with")
                if msg_id and status in ("delivered", "read"):
                    self._main_window.update_receipt(msg_id, status)
                elif peer and status == "read":
                    self._main_window.update_all_read(peer)

        elif t == "message_deleted":
            if self._main_window:
                self._main_window.mark_message_deleted(msg.get("msg_id"))

        elif t == "typing":
            if self._main_window:
                self._main_window.show_typing(msg.get("from", ""))

        elif t == "offline":
            if self._main_window:
                peer = msg.get("username", "?")
                self._main_window.show_system_note(
                    peer, msg.get("message", f"{peer} is offline."))

        elif t == "pong":
            pass  # heartbeat acknowledged

        elif t == "_disconnected":
            self._receiver_started = False
            self._sock = None
            if self._main_window:
                self._try_reconnect()
            else:
                self._show_login()

    # ── close ──────────────────────────────────────────────────────────────────

    def _on_close(self):
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass
        self.root.destroy()


if __name__ == "__main__":
    ChatLinkApp()
