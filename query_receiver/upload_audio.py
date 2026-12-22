import tkinter as tk
from pathlib import Path
from tkinter import filedialog

AUDIO_FILE_TYPES = [("File âm thanh", "*.wav *.mp3 *.flac *.ogg")]


def select_audio_file():
    """Mở hộp thoại chọn file âm thanh; trả về None nếu người dùng hủy."""
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)  # hiện hộp thoại lên trên các cửa sổ khác
    try:
        file_path = filedialog.askopenfilename(
            parent=root,
            title="Chọn file âm thanh truy vấn",
            filetypes=AUDIO_FILE_TYPES
        )
    finally:
        root.destroy()

    return file_path or None


def upload_audio(file_path=None):
    """
    Nhận file truy vấn: dùng trực tiếp file_path nếu được truyền vào,
    ngược lại mở hộp thoại chọn file.
    Trả về đường dẫn tuyệt đối, hoặc None nếu người dùng hủy.
    """
    if file_path is None:
        file_path = select_audio_file()

    if file_path is None:
        return None

    return str(Path(file_path).resolve())
