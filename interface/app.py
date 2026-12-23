"""
Giao diện tìm kiếm giọng nói phụ nữ tương đồng (chạy từ thư mục gốc project):
    python interface/app.py
"""

import sys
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

BG = "#f4f5f7"
CARD = "#ffffff"
TEXT = "#1f2933"
MUTED = "#616e7c"
ACCENT = "#2457c5"
ERROR = "#b42318"
WARNING = "#8a5300"
FONT = "Segoe UI"

COLUMNS = (
    ("rank", "Hạng", 60, "center"),
    ("file_name", "Tên file", 190, "w"),
    ("speaker_id", "Người nói", 110, "center"),
    ("duration", "Thời lượng", 100, "center"),
    ("similarity", "Độ tương đồng", 130, "center"),
    ("distance", "Khoảng cách", 120, "center"),
    ("status", "Trạng thái", 130, "center"),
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
        self.messages = queue.Queue()  # luồng nền gửi kết quả về luồng giao diện

        root.title("Tìm kiếm giọng nói phụ nữ")
        root.configure(bg=BG)
        scale = root.winfo_fpixels("1i") / 96  # tỉ lệ phóng to của màn hình
        self.scale = scale
        root.geometry(f"{int(940 * scale)}x{int(620 * scale)}")
        root.minsize(int(860 * scale), int(560 * scale))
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

        self.play_query_button = ttk.Button(card, text="Phát file truy vấn",
                                            command=self.play_query)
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
        self.table.bind("<<TreeviewSelect>>", lambda _: self._update_buttons())
        self.table.bind("<Double-1>", self._on_double_click)
        self.table.bind("<Return>", lambda _: self.play_result())

        # Thanh điều khiển
        bar = ttk.Frame(main)
        bar.grid(row=5, column=0, sticky="ew", pady=(12, 0))
        bar.columnconfigure(2, weight=1)
        self.play_result_button = ttk.Button(bar, text="Phát file đang chọn",
                                             command=self.play_result)
        self.play_result_button.grid(row=0, column=0)
        ttk.Button(bar, text="Dừng phát", command=self.player.stop).grid(
            row=0, column=1, padx=8)
        self.status = ttk.Label(bar, text="", foreground=MUTED)
        self.status.grid(row=0, column=2, sticky="e")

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
        self.player.stop()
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
                r["rank"], r["file_name"], r["speaker_id"], f"{r['duration']:.1f} giây",
                f"{r['similarity']:.4f}", f"{r['distance']:.4f}",
                "Phát được" if r["file_exists"] else "Không còn file"))
            self.results[row] = r

        rows = self.table.get_children()
        if rows:
            self.table.selection_set(rows[0])
            self.table.focus(rows[0])

    def _show_notice(self, text, color):
        self.notice.configure(text=text, foreground=color)

    # ---------- Phát âm thanh ----------

    def _selected_result(self):
        selection = self.table.selection()
        return self.results.get(selection[0]) if selection else None

    def _play(self, file_path):
        try:
            self.player.play(file_path)
        except Exception as e:
            self._show_notice(f"Không phát được file: {e}", ERROR)

    def play_query(self):
        if self.query_valid:
            self._play(self.query_path)

    def play_result(self):
        result = self._selected_result()
        if result and result["file_exists"]:
            self._play(result["absolute_path"])

    def _on_double_click(self, event):
        if self.table.identify_region(event.x, event.y) == "cell":
            self.play_result()

    def _update_buttons(self):
        def set_enabled(button, enabled):
            button.state(["!disabled" if enabled else "disabled"])

        result = self._selected_result()
        set_enabled(self.select_button, self.engine is not None and not self.busy)
        set_enabled(self.play_query_button, self.query_valid)
        set_enabled(self.play_result_button, bool(result and result["file_exists"]))

    def close(self):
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
