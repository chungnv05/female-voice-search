"""
Tìm kiếm từ dòng lệnh (chạy từ thư mục gốc project):
    python search_system/search.py                      # mở hộp thoại chọn file
    python search_system/search.py duong_dan/file.wav
    python search_system/search.py file.wav --include-self
"""

import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from query_receiver.upload_audio import upload_audio
from search_system.search_engine import SearchEngine


def main():
    parser = argparse.ArgumentParser(description="Tìm kiếm giọng nói phụ nữ tương đồng")
    parser.add_argument("file", nargs="?", help="File truy vấn, bỏ trống để mở hộp thoại")
    parser.add_argument("--top-k", type=int, default=5, help="Số kết quả trả về")
    parser.add_argument("--include-self", action="store_true",
                        help="Giữ lại chính file truy vấn nếu nó đã có trong CSDL")
    args = parser.parse_args()

    file_path = upload_audio(args.file)
    if file_path is None:
        return 0

    response = SearchEngine().search(
        file_path, top_k=args.top_k, include_self=args.include_self)

    for error in response["errors"]:
        print(f"Lỗi: {error}")
    for warning in response["warnings"]:
        print(f"Cảnh báo: {warning}")
    if not response["valid"]:
        return 1

    print(f"{'Hạng':<6}{'File':<20}{'Người nói':<12}{'Tương đồng':<12}{'Khoảng cách'}")
    for r in response["results"]:
        print(f"{r['rank']:<6}{r['file_name']:<20}{r['speaker_id']:<12}"
              f"{r['similarity']:<12.4f}{r['distance']:.4f}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
