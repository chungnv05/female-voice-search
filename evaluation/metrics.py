import math

METRIC_NAMES = ("P@1", "P@5", "R@5", "Hit@5", "mAP@5", "nDCG@5")


def compute_metrics(relevance, n_relevant, k=5):
    """
    Tính các chỉ số của một truy vấn.
        relevance:  danh sách True/False theo thứ hạng (True: cùng người nói)
        n_relevant: tổng số file cùng người nói có trong CSDL
    """
    relevance = [bool(r) for r in relevance[:k]]
    relevance += [False] * (k - len(relevance))
    n_hits = sum(relevance)
    n_ideal = min(n_relevant, k)

    average_precision, hits = 0.0, 0
    for rank, relevant in enumerate(relevance, start=1):
        if relevant:
            hits += 1
            average_precision += hits / rank

    dcg = sum(1 / math.log2(rank + 1) for rank, r in enumerate(relevance, start=1) if r)
    ideal_dcg = sum(1 / math.log2(rank + 1) for rank in range(1, n_ideal + 1))

    return {
        "P@1": float(relevance[0]),
        f"P@{k}": n_hits / k,
        f"R@{k}": n_hits / n_relevant if n_relevant else 0.0,
        f"Hit@{k}": float(n_hits > 0),
        f"mAP@{k}": average_precision / n_ideal if n_ideal else 0.0,
        f"nDCG@{k}": dcg / ideal_dcg if n_ideal else 0.0,
    }
