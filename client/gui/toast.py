"""
toast.py — in-app notification toast for ChatLink.

Shows a small popup in the bottom-right corner of the screen when a
message arrives and the chat window for that sender is not open.

Features
────────
• Slides in from the bottom (animated, 12 steps)
• Auto-dismisses after 4 seconds
• Clicking it calls the on_click(sender) callback so the caller can
  open that conversation
• Multiple toasts stack upward — each new one appears above the last
• Clicking × dismisses immediately
• Plays a soft Windows beep (winsound, stdlib — no install needed)
• Falls back silently if sound is unavailable (Linux / macOS)

Usage (from main_window.py)
────────────────────────────
    from gui.toast import ToastManager
    self._toasts = ToastManager(root_window, on_click=self._open_chat)
    # when a message arrives:
    self._toasts.show(sender="ali", preview="Hello!")
"""

import tkinter as tk
from datetime import datetime
import threading

# Sound — Windows only, fails silently on other platforms
try:
    import winsound
    _SOUND_AVAILABLE = True
except ImportError:
    _SOUND_AVAILABLE = False


# ── design constants ──────────────────────────────────────────────────────────
TOAST_W        = 300
TOAST_H        = 80
MARGIN         = 16          # gap from screen edge and between toasts
AUTO_CLOSE_MS  = 4000        # milliseconds before auto-dismiss
SLIDE_STEPS    = 12          # animation frames
SLIDE_DELAY    = 15          # ms between frames  (12 × 15 = 180 ms total)

BG_TOAST  = "#313244"
BG_CLOSE  = "#45475a"
FG_TITLE  = "#cba6f7"
FG_TEXT   = "#cdd6f4"
FG_MUTED  = "#6c7086"
FG_CLOSE  = "#cdd6f4"


class _Toast(tk.Toplevel):
    """A single toast popup window."""

    def __init__(self, root: tk.Tk, sender: str, preview: str,
                 bottom_y: int, on_click, on_done):
        """
        bottom_y  — the y-coordinate of the bottom edge of this toast
                    (caller stacks them upward)
        on_click  — called with sender when the toast body is clicked
        on_done   — called when this toast closes (so the manager can
                    remove it from the stack)
        """
        super().__init__(root)
        self._root     = root
        self._sender   = sender
        self._on_click = on_click
        self._on_done  = on_done
        self._closed   = False
        self._after_id = None

        # ── window chrome ─────────────────────────────────────────────────────
        self.overrideredirect(True)   # no title bar
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.95)
        self.configure(bg=BG_TOAST)
        self.resizable(False, False)

        # ── position: start below screen, then animate up ─────────────────────
        sw = root.winfo_screenwidth()
        sh = root.winfo_screenheight()
        self._final_x = sw - TOAST_W - MARGIN
        self._final_y = bottom_y - TOAST_H
        self._start_y = sh + 10            # just below screen edge

        self.geometry(f"{TOAST_W}x{TOAST_H}+{self._final_x}+{self._start_y}")

        # ── content ───────────────────────────────────────────────────────────
        body = tk.Frame(self, bg=BG_TOAST, cursor="hand2")
        body.place(x=0, y=0, width=TOAST_W - 28, height=TOAST_H)
        body.bind("<Button-1>", self._clicked)

        # avatar circle (first letter)
        av = tk.Label(body, text=sender[0].upper(),
                      font=("Segoe UI", 14, "bold"),
                      bg=FG_TITLE, fg="#1e1e2e",
                      width=2)
        av.place(x=12, y=18)
        av.bind("<Button-1>", self._clicked)

        # sender name
        name_lbl = tk.Label(body, text=sender,
                            font=("Segoe UI", 10, "bold"),
                            bg=BG_TOAST, fg=FG_TITLE,
                            anchor="w")
        name_lbl.place(x=52, y=14, width=200)
        name_lbl.bind("<Button-1>", self._clicked)

        # time
        ts_lbl = tk.Label(body, text=datetime.now().strftime("%H:%M"),
                          font=("Segoe UI", 8),
                          bg=BG_TOAST, fg=FG_MUTED,
                          anchor="e")
        ts_lbl.place(x=0, y=14, width=TOAST_W - 36)
        ts_lbl.bind("<Button-1>", self._clicked)

        # message preview (truncated)
        preview_text = preview if len(preview) <= 36 else preview[:33] + "…"
        prev_lbl = tk.Label(body, text=preview_text,
                            font=("Segoe UI", 10),
                            bg=BG_TOAST, fg=FG_TEXT,
                            anchor="w")
        prev_lbl.place(x=52, y=38, width=210)
        prev_lbl.bind("<Button-1>", self._clicked)

        # close button
        close_btn = tk.Label(self, text="✕",
                             font=("Segoe UI", 9),
                             bg=BG_TOAST, fg=FG_MUTED,
                             cursor="hand2")
        close_btn.place(x=TOAST_W - 22, y=6)
        close_btn.bind("<Button-1>", lambda _: self.dismiss())
        close_btn.bind("<Enter>", lambda _: close_btn.config(fg=FG_CLOSE))
        close_btn.bind("<Leave>", lambda _: close_btn.config(fg=FG_MUTED))

        # thin top accent line
        tk.Frame(self, bg=FG_TITLE, height=3).place(
            x=0, y=0, width=TOAST_W)

        # ── animate in ────────────────────────────────────────────────────────
        self._animate_in(step=0)

    # ── animation ─────────────────────────────────────────────────────────────

    def _animate_in(self, step: int):
        if self._closed:
            return
        progress = step / SLIDE_STEPS           # 0.0 → 1.0
        # ease-out: fast at start, slows near end
        eased    = 1 - (1 - progress) ** 3
        cur_y    = int(self._start_y + (self._final_y - self._start_y) * eased)
        self.geometry(f"{TOAST_W}x{TOAST_H}+{self._final_x}+{cur_y}")
        if step < SLIDE_STEPS:
            self.after(SLIDE_DELAY, self._animate_in, step + 1)
        else:
            # Fully visible — start auto-dismiss countdown
            self._after_id = self.after(AUTO_CLOSE_MS, self.dismiss)

    # ── click / dismiss ───────────────────────────────────────────────────────

    def _clicked(self, _event=None):
        self.dismiss()
        self._on_click(self._sender)

    def dismiss(self):
        if self._closed:
            return
        self._closed = True
        if self._after_id:
            self.after_cancel(self._after_id)
        try:
            self.destroy()
        except Exception:
            pass
        self._on_done(self)

    # ── geometry query ────────────────────────────────────────────────────────

    @property
    def top_y(self) -> int:
        """Current top-y of the toast (used to stack the next one above it)."""
        return self._final_y


