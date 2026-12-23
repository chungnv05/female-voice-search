import filecmp
import shutil
from pathlib import Path

from data_retrieval.load_features import get_file_info
from extract_feature.extract_all import PROJECT_DIR
from preprocessing.process_audio import is_processed_file

# Kho âm thanh: dataset/female/<tập>/<speaker_id>/<file>
STORAGE_DIR = PROJECT_DIR / "dataset" / "female"


def resolve_path(db_path):
    """Đổi đường dẫn tương đối trong CSDL thành đường dẫn tuyệt đối."""
    return (PROJECT_DIR / db_path).resolve()


def get_audio_path(db_path):
    """Đường dẫn tuyệt đối của file trong kho, hoặc None nếu file không còn trên đĩa."""
    path = resolve_path(db_path)
    return path if path.is_file() else None


def get_audio_by_id(conn, file_id):
    """Lấy đường dẫn file theo ID; trả về None nếu không có trong CSDL hoặc trên đĩa."""
    info = get_file_info(conn, file_id)
    return get_audio_path(info["path"]) if info else None


def save_original(file_path, speaker_id, split="train", storage_dir=STORAGE_DIR):
    """
    Lưu file gốc mới vào kho và trả về đường dẫn trong kho.
    Không ghi đè file cùng tên nhưng khác nội dung, không nhận file đã tiền xử lý.
    """
    file_path = Path(file_path).resolve()
    if is_processed_file(file_path):
        raise ValueError("Đây là file đã tiền xử lý, chỉ được lưu file gốc vào kho")

    storage_dir = Path(storage_dir).resolve()
    target = (storage_dir / split / speaker_id / file_path.name).resolve()
    if target.parent.parent.parent != storage_dir:
        raise ValueError(f"Tập hoặc mã người nói không hợp lệ: {split}/{speaker_id}")

    if target.exists():
        if filecmp.cmp(file_path, target, shallow=False):
            return target
        raise FileExistsError(f"Trong kho đã có file cùng tên nhưng khác nội dung: {target}")

    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(file_path, target)
    return target
