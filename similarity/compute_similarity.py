import numpy as np

BETA = 1.0  # trọng số của khoảng cách tới tâm người nói


def cosine_similarity(query, matrix):
    """Cosine giữa vector truy vấn và từng hàng của ma trận."""
    norms = np.linalg.norm(matrix, axis=1) * np.linalg.norm(query)
    return matrix @ query / np.maximum(norms, 1e-12)


def compute_centroids(projected, speakers, exclude_index=None):
    """
    Tính tâm của từng người nói trong không gian LDA.
    Nếu file truy vấn đã có trong CSDL thì không dùng nó để tính tâm,
    trừ khi đó là file duy nhất của người nói.
    Trả về (ma trận tâm, chỉ số người nói của từng file).
    """
    _, speaker_index = np.unique(speakers, return_inverse=True)
    weights = np.ones(len(speakers))
    if exclude_index is not None:
        if np.sum(speaker_index == speaker_index[exclude_index]) > 1:
            weights[exclude_index] = 0.0

    centroids = np.zeros((speaker_index.max() + 1, projected.shape[1]))
    np.add.at(centroids, speaker_index, projected * weights[:, None])
    centroids /= np.bincount(speaker_index, weights=weights)[:, None]
    return centroids, speaker_index


def compute_similarity(query, projected, file_ids, speakers, query_file_id=None, beta=BETA):
    """
    Tính khoảng cách giữa truy vấn và mọi file trong CSDL (đều đã chiếu LDA):
        D(q, x) = (1 - cos(z_q, z_x)) + beta * (1 - cos(z_q, c_s(x)))
        Similarity(q, x) = 1 / (1 + D(q, x))
    """
    exclude_index = None
    if query_file_id is not None:
        matches = np.flatnonzero(file_ids == query_file_id)
        exclude_index = matches[0] if len(matches) else None

    centroids, speaker_index = compute_centroids(projected, speakers, exclude_index)
    cos_file = cosine_similarity(query, projected)
    cos_speaker = cosine_similarity(query, centroids)[speaker_index]
    distance = (1 - cos_file) + beta * (1 - cos_speaker)

    return [
        {
            "file_id": int(file_ids[i]),
            "distance": float(distance[i]),
            "similarity": float(1 / (1 + distance[i])),
            "cosine_file": float(cos_file[i]),
            "cosine_speaker": float(cos_speaker[i]),
        }
        for i in range(len(file_ids))
    ]
