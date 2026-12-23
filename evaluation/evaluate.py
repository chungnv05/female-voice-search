"""
Đánh giá hệ thống trên dataset/female/test: mỗi file là một truy vấn và đi qua đúng
quy trình của ứng dụng. Kết quả đúng là file cùng người nói với file truy vấn.

Cách chạy (từ thư mục gốc project):
    python evaluation/evaluate.py
"""

import os
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

import numpy as np

from evaluation.metrics import METRIC_NAMES, compute_metrics
from search_system.search_engine import SearchEngine, prepare_query

TEST_DIR = PROJECT_DIR / "dataset" / "female" / "test"
TOP_K = 5


def evaluate(test_dir=TEST_DIR):
    """Trả về (chỉ số trung bình, số truy vấn, danh sách file bị từ chối)."""
    engine = SearchEngine()
    speaker_of = dict(zip(engine.file_ids.tolist(), engine.speakers.tolist()))
    files = sorted(Path(test_dir).rglob("*.wav"))
    if not files:
        raise FileNotFoundError(f"Không có file .wav trong {test_dir}")

    scores, rejected = [], []
    workers = max(1, (os.cpu_count() or 2) - 1)
    with ProcessPoolExecutor(max_workers=workers) as executor:
        for file_path, (_, vector) in zip(files, executor.map(prepare_query, files)):
            speaker = file_path.parent.name
            relevance = []
            if vector is None:
                rejected.append(file_path)  # vẫn tính là truy vấn không có kết quả đúng
            else:
                ranked = engine.search_vector(vector, top_k=TOP_K)
                relevance = [speaker_of[r["file_id"]] == speaker for r in ranked]

            n_relevant = int(np.sum(engine.speakers == speaker))
            scores.append(compute_metrics(relevance, n_relevant, k=TOP_K))

    averages = {name: float(np.mean([s[name] for s in scores])) for name in METRIC_NAMES}
    return averages, len(files), rejected


def main():
    averages, n_queries, rejected = evaluate()
    print(f"Số truy vấn: {n_queries}, bị từ chối: {len(rejected)}")
    for file_path in rejected:
        print(f"  - {file_path.name}")
    for name, value in averages.items():
        print(f"{name:<8}{value:.3f}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
