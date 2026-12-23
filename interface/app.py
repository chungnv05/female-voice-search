"""
Giao diện tìm kiếm giọng nói phụ nữ tương đồng (chạy từ thư mục gốc project):
    python interface/app.py
"""

import sys
import time
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import font, ttk

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from interface.player import AudioPlayer
from query_receiver.upload_audio import upload_audio
from search_system.search_engine import SearchEngine

TOP_K = 5
POLL_MS = 100

PLAY_TEXT = "▶ Nghe"
STOP_TEXT = "■ Dừng"
MISSING_TEXT = "Không còn file"
QUERY = "query"  # đánh dấu đang phát file truy vấn thay vì một dòng kết quả

BG = "#f4f5f7"
CARD = "#ffffff"
TEXT = "#1f2933"
MUTED = "#616e7c"
ACCENT = "#2457c5"
ERROR = "#b42318"
WARNING = "#8a5300"
FONT = "Segoe UI"

COLUMNS = (
    ("listen", "Nghe thử", 120, "center"),
    ("rank", "Hạng", 60, "center"),
    ("file_name", "Tên file", 190, "w"),
    ("speaker_id", "Người nói", 110, "center"),
    ("duration", "Thời lượng", 100, "center"),
    ("similarity", "Độ tương đồng", 130, "center"),
    ("distance", "Khoảng cách", 120, "center"),
)


