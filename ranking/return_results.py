from data_retrieval.load_features import get_file_info, get_speaker_id
from ranking.audio_storage import get_audio_path, resolve_path


def build_results(conn, ranked):
    """
    Bổ sung thông tin file cho các kết quả đã xếp hạng để hiển thị và phát lại.
    File đã bị xóa khỏi đĩa vẫn được trả về với file_exists = False và uri = None.
    """
    results = []
    for item in ranked:
        info = get_file_info(conn, item["file_id"])
        if info is None:
            continue

        audio_path = get_audio_path(info["path"])
        results.append({
            "rank": item["rank"],
            "file_id": info["file_id"],
            "file_name": info["file_name"],
            "speaker_id": get_speaker_id(info["path"]),
            "path": info["path"],
            "absolute_path": str(resolve_path(info["path"])),
            "uri": audio_path.as_uri() if audio_path else None,
            "file_exists": audio_path is not None,
            "duration": info["duration"],
            "distance": item["distance"],
            "similarity": item["similarity"],
            "cosine_file": item["cosine_file"],
            "cosine_speaker": item["cosine_speaker"],
        })
    return results
