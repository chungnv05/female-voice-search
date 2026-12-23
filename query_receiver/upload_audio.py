import tkinter as tk
from pathlib import Path
from tkinter import filedialog

DIALOG_TITLE = "Chọn file âm thanh truy vấn"
AUDIO_FILE_TYPES = [("File âm thanh", "*.wav *.mp3 *.flac *.ogg")]


def select_audio_file(parent=None):
    """
    Mở hộp thoại chọn file âm thanh; trả về None nếu người dùng hủy.
    parent là cửa sổ đang mở của giao diện, bỏ trống khi chạy từ dòng lệnh.
    """
    if parent is not None:
        return filedialog.askopenfilename(
            parent=parent,
            title=DIALOG_TITLE,
            filetypes=AUDIO_FILE_TYPES
        ) or None

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)  # hiện hộp thoại lên trên các cửa sổ khác
    try:
        file_path = filedialog.askopenfilename(
            parent=root,
            title=DIALOG_TITLE,
            filetypes=AUDIO_FILE_TYPES
        )
    finally:
        root.destroy()

    return file_path or None


def upload_audio(file_path=None, parent=None):
    """
    Nhận file truy vấn: dùng trực tiếp file_path nếu được truyền vào,
    ngược lại mở hộp thoại chọn file.
    Trả về đường dẫn tuyệt đối, hoặc None nếu người dùng hủy.
    """
    if file_path is None:
        file_path = select_audio_file(parent)

    if file_path is None:
        return None

    return str(Path(file_path).resolve())