class VoiceSearchApp:
    def __init__(self, root):
        self.root = root
        self.engine = None
        self.query_path = None
        self.query_valid = False
        self.results = {}  # id dòng trong bảng -> kết quả
        self.busy = False
        self.player = AudioPlayer()
        self.playing = None  # QUERY, id dòng đang phát, hoặc None
        self.play_started = 0.0
        self.play_duration = 0.0
        self.messages = queue.Queue()  # luồng nền gửi kết quả về luồng giao diện

        root.title("Tìm kiếm giọng nói phụ nữ")
        root.configure(bg=BG)
        scale = root.winfo_fpixels("1i") / 96  # tỉ lệ phóng to của màn hình
        self.scale = scale
        root.geometry(f"{int(960 * scale)}x{int(620 * scale)}")
        root.minsize(int(880 * scale), int(560 * scale))
        root.protocol("WM_DELETE_WINDOW", self.close)

        self._build_style()
        self._build_widgets()

        self._run_in_background("Đang nạp cơ sở dữ liệu...", SearchEngine, self._on_engine_ready)
        self._poll_messages()

    # ---------- Dựng giao diện ----------

    def _build_style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", background=BG, foreground=TEXT, font=(FONT, 10))
        style.configure("Card.TFrame", background=CARD)
        style.configure("Card.TLabel", background=CARD)
        style.configure("Muted.TLabel", background=CARD, foreground=MUTED)
        style.configure("Title.TLabel", font=(FONT, 17, "bold"))
        style.configure("Section.TLabel", font=(FONT, 11, "bold"))
        style.configure("QueryName.TLabel", background=CARD, font=(FONT, 11, "bold"))
        style.configure("TButton", padding=(12, 6))
        style.configure("Accent.TButton", background=ACCENT, foreground="#ffffff")
        style.map("Accent.TButton",
                  background=[("disabled", "#a9b8d9"), ("active", "#1b459f")],
                  foreground=[("disabled", "#ffffff")])
        row_height = font.Font(font=(FONT, 10)).metrics("linespace") + 14
        style.configure("Treeview", background=CARD, fieldbackground=CARD, rowheight=row_height)
        style.configure("Treeview.Heading", font=(FONT, 10, "bold"), padding=6)
        style.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor="#d9dee6",
                        bordercolor="#d9dee6", lightcolor=ACCENT, darkcolor=ACCENT)
        style.map("Treeview", background=[("selected", "#dbe6fb")],
                  foreground=[("selected", TEXT)])

    def _build_widgets(self):
        main = ttk.Frame(self.root, padding=20)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(4, weight=1)

        ttk.Label(main, text="Tìm kiếm giọng nói phụ nữ tương đồng",
                  style="Title.TLabel").grid(row=0, column=0, sticky="w")

        # File truy vấn
        card = ttk.Frame(main, style="Card.TFrame", padding=16)
        card.grid(row=1, column=0, sticky="ew", pady=(14, 0))
        card.columnconfigure(0, weight=1)

        self.query_name = ttk.Label(card, text="Chưa chọn file truy vấn",
                                    style="QueryName.TLabel")
        self.query_name.grid(row=0, column=0, sticky="w")
        self.query_info = ttk.Label(
            card, text="Nhận file .wav, .mp3, .flac, .ogg dài từ 10 giây", style="Muted.TLabel")
        self.query_info.grid(row=1, column=0, sticky="w", pady=(2, 0))

        self.play_query_button = ttk.Button(card, text=PLAY_TEXT, width=9,
                                            command=self.toggle_query)
        self.play_query_button.grid(row=0, column=1, rowspan=2, padx=(12, 8))
        self.select_button = ttk.Button(card, text="Chọn file và tìm kiếm",
                                        style="Accent.TButton", command=self.select_file)
        self.select_button.grid(row=0, column=2, rowspan=2)

        # Lỗi và cảnh báo
        self.notice = ttk.Label(main, text="", wraplength=int(880 * self.scale), justify="left")
        self.notice.grid(row=2, column=0, sticky="w", pady=(10, 0))

        # Kết quả
        ttk.Label(main, text=f"{TOP_K} file giống nhất",
                  style="Section.TLabel").grid(row=3, column=0, sticky="w", pady=(10, 6))
        self.table = ttk.Treeview(main, columns=[c[0] for c in COLUMNS],
                                  show="headings", selectmode="browse", height=TOP_K)
        for name, title, width, anchor in COLUMNS:
            self.table.heading(name, text=title, anchor=anchor)
            self.table.column(name, width=int(width * self.scale), anchor=anchor)
        self.table.grid(row=4, column=0, sticky="nsew")
        self.table.bind("<Button-1>", self._on_click)
        self.table.bind("<Double-1>", self._on_double_click)
        self.table.bind("<Motion>", self._on_motion)
        self.table.bind("<Return>", lambda _: self.toggle_result())
        self.table.bind("<space>", lambda _: self.toggle_result())

        # Thanh điều khiển
        bar = ttk.Frame(main)
        bar.grid(row=5, column=0, sticky="ew", pady=(12, 0))
        bar.columnconfigure(2, weight=1)
        self.stop_button = ttk.Button(bar, text=STOP_TEXT, width=9, command=self.stop_playback)
        self.stop_button.grid(row=0, column=0)
        self.progress = ttk.Progressbar(bar, length=int(200 * self.scale), maximum=1.0)
        self.progress.grid(row=0, column=1, padx=12)
        self.playback_label = ttk.Label(bar, text="")
        self.playback_label.grid(row=0, column=2, sticky="w")
        self.status = ttk.Label(bar, text="", foreground=MUTED)
        self.status.grid(row=0, column=3, sticky="e")

    # ---------- Chạy nền ----------

    def _run_in_background(self, status, function, callback):
        """Chạy function ở luồng khác để cửa sổ không bị treo."""
        def worker():
            try:
                message = (callback, function(), None)
            except Exception as e:
                message = (callback, None, e)
            self.messages.put(message)

        self.busy = True
        self.status.configure(text=status)
        self._update_buttons()
        threading.Thread(target=worker, daemon=True).start()

    def _poll_messages(self):
        try:
            while True:
                callback, value, error = self.messages.get_nowait()
                self.busy = False
                self.status.configure(text="")
                if error is not None:
                    self._show_notice(str(error), ERROR)
                else:
                    callback(value)
                self._update_buttons()
        except queue.Empty:
            pass
        self._update_progress()
        self.root.after(POLL_MS, self._poll_messages)

    def _on_engine_ready(self, engine):
        self.engine = engine
        self.status.configure(text=f"CSDL: {len(engine.file_ids)} file âm thanh")

    # ---------- Tìm kiếm ----------

    def select_file(self):
        file_path = upload_audio(parent=self.root)
        if file_path is not None:
            self.start_search(file_path)

    def start_search(self, file_path):
        self.stop_playback()
        self.query_path = file_path
        self.query_valid = False
        self.query_name.configure(text=Path(file_path).name)
        self.query_info.configure(text="")
        self._show_notice("", TEXT)
        self.table.delete(*self.table.get_children())
        self.results.clear()
        self._run_in_background(
            "Đang trích rút đặc trưng và tìm kiếm...",
            lambda: self.engine.search(file_path, top_k=TOP_K),
            self._show_response)

    def _show_response(self, response):
        info = response["info"]
        self.query_valid = response["valid"]
        if "duration" in info:
            channels = {1: "mono", 2: "stereo"}.get(info["channels"], f"{info['channels']} kênh")
            self.query_info.configure(
                text=f"{info['duration']:.1f} giây, {info['sample_rate']} Hz, {channels}")

        if not response["valid"]:
            self._show_notice("Không xử lý được file:\n" + "\n".join(response["errors"]), ERROR)
            return
        if response["warnings"]:
            self._show_notice("Kết quả có thể kém chính xác: "
                              + "; ".join(response["warnings"]), WARNING)

        for r in response["results"]:
            row = self.table.insert("", "end", values=(
                PLAY_TEXT if r["file_exists"] else MISSING_TEXT,
                r["rank"], r["file_name"], r["speaker_id"], f"{r['duration']:.1f} giây",
                f"{r['similarity']:.4f}", f"{r['distance']:.4f}"))
            self.results[row] = r

        rows = self.table.get_children()
        if rows:
            self.table.selection_set(rows[0])
            self.table.focus(rows[0])

    def _show_notice(self, text, color):
        self.notice.configure(text=text, foreground=color)

    # ---------- Phát âm thanh ----------

    def _play(self, target, file_path):
        """Phát file và đánh dấu target (QUERY hoặc id dòng) là đang phát."""
        self.stop_playback()
        try:
            duration = self.player.play(file_path)
        except Exception as e:
            self._show_notice(f"Không phát được file: {e}", ERROR)
            return
        if duration is None:
            return

        self.playing = target
        self.play_started = time.monotonic()
        self.play_duration = duration
        self._mark_playing(target, STOP_TEXT)
        self._update_progress()
        self._update_buttons()

    def stop_playback(self):
        if self.playing is None:
            return
        self.player.stop()
        self._mark_playing(self.playing, PLAY_TEXT)
        self.playing = None
        self.progress.configure(value=0)
        self.playback_label.configure(text="")
        self._update_buttons()

    def _mark_playing(self, target, text):
        if target == QUERY:
            self.play_query_button.configure(text=text)
        else:
            self.table.set(target, "listen", text)

    def _update_progress(self):
        """Cập nhật thanh tiến độ; tự kết thúc khi đã phát hết file."""
        if self.playing is None:
            return
        elapsed = time.monotonic() - self.play_started
        if elapsed >= self.play_duration:
            self.stop_playback()
            return
        name = (Path(self.query_path).name if self.playing == QUERY
                else self.results[self.playing]["file_name"])
        self.progress.configure(value=elapsed / self.play_duration)
        self.playback_label.configure(
            text=f"{name}  {elapsed:.0f} / {self.play_duration:.0f} giây")

    def toggle_query(self):
        """Nghe hoặc dừng file truy vấn."""
        if self.playing == QUERY:
            self.stop_playback()
        elif self.query_valid:
            self._play(QUERY, self.query_path)

    def toggle_result(self, row=None):
        """Nghe hoặc dừng một file kết quả, mặc định là dòng đang chọn."""
        if row is None:
            row = next(iter(self.table.selection()), None)
        if row is None:
            return
        if self.playing == row:
            self.stop_playback()
        elif self.results[row]["file_exists"]:
            self._play(row, self.results[row]["absolute_path"])

    def _is_listen_cell(self, event):
        return (self.table.identify_region(event.x, event.y) == "cell"
                and self.table.identify_column(event.x) == "#1")

    def _on_click(self, event):
        if self._is_listen_cell(event):
            self.toggle_result(self.table.identify_row(event.y))

    def _on_double_click(self, event):
        # Ô "Nghe thử" đã được xử lý ở lần bấm thứ nhất
        if (self.table.identify_region(event.x, event.y) == "cell"
                and not self._is_listen_cell(event)):
            self.toggle_result(self.table.identify_row(event.y))

    def _on_motion(self, event):
        self.table.configure(cursor="hand2" if self._is_listen_cell(event) else "")

    def _update_buttons(self):
        def set_enabled(button, enabled):
            button.state(["!disabled" if enabled else "disabled"])

        set_enabled(self.select_button, self.engine is not None and not self.busy)
        set_enabled(self.play_query_button, self.query_valid)
        set_enabled(self.stop_button, self.playing is not None)

    def close(self):
        self.stop_playback()
        self.player.close()
        self.root.destroy()


def enable_high_dpi():
    """Giúp chữ sắc nét trên màn hình có tỉ lệ phóng to của Windows."""
    if sys.platform == "win32":
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass


def main():
    enable_high_dpi()
    root = tk.Tk()
    VoiceSearchApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