# ═════════════════════════════════════════════════════════════════════════════
#  ToastManager — owns the stack of active toasts
# ═════════════════════════════════════════════════════════════════════════════

class ToastManager:
    """
    Create one instance per window.
    Call show(sender, preview) whenever a background message arrives.
    """

    def __init__(self, root: tk.Tk, on_click):
        self._root     = root
        self._on_click = on_click
        self._active:  list[_Toast] = []

    def show(self, sender: str, preview: str):
        """Spawn a toast. Safe to call from any thread."""
        # Schedule on the main thread so Tkinter is happy
        self._root.after(0, self._spawn, sender, preview)

    def _spawn(self, sender: str, preview: str):
        # Play sound
        _beep()

        # Flash taskbar button if window is not focused
        try:
            self._root.bell()          # Tkinter cross-platform bell
        except Exception:
            pass

        # Stack: each new toast sits above the previous ones
        margin_bottom = 16
        sh = self._root.winfo_screenheight()
        # bottom_y = screen bottom minus margin minus height of all current toasts
        bottom_y = (sh - margin_bottom
                    - sum(TOAST_H + MARGIN for _ in self._active))

        toast = _Toast(
            root=self._root,
            sender=sender,
            preview=preview,
            bottom_y=bottom_y,
            on_click=self._on_click,
            on_done=self._remove,
        )
        self._active.append(toast)

    def _remove(self, toast: _Toast):
        if toast in self._active:
            self._active.remove(toast)


# ── sound helper ──────────────────────────────────────────────────────────────

def _beep():
    """Play a soft notification sound. Never raises."""
    if not _SOUND_AVAILABLE:
        return
    try:
        # MB_ICONASTERISK = soft "information" chime
        winsound.MessageBeep(winsound.MB_ICONASTERISK)
    except Exception:
        pass
