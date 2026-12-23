import numpy as np

from extract_feature.extract_all import EXTRACTORS, NORM_PARAMS_PATH, process_file


def load_norm_params(params_path=NORM_PARAMS_PATH):
    """Đọc mean và std của từng nhóm đặc trưng, đã tính trên tập train."""
    if not params_path.is_file():
        raise FileNotFoundError(
            f"Không tìm thấy {params_path}, hãy chạy extract_feature/extract_all.py trước")

    with np.load(params_path) as params:
        return {
            feature_type: (params[f"{feature_type}_mean"], params[f"{feature_type}_std"])
            for feature_type in EXTRACTORS
        }


def extract_query_features(processed_path, norm_params=None):
    """
    Trích rút 4 nhóm đặc trưng của file truy vấn đã tiền xử lý, bằng đúng các hàm
    đã dùng cho tập train, rồi chuẩn hóa Z-score theo mean và std của tập train.
    Trả về dict: loại đặc trưng -> vector đã chuẩn hóa.
    """
    if norm_params is None:
        norm_params = load_norm_params()

    result = process_file(processed_path)
    if result is None:
        raise ValueError("Không trích rút được đặc trưng, file có thể không chứa giọng nói")

    normalized = {}
    for feature_type, vector in result["features"].items():
        mean, std = norm_params[feature_type]
        normalized[feature_type] = (vector - mean) / std
    return normalized


def concat_features(features):
    """Nối 4 vector đặc trưng thành một vector 117 chiều theo thứ tự cố định."""
    return np.concatenate([features[feature_type] for feature_type in EXTRACTORS])
