import numpy as np
import librosa
import traceback
from pathlib import Path

def extract_pitch(file_path, sr=16000,
                  frame_length=1024,
                  hop_length=160,
                  fmin=65,
                  fmax=500):
    try:
        # Đọc file âm thanh
        y, _ = librosa.load(file_path, sr=sr)

        if len(y) == 0:
            raise ValueError("File âm thanh rỗng")

        # Ước lượng F0 bằng thuật toán pYIN
        f0, voiced_flag, voiced_probs = librosa.pyin(
            y,
            sr=sr,
            fmin=fmin,
            fmax=fmax,
            frame_length=frame_length,
            hop_length=hop_length
        )

        # Lấy các giá trị F0 tại frame có tiếng nói hữu thanh
        voiced_f0 = f0[voiced_flag & ~np.isnan(f0)]

        if len(voiced_f0) == 0:
            raise ValueError("Không tìm thấy F0 hợp lệ")

        # Trích xuất 7 đặc trưng thống kê
        mean_f0 = np.mean(voiced_f0)
        std_f0 = np.std(voiced_f0)
        median_f0 = np.median(voiced_f0)
        min_f0 = np.min(voiced_f0)
        max_f0 = np.max(voiced_f0)
        range_f0 = max_f0 - min_f0
        voiced_ratio = np.mean(voiced_flag)

        # Vector F0 7 chiều
        feature_vector = np.array([
            mean_f0,
            std_f0,
            median_f0,
            min_f0,
            max_f0,
            range_f0,
            voiced_ratio
        ])

        return feature_vector

    except Exception as e:
        print(f"[Lỗi extract_pitch()] File: {file_path}")
        print(f"Lỗi: {str(e)}")
        traceback.print_exc()
        return None

if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent.parent
    file_path = project_dir / "dataset" / "female" / "train" / "id10007" / "id10007_001.wav"

    features = extract_pitch(str(file_path))