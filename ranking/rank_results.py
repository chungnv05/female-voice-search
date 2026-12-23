import math


def rank_results(scored, top_k=5, exclude_file_ids=()):
    """
    Sắp xếp theo khoảng cách tăng dần và giữ lại top_k file đầu tiên.
    Bỏ qua các file trong exclude_file_ids và khoảng cách không hữu hạn.
    """
    excluded = set(exclude_file_ids)
    candidates = [
        item for item in scored
        if item["file_id"] not in excluded and math.isfinite(item["distance"])
    ]
    candidates.sort(key=lambda item: item["distance"])
    return [{"rank": rank, **item} for rank, item in enumerate(candidates[:top_k], start=1)]
