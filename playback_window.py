"""Playback window — shows text and highlights the current word in real time.

Must only be created and manipulated from the main (tkinter) thread.
"""

import tkinter as tk
from tkinter import font as tkfont, ttk


class PlaybackWindow:
    def __init__(self, root: tk.Tk, text: str, on_cancel, tags=None,
                 on_seek=None, on_skip=None):
        self._root = root
        self._on_cancel = on_cancel
        self._closed = False
        self._on_seek = on_seek

        self.win = tk.Toplevel(root)
        self.win.title("Läser…")
        self.win.attributes("-topmost", True)
        self.win.resizable(True, False)
        self.win.protocol("WM_DELETE_WINDOW", self._cancel)
        self.win.bind("<Escape>", lambda _: self._cancel())
        self.win.after(100, self.win.focus_force)

        # Text widget
        self._base_font = tkfont.Font(family="Segoe UI", size=12)
        self._bold_font = tkfont.Font(family="Segoe UI", size=12, weight="bold")
        self._italic_font = tkfont.Font(family="Segoe UI", size=12, slant="italic")
        self._heading_font = tkfont.Font(family="Segoe UI", size=16, weight="bold")

        self._text_widget = tk.Text(
            self.win,
            wrap=tk.WORD,
            font=self._base_font,
            state=tk.DISABLED,
            relief=tk.FLAT,
            padx=12,
            pady=10,
            cursor="arrow",
            height=6,
            bg="#fdfdfd"
        )
        self._text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=(10, 4))
        if on_seek is not None:
            self._text_widget.configure(cursor="hand2")
            self._text_widget.bind("<Button-1>", self._seek_clicked)

        # Tags configuration
        self._text_widget.tag_configure("highlight", background="#FFD700", foreground="#1a1a1a")
        self._text_widget.tag_configure("bold", font=self._bold_font)
        self._text_widget.tag_configure("italic", font=self._italic_font)
        self._text_widget.tag_configure("heading", font=self._heading_font, foreground="#005a9e")

        # Button bar
        btn_frame = tk.Frame(self.win, pady=4)
        btn_frame.pack(fill=tk.X, padx=10, pady=(0, 8))

        if on_skip is not None:
            ttk.Button(btn_frame, text="← Föregående stycke",
                       command=lambda: on_skip(-1)).pack(side=tk.LEFT, padx=(0, 6))
            ttk.Button(btn_frame, text="Nästa stycke →",
                       command=lambda: on_skip(1)).pack(side=tk.LEFT)
            self.win.bind("<Alt-Left>", lambda _: on_skip(-1, "sentence"))
            self.win.bind("<Alt-Right>", lambda _: on_skip(1, "sentence"))
        if on_seek is not None:
            tk.Label(self.win, text="Klicka på ett ord för att läsa därifrån.  Alt+← / Alt+→: byt mening",
                     anchor="w").pack(fill=tk.X, padx=12, pady=(0, 6))

        cancel_btn = ttk.Button(
            btn_frame,
            text="Avbryt",
            command=self._cancel,
        )
        cancel_btn.pack(side=tk.RIGHT, ipadx=8, ipady=2)

        self._set_text(text, tags)
        self._position_window()

    # ------------------------------------------------------------------
    # Public methods — call only from main thread
    # ------------------------------------------------------------------

    def highlight_word(self, offset: int, length: int) -> None:
        """Highlight the word at character position [offset, offset+length)."""
        if self._closed:
            return
        tw = self._text_widget
        tw.tag_remove("highlight", "1.0", tk.END)
        start = f"1.0 + {offset} chars"
        end = f"1.0 + {offset + length} chars"
        tw.tag_add("highlight", start, end)
        # Ensure the current word is visible
        tw.see(start)

    def close(self) -> None:
        """Destroy the window."""
        if self._closed:
            return
        self._closed = True
        try:
            self.win.destroy()
        except tk.TclError:
            pass

    # ------------------------------------------------------------------
    # Private
    # ------------------------------------------------------------------

    def _set_text(self, text: str, tags=None) -> None:
        tw = self._text_widget
        tw.configure(state=tk.NORMAL)
        tw.delete("1.0", tk.END)
        tw.insert("1.0", text)
        
        if tags:
            for tag_name, start, end in tags:
                start_pos = f"1.0 + {start} chars"
                end_pos = f"1.0 + {end} chars"
                tw.tag_add(tag_name, start_pos, end_pos)
                
        tw.configure(state=tk.DISABLED)

    def _position_window(self) -> None:
        """Size to requested content and position near the bottom-right."""
        self.win.update_idletasks()

        win_w = max(520, self.win.winfo_reqwidth())
        win_h = max(280, self.win.winfo_reqheight())
        screen_w = self._root.winfo_screenwidth()
        screen_h = self._root.winfo_screenheight()
        x = max(0, screen_w - win_w - 40)
        y = max(0, screen_h - win_h - 80)

        self.win.minsize(win_w, win_h)
        self.win.geometry(f"{win_w}x{win_h}+{x}+{y}")

    def _cancel(self) -> None:
        self._on_cancel()

    def _seek_clicked(self, event):
        index = self._text_widget.index(f"@{event.x},{event.y}")
        count = self._text_widget.count("1.0", index, "chars")
        if self._on_seek is not None:
            self._on_seek(count[0] if count else 0)
        return "break"
