import hashlib

import numpy as np
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

from database.create_db import DB_PATH

LDA_MODEL_PATH = DB_PATH.with_name("lda_model.npz")


def compute_fingerprint(vectors, speakers):
    """Mã băm của dữ liệu huấn luyện, dùng để biết CSDL đã thay đổi hay chưa."""
    digest = hashlib.sha256(np.ascontiguousarray(vectors).tobytes())
    digest.update("\n".join(speakers).encode("utf-8"))
    return digest.hexdigest()


def train_lda(vectors, speakers):
    """
    Học ma trận chiếu W với nhãn là mã người nói.
    Mỗi người nói chỉ có khoảng 4 file nên dùng co rút Ledoit-Wolf để ổn định S_W.
    """
    lda = LinearDiscriminantAnalysis(solver="eigen", shrinkage="auto")
    lda.fit(vectors.astype(np.float64), speakers)
    n_components = min(len(lda.classes_) - 1, vectors.shape[1])
    return lda.scalings_[:, :n_components]


def load_or_train_lda(vectors, speakers, model_path=LDA_MODEL_PATH):
    """Đọc W đã lưu; tự huấn luyện lại nếu chưa có hoặc dữ liệu trong CSDL đã đổi."""
    fingerprint = compute_fingerprint(vectors, speakers)

    if model_path.is_file():
        with np.load(model_path) as model:
            if str(model["fingerprint"]) == fingerprint:
                return model["W"]

    W = train_lda(vectors, speakers)
    np.savez(model_path, W=W, fingerprint=fingerprint)
    return W


def project(vectors, W):
    """Chiếu vào không gian LDA: z = W^T x (mỗi hàng là một vector)."""
    return np.asarray(vectors, dtype=np.float64) @ W
