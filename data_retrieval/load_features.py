from pathlib import Path, PurePosixPath

import numpy as np

from extract_feature.extract_all import EXTRACTORS, PROJECT_DIR, from_blob


def get_speaker_id(path):
    """Mã người nói là tên thư mục chứa file: .../<speaker_id>/<file>."""
    return PurePosixPath(path).parent.name


def load_feature_database(conn):
    """
    Lấy vector đã chuẩn hóa và thông tin của các file có đủ 4 nhóm đặc trưng.

    Trả về dict gồm các mảng cùng thứ tự:
        file_ids: (N,)      speakers: (N,)      vectors: (N, 117)
    """
    rows = conn.execute(
        """
        SELECT a.file_id, a.path, f.feature_type, f.vector_norm
        FROM audio_files a JOIN features f ON a.file_id = f.file_id
        WHERE f.vector_norm IS NOT NULL
        ORDER BY a.file_id
        """
    ).fetchall()

    paths, features = {}, {}
    for file_id, path, feature_type, blob in rows:
        paths[file_id] = path
        features.setdefault(file_id, {})[feature_type] = from_blob(blob)

    file_ids = [fid for fid, f in features.items() if len(f) == len(EXTRACTORS)]
    if not file_ids:
        raise ValueError("CSDL chưa có đặc trưng, hãy chạy extract_feature/extract_all.py trước")

    return {
        "file_ids": np.array(file_ids),
        "speakers": np.array([get_speaker_id(paths[fid]) for fid in file_ids]),
        "vectors": np.vstack([
            np.concatenate([features[fid][feature_type] for feature_type in EXTRACTORS])
            for fid in file_ids
        ]),
    }


def get_file_info(conn, file_id):
    """Lấy thông tin một file từ bảng audio_files; trả về None nếu không có."""
    row = conn.execute(
        "SELECT file_id, file_name, path, duration FROM audio_files WHERE file_id = ?",
        (int(file_id),),
    ).fetchone()
    if row is None:
        return None
    return dict(zip(("file_id", "file_name", "path", "duration"), row))


def find_file_id(conn, file_path):
    """Tìm file_id theo đường dẫn; trả về None nếu file chưa có trong CSDL."""
    file_path = Path(file_path).resolve()
    if not file_path.is_relative_to(PROJECT_DIR):
        return None
    row = conn.execute(
        "SELECT file_id FROM audio_files WHERE path = ?",
        (file_path.relative_to(PROJECT_DIR).as_posix(),),
    ).fetchone()
    return row[0] if row else None
