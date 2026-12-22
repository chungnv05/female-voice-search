import numpy as np
import librosa
import traceback
from pathlib import Path


def extract_spectral_rolloff(file_path, sr=16000,
                             n_fft=2048,
                             hop_length=512,
                             roll_percent=0.85):
    try:
        # Đọc file âm thanh
        y, _ = librosa.load(file_path, sr=sr)

        if len(y) == 0:
            raise ValueError("File âm thanh rỗng")

        # Tính Spectral Rolloff (ngưỡng 85% năng lượng) trên từng khung
        rolloff = librosa.feature.spectral_rolloff(
            y=y,
            sr=sr,
            n_fft=n_fft,
            hop_length=hop_length,
            roll_percent=roll_percent
        )[0]

        # Loại bỏ các giá trị không hợp lệ
        rolloff = rolloff[np.isfinite(rolloff)]

        if len(rolloff) == 0:
            raise ValueError("Không tính được Spectral Rolloff hợp lệ")

        # Trích xuất 7 đặc trưng thống kê
        mean_ro = np.mean(rolloff)
        std_ro = np.std(rolloff)
        median_ro = np.median(rolloff)
        min_ro = np.min(rolloff)
        max_ro = np.max(rolloff)
        range_ro = max_ro - min_ro
        q75_ro = np.percentile(rolloff, 75)

        # Vector Spectral Rolloff 7 chiều
        feature_vector = np.array([
            mean_ro,
            std_ro,
            median_ro,
            min_ro,
            max_ro,
            range_ro,
            q75_ro
        ])

        return feature_vector

    except Exception as e:
        print(f"[Lỗi extract_spectral_rolloff()] File: {file_path}")
        print(f"Lỗi: {str(e)}")
        traceback.print_exc()
        return None


if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent.parent
    file_path = project_dir / "dataset" / "female" / "train" / "id10007" / "id10007_001.wav"

    features = extract_spectral_rolloff(str(file_path))

    if features is not None:
        print("Số chiều vector:", len(features))
        print("\nVector đầy đủ:")
        print(features)
