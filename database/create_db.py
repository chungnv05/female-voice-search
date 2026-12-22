import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "voice_search.db"

# Bảng audio_files: thông tin cơ bản của từng file âm thanh
CREATE_AUDIO_FILES = """
CREATE TABLE IF NOT EXISTS audio_files (
    file_id   INTEGER PRIMARY KEY AUTOINCREMENT,   -- Khóa chính, tự tăng
    file_name TEXT    NOT NULL UNIQUE,             -- Tên file, không trùng lặp
    path      TEXT    NOT NULL,                    -- Đường dẫn lưu trữ
    duration  REAL                                 -- Thời lượng file (giây)
);
"""

# Bảng features: mỗi file có tối đa 4 bản ghi tương ứng 4 nhóm đặc trưng
CREATE_FEATURES = """
CREATE TABLE IF NOT EXISTS features (
    file_id      INTEGER NOT NULL,                 -- Khóa ngoại tới audio_files
    feature_type TEXT    NOT NULL                  -- Loại đặc trưng
        CHECK (feature_type IN ('mfcc', 'pitch',
                                'spectral_centroid', 'spectral_rolloff')),
    vector       BLOB    NOT NULL,                 -- Vector đặc trưng ban đầu (float32)
    vector_norm  BLOB,                             -- Vector sau chuẩn hóa Z-score (float32)
    extracted_at TEXT    NOT NULL                  -- Thời điểm trích xuất
        DEFAULT (datetime('now', 'localtime')),
    PRIMARY KEY (file_id, feature_type),           -- Khóa chính kép
    FOREIGN KEY (file_id) REFERENCES audio_files(file_id)
        ON DELETE CASCADE
);
"""


def get_connection(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    # SQLite mặc định tắt ràng buộc khóa ngoại, cần bật cho mỗi kết nối
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_tables(db_path=DB_PATH):
    conn = get_connection(db_path)
    try:
        conn.execute(CREATE_AUDIO_FILES)
        conn.execute(CREATE_FEATURES)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    create_tables()
    print(f"Đã tạo CSDL: {DB_PATH}")

    conn = get_connection()
    for (table,) in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%'"):
        print(f"\nBảng {table}:")
        for col in conn.execute(f"PRAGMA table_info({table})"):
            # col = (cid, name, type, notnull, default, pk)
            print(f"  {col[1]:<14} {col[2]:<8} pk={col[5]}")
    conn.close()
