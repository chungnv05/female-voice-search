import numpy as np
import librosa
import traceback
from pathlib import Path


def pre_emphasis(signal, coeff=0.97):
    return np.append(signal[0], signal[1:] - coeff * signal[:-1])


def extract(file_path, sr=16000, n_mfcc=24,
            frame_length_ms=25, hop_length_ms=10,
            window='hamming',
            global_mean=None, global_std=None):
    try:
        # Đọc file âm thanh
        y, _ = librosa.load(file_path, sr=sr)

        if len(y) == 0:
            raise ValueError("File âm thanh rỗng")

        # Pre-emphasis
        y = pre_emphasis(y, coeff=0.97)

        # Thiết lập kích thước frame và hop
        n_fft = int(sr * frame_length_ms / 1000)
        hop_length = int(sr * hop_length_ms / 1000)

        # Trích xuất các hệ số MFCC
        mfcc = librosa.feature.mfcc(
            y=y,
            sr=sr,
            n_mfcc=n_mfcc,
            n_fft=n_fft,
            hop_length=hop_length,
            win_length=n_fft,
            window=window
        )

        # Trích xuất Delta và Delta-Delta
        delta = librosa.feature.delta(mfcc, order=1)
        delta2 = librosa.feature.delta(mfcc, order=2)

        # Thống kê theo thời gian -> Vector 4 * n_mfcc = 96 chiều
        # Không dùng Mean của Delta và Delta-Delta: các đoạn tăng và giảm triệt tiêu
        # nhau nên giá trị luôn gần 0, chỉ đóng góp nhiễu sau chuẩn hóa Z-score
        feature_vector = np.concatenate([
            np.mean(mfcc, axis=1),
            np.std(mfcc, axis=1),
            np.std(delta, axis=1),
            np.std(delta2, axis=1)
        ])

        # Z-score Normalization
        if global_mean is not None and global_std is not None:
            global_std = np.where(global_std == 0, 1, global_std)
            feature_vector = (feature_vector - global_mean) / global_std

        return feature_vector

    except Exception as e:
        print(f"[Lỗi extract()] File: {file_path}")
        print(f"Lỗi: {str(e)}")
        traceback.print_exc()
        return None


if __name__ == "__main__":
    project_dir = Path(__file__).resolve().parent.parent
    file_path = project_dir / "dataset" / "female" / "train" / "id10007" / "id10007_001.wav"

    features = extract(str(file_path))

    if features is not None:
        print("Số chiều:", len(features))
        print("Vector MFCC:")
        print(features)

        np.savetxt(
            "mfcc_features.csv",
            features.reshape(1, -1),
            delimiter=",",
            fmt="%.6f"
        )
