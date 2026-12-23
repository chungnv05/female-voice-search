import os

from data_retrieval.load_features import find_file_id, load_feature_database
from database.create_db import DB_PATH, get_connection
from preprocessing.process_audio import process_audio
from query_feature.extract_query import concat_features, extract_query_features
from query_receiver.validate_audio import validate_audio
from ranking.rank_results import rank_results
from ranking.return_results import build_results
from similarity.compute_similarity import compute_similarity
from similarity.lda_model import load_or_train_lda, project


def prepare_query(file_path):
    """
    Kiểm tra, tiền xử lý và trích rút đặc trưng của file truy vấn.
    Trả về (kết quả kiểm tra, vector 117 chiều); vector là None nếu file bị từ chối.
    """
    validation = validate_audio(file_path)
    if not validation["valid"]:
        return validation, None

    processed_path = process_audio(file_path)
    try:
        vector = concat_features(extract_query_features(processed_path))
    except ValueError as e:
        validation["valid"] = False
        validation["errors"].append(str(e))
        return validation, None
    finally:
        os.remove(processed_path)

    return validation, vector


class SearchEngine:
    """Nạp dữ liệu từ CSDL một lần và phục vụ nhiều lượt truy vấn."""

    def __init__(self, db_path=DB_PATH):
        if not os.path.isfile(db_path):
            raise FileNotFoundError(
                f"Không tìm thấy CSDL {db_path}, "
                "hãy chạy extract_feature/extract_all.py trước")
        self.db_path = db_path

        conn = get_connection(db_path)
        try:
            data = load_feature_database(conn)
        finally:
            conn.close()

        self.file_ids = data["file_ids"]
        self.speakers = data["speakers"]
        self.W = load_or_train_lda(data["vectors"], data["speakers"])
        self.projected = project(data["vectors"], self.W)

    def search_vector(self, vector, top_k=5, query_file_id=None, include_self=False):
        """Xếp hạng các file trong CSDL theo vector truy vấn 117 chiều."""
        scored = compute_similarity(
            project(vector, self.W), self.projected, self.file_ids, self.speakers,
            query_file_id=query_file_id)
        exclude = () if include_self or query_file_id is None else (query_file_id,)
        return rank_results(scored, top_k=top_k, exclude_file_ids=exclude)

    def search(self, file_path, top_k=5, include_self=False):
        """
        Tìm top_k file có giọng nói tương đồng nhất với file truy vấn.
        Trả về {valid, errors, warnings, info, results}.
        """
        validation, vector = prepare_query(file_path)
        if vector is None:
            return {**validation, "results": []}

        conn = get_connection(self.db_path)
        try:
            ranked = self.search_vector(
                vector, top_k=top_k,
                query_file_id=find_file_id(conn, file_path),
                include_self=include_self)
            results = build_results(conn, ranked)
        finally:
            conn.close()

        return {**validation, "results": results}
