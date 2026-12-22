import numpy as np
import librosa
import traceback
from pathlib import Path


def extract_spectral_centroid(file_path, sr=16000,
                              n_fft=2048,
                              hop_length=512):
    try:
        # Đọc file âm thanh
        y, _ = librosa.load(file_path, sr=sr)

        if len(y) == 0:
            raise ValueError("File âm thanh rỗng")

        # Tính Spectral Centroid trên từng khung tín hiệu
        centroid = librosa.feature.spectral_centroid(
            y=y,
            sr=sr,
            n_fft=n_fft,
            hop_length=hop_length
        )[0]

        # Loại bỏ các giá trị không hợp lệ
        centroid = centroid[np.isfinite(centroid)]

        if len(centroid) == 0:
            raise ValueError("Không tính được Spectral Centroid hợp lệ")

        # Trích xuất 7 đặc trưng thống kê
        mean_sc = np.mean(centroid)
        std_sc = np.std(centroid)
        median_sc = np.median(centroid)
        min_sc = np.min(centroid)
        max_sc = np.max(centroid)
        range_sc = max_sc - min_sc
        q75_sc = np.percentile(centroid, 75)

        # Vector Spectral Centroid 7 chiều
        feature_vector = np.array([
            mean_sc,
            std_sc,
            median_sc,
            min_sc,
            max_sc,
            range_sc,
            q75_sc
        ])

        return feature_vector

    except Exception as e:
        print(f"[Lỗi extract_spectral_centroid()] File: {file_path}")
        print(f"Lỗi: {str(e)}")
        traceback.print_exc()
        return None


if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent.parent
    file_path = project_dir / "dataset" / "female" / "train" / "id10007" / "id10007_001.wav"

    features = extract_spectral_centroid(str(file_path))

    if features is not None:
        print("Số chiều vector:", len(features))
        print("\nVector đầy đủ:")
        print(features)
