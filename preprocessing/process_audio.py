import os
import tempfile
from pathlib import Path

import numpy as np
import librosa
import soundfile as sf

TARGET_SR = 16000

# Nhãn ghi vào phần chú thích của file WAV để phân biệt với file âm thanh gốc
PROCESSED_TAG = "female-voice-search:processed"


def to_pcm16(y):
    """
    Chuyển tín hiệu trong khoảng [-1, 1] sang số nguyên 16-bit.
    Dùng hệ số 32768 giống khi đọc file, nên file vốn đã đúng định dạng
    được giữ nguyên từng mẫu sau tiền xử lý.
    """
    return np.clip(np.round(y * 32768.0), -32768, 32767).astype(np.int16)


def is_processed_file(file_path):
    """Kiểm tra file có phải do process_audio() tạo ra hay không."""
    try:
        with sf.SoundFile(str(file_path)) as f:
            return f.comment == PROCESSED_TAG
    except sf.LibsndfileError:
        return False


def process_audio(input_path, output_path=None, target_sr=TARGET_SR):
    """
    Đưa file âm thanh về định dạng của dataset: WAV, mono, 16 000 Hz, PCM 16-bit.

    Nếu không truyền output_path, kết quả được ghi ra một file tạm và nơi gọi
    chịu trách nhiệm xóa sau khi dùng. Trả về đường dẫn tuyệt đối của file kết quả.
    """
    input_path = Path(input_path).resolve()

    if output_path is not None:
        output_path = Path(output_path).resolve()
        if output_path == input_path:
            raise ValueError("File kết quả không được ghi đè lên file gốc")

    # Đọc ở tần số lấy mẫu gốc, sau đó trộn các kênh thành mono
    y, sr = librosa.load(str(input_path), sr=None, mono=False)
    if y.size == 0:
        raise ValueError("File âm thanh rỗng")

    # Kiểm tra trước khi trộn kênh và resample vì librosa không nhận NaN/Inf
    if not np.all(np.isfinite(y)):
        raise ValueError("Tín hiệu chứa giá trị NaN hoặc Inf")

    y = librosa.to_mono(y)

    # Resample về tần số lấy mẫu của CSDL
    if sr != target_sr:
        y = librosa.resample(y, orig_sr=sr, target_sr=target_sr)

    # Resample có thể tạo mẫu vượt [-1, 1], cần cắt để không tràn số 16-bit
    y = np.clip(y, -1.0, 1.0)

    if output_path is None:
        fd, temp_path = tempfile.mkstemp(prefix=f"{input_path.stem}_", suffix=".wav")
        os.close(fd)
        output_path = Path(temp_path)
    else:
        output_path.parent.mkdir(parents=True, exist_ok=True)

    with sf.SoundFile(str(output_path), "w", samplerate=target_sr, channels=1,
                      format="WAV", subtype="PCM_16") as f:
        f.comment = PROCESSED_TAG
        f.write(to_pcm16(y))

    return str(output_path)
