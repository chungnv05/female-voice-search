"""
Trích rút đặc trưng cho toàn bộ file âm thanh trong dataset/female/train
và lưu vào CSDL SQLite (bảng audio_files và features).

Quy trình:
    1. Với mỗi file .wav, trích rút 4 nhóm đặc trưng: MFCC (96), Pitch (7),
       Spectral Centroid (7), Spectral Rolloff (7).
    2. Lưu thông tin file vào bảng audio_files và vector gốc vào bảng features.
    3. Chuẩn hóa Z-score riêng cho từng nhóm đặc trưng trên toàn bộ tập train,
       cập nhật cột vector_norm và lưu tham số chuẩn hóa ra database/norm_params.npz.

Cách chạy (từ thư mục gốc project):
    python extract_feature/extract_all.py
"""

import os
import sys
from datetime import datetime
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import librosa

FEATURE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = FEATURE_DIR.parent
sys.path.insert(0, str(PROJECT_DIR))
sys.path.insert(0, str(FEATURE_DIR))

from mfcc import extract as extract_mfcc
from pitch import extract_pitch
from spectral_centroid import extract_spectral_centroid
from spectral_rolloff import extract_spectral_rolloff
from database.create_db import DB_PATH, create_tables, get_connection

DATA_DIR = PROJECT_DIR / "dataset" / "female" / "train"
NORM_PARAMS_PATH = DB_PATH.with_name("norm_params.npz")

# Loại đặc trưng -> (hàm trích rút, số chiều)
EXTRACTORS = {
    "mfcc": (extract_mfcc, 96),
    "pitch": (extract_pitch, 7),
    "spectral_centroid": (extract_spectral_centroid, 7),
    "spectral_rolloff": (extract_spectral_rolloff, 7),
}


def to_blob(vector):
    return np.asarray(vector, dtype=np.float32).tobytes()


def from_blob(blob):
    return np.frombuffer(blob, dtype=np.float32)


def process_file(file_path):
    """Trích rút 4 nhóm đặc trưng của một file; trả về None nếu lỗi."""
    file_path = Path(file_path)
    try:
        duration = librosa.get_duration(path=str(file_path))

        features = {}
        for feature_type, (extractor, dim) in EXTRACTORS.items():
            vector = extractor(str(file_path))
            if vector is None:
                return None
            vector = np.asarray(vector, dtype=np.float32)
            if vector.shape != (dim,) or not np.all(np.isfinite(vector)):
                return None
            features[feature_type] = vector

        return {"file": file_path, "duration": duration, "features": features}

    except Exception:
        return None


def save_result(conn, result):
    """Lưu thông tin file và 4 vector gốc vào CSDL."""
    file_path = result["file"]
    rel_path = file_path.relative_to(PROJECT_DIR).as_posix()
    extracted_at = datetime.now().isoformat(sep=" ", timespec="seconds")

    conn.execute(
        """
        INSERT INTO audio_files (file_name, path, duration)
        VALUES (?, ?, ?)
        ON CONFLICT(file_name) DO UPDATE SET
            path = excluded.path,
            duration = excluded.duration
        """,
        (file_path.name, rel_path, result["duration"]),
    )
    file_id = conn.execute(
        "SELECT file_id FROM audio_files WHERE file_name = ?", (file_path.name,)
    ).fetchone()[0]

    for feature_type, vector in result["features"].items():
        conn.execute(
            """
            INSERT OR REPLACE INTO features
                (file_id, feature_type, vector, vector_norm, extracted_at)
            VALUES (?, ?, ?, NULL, ?)
            """,
            (file_id, feature_type, to_blob(vector), extracted_at),
        )
    conn.commit()


def normalize_features(conn, params_path=NORM_PARAMS_PATH):
    """Chuẩn hóa Z-score riêng cho từng nhóm đặc trưng trên toàn bộ tập train."""
    params = {}
    for feature_type in EXTRACTORS:
        rows = conn.execute(
            "SELECT file_id, vector FROM features WHERE feature_type = ?",
            (feature_type,),
        ).fetchall()
        if not rows:
            continue

        file_ids = [file_id for file_id, _ in rows]
        matrix = np.vstack([from_blob(blob) for _, blob in rows]).astype(np.float64)

        mean = matrix.mean(axis=0)
        std = matrix.std(axis=0)
        std = np.where(std == 0, 1.0, std)  # tránh chia cho 0
        normed = (matrix - mean) / std

        conn.executemany(
            "UPDATE features SET vector_norm = ? WHERE file_id = ? AND feature_type = ?",
            [(to_blob(v), fid, feature_type) for fid, v in zip(file_ids, normed)],
        )
        params[f"{feature_type}_mean"] = mean.astype(np.float32)
        params[f"{feature_type}_std"] = std.astype(np.float32)

    conn.commit()
    np.savez(params_path, **params)


def main():
    files = sorted(DATA_DIR.rglob("*.wav"))

    create_tables()
    conn = get_connection()

    workers = max(1, (os.cpu_count() or 2) - 1)
    with ProcessPoolExecutor(max_workers=workers) as executor:
        for result in executor.map(process_file, files):
            if result is not None:
                save_result(conn, result)

    normalize_features(conn)
    conn.close()


if __name__ == "__main__":
    main()
