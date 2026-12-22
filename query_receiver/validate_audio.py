from pathlib import Path

import numpy as np
import librosa

ALLOWED_EXTENSIONS = {".wav", ".mp3", ".flac", ".ogg"}

# Ngưỡng lỗi: file bị từ chối
MAX_CHANNELS = 2
MIN_SAMPLE_RATE = 16000
MIN_DURATION = 10.0          # giây, bằng độ dài các đoạn trong CSDL
MIN_RMS = 0.00001            # dưới ngưỡng này xem như im lặng hoàn toàn

# Ngưỡng cảnh báo: vẫn xử lý nhưng kết quả có thể kém
LOW_VOLUME_RMS = 0.005
SILENCE_DB = 40              # khung thấp hơn đỉnh 40 dB là khoảng lặng
MAX_SILENCE_RATIO = 0.5
CLIPPING_LEVEL = 0.99
MAX_CLIPPING_RATIO = 0.01


def compute_silence_ratio(y):
    """Tỉ lệ khung có năng lượng thấp hơn khung lớn nhất SILENCE_DB dB."""
    frame_rms = librosa.feature.rms(y=y)[0]
    threshold = frame_rms.max() * 10 ** (-SILENCE_DB / 20)
    return float(np.mean(frame_rms < threshold))


def validate_audio(file_path):
    """Kiểm tra file truy vấn, trả về {valid, errors, warnings, info}."""
    path = Path(file_path)
    errors, warnings, info = [], [], {}

    def build_result():
        return {
            "valid": not errors,
            "errors": errors,
            "warnings": warnings,
            "info": info
        }

    # Tồn tại
    if not path.is_file():
        errors.append(f"File không tồn tại: {path}")
        return build_result()

    # Định dạng
    extension = path.suffix.lower()
    info["file_name"] = path.name
    info["format"] = extension
    if extension not in ALLOWED_EXTENSIONS:
        errors.append(f"Định dạng '{extension}' không được hỗ trợ, "
                      f"chỉ nhận: {', '.join(sorted(ALLOWED_EXTENSIONS))}")
        return build_result()

    # Giải mã ở tần số lấy mẫu gốc, giữ nguyên số kênh
    try:
        y, sr = librosa.load(str(path), sr=None, mono=False)
    except Exception as e:
        errors.append(f"Không đọc được file âm thanh: {e}")
        return build_result()

    if y.size == 0:
        errors.append("File âm thanh rỗng")
        return build_result()

    channels = 1 if y.ndim == 1 else y.shape[0]
    duration = y.shape[-1] / sr
    info["channels"] = channels
    info["sample_rate"] = int(sr)
    info["duration"] = duration

    # Số kênh
    if channels > MAX_CHANNELS:
        errors.append(f"File có {channels} kênh, tối đa {MAX_CHANNELS} kênh")

    # Tần số lấy mẫu
    if sr < MIN_SAMPLE_RATE:
        errors.append(f"Tần số lấy mẫu {sr} Hz, yêu cầu từ {MIN_SAMPLE_RATE} Hz")

    # Thời lượng
    if duration < MIN_DURATION:
        errors.append(f"Thời lượng {duration:.2f} giây, yêu cầu từ {MIN_DURATION:g} giây")

    # Giá trị mẫu
    if not np.all(np.isfinite(y)):
        errors.append("Tín hiệu chứa giá trị NaN hoặc Inf")
        return build_result()

    # Các kiểm tra năng lượng thực hiện trên tín hiệu mono như khi tiền xử lý
    y_mono = librosa.to_mono(y)
    rms = float(np.sqrt(np.mean(y_mono ** 2)))
    info["rms"] = rms

    # Im lặng hoàn toàn
    if rms < MIN_RMS:
        errors.append("File hoàn toàn im lặng")
        return build_result()

    # Âm lượng
    if rms < LOW_VOLUME_RMS:
        warnings.append(f"Âm lượng quá nhỏ (RMS = {rms:.5f})")

    # Khoảng lặng
    silence_ratio = compute_silence_ratio(y_mono)
    info["silence_ratio"] = silence_ratio
    if silence_ratio > MAX_SILENCE_RATIO:
        warnings.append(f"Khoảng lặng chiếm {silence_ratio:.0%} thời lượng")

    # Clipping: tính trên tín hiệu gốc vì trộn kênh có thể che mất mẫu bị cắt
    clipping_ratio = float(np.mean(np.abs(y) >= CLIPPING_LEVEL))
    info["clipping_ratio"] = clipping_ratio
    if clipping_ratio > MAX_CLIPPING_RATIO:
        warnings.append(f"Tín hiệu bị clipping ở {clipping_ratio:.1%} số mẫu")

    return build_result()
