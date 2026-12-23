import os
import sys
import webbrowser
from pathlib import Path

import soundfile as sf

from preprocessing.process_audio import process_audio

if sys.platform == "win32":
    import winsound
else:
    winsound = None


class AudioPlayer:
    """Phát file âm thanh; file không phải WAV PCM 16-bit được chuyển đổi trước khi phát."""

    def __init__(self):
        self._converted = {}  # file gốc -> file tạm phát được

    def _get_playable(self, file_path):
        info = sf.info(file_path)
        if info.format == "WAV" and info.subtype == "PCM_16":
            return file_path
        if file_path not in self._converted:
            self._converted[file_path] = process_audio(file_path)
        return self._converted[file_path]

    def play(self, file_path):
        """
        Phát file, thay cho file đang phát nếu có. Trả về thời lượng (giây),
        hoặc None nếu mở bằng trình phát của hệ thống nên không theo dõi được.
        """
        file_path = str(file_path)
        if winsound is None:
            webbrowser.open(Path(file_path).as_uri())  # dùng trình phát của hệ thống
            return None
        playable = self._get_playable(file_path)
        winsound.PlaySound(
            playable, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        return sf.info(playable).duration

    def stop(self):
        if winsound is not None:
            winsound.PlaySound(None, 0)

    def close(self):
        """Dừng phát và xóa các file tạm."""
        self.stop()
        for temp_path in self._converted.values():
            if os.path.exists(temp_path):
                os.remove(temp_path)
        self._converted.clear()
