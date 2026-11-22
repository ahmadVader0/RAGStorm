"""Unsupervised Zero-Day Embedding Anomaly Detector."""
from pathlib import Path
from typing import Optional, Union
import joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import f1_score
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import MinMaxScaler

from src.config import MODELS_DIR, SEED


class EmbeddingAnomalyDetector:
    """Unsupervised anomaly detector fitting strictly on clean (label=0) embeddings."""

    def __init__(self, n_estimators: int = 200, contamination: float = 0.05, k_neighbors: int = 10, random_state: int = SEED) -> None:
        self.n_estimators = n_estimators
        self.contamination = contamination
        self.k_neighbors = k_neighbors
        self.random_state = random_state

        self.iso_forest = IsolationForest(
            n_estimators=self.n_estimators,
            contamination=self.contamination,
            random_state=self.random_state,
            n_jobs=-1
        )
        self.knn = NearestNeighbors(
            n_neighbors=self.k_neighbors,
            metric="cosine",
            n_jobs=-1
        )
        self.iso_scaler = MinMaxScaler()
        self.knn_scaler = MinMaxScaler()
        self.threshold: float = 0.5
        self.is_fitted: bool = False

    def fit(self, clean_embeddings: np.ndarray, val_embeddings: Optional[np.ndarray] = None, val_labels: Optional[np.ndarray] = None) -> "EmbeddingAnomalyDetector":
        """Fit strictly on clean training embeddings (Unsupervised/Zero-Day)."""
        # Fit Isolation Forest and k-NN on clean embeddings ONLY
        self.iso_forest.fit(clean_embeddings)
        self.knn.fit(clean_embeddings)

        # Invert decision function: lower decision_function => more anomalous => higher score
        train_iso_scores = -self.iso_forest.decision_function(clean_embeddings).reshape(-1, 1)
        self.iso_scaler.fit(train_iso_scores)

        # k-NN mean distance
        train_knn_dists, _ = self.knn.kneighbors(clean_embeddings)
        train_knn_mean = np.mean(train_knn_dists, axis=1).reshape(-1, 1)
        self.knn_scaler.fit(train_knn_mean)

        self.is_fitted = True

        # Tune threshold on validation split if provided
        if val_embeddings is not None and val_labels is not None and len(val_embeddings) > 0:
            val_scores = self.score_samples(val_embeddings)
            best_thresh = 0.5
            best_f1 = -1.0
            for t in np.linspace(0.1, 0.9, 81):
                preds = (val_scores >= t).astype(int)
                score = f1_score(val_labels, preds, zero_division=0)
                if score > best_f1:
                    best_f1 = score
                    best_thresh = float(t)
            self.threshold = best_thresh

        return self

    def score_samples(self, embeddings: np.ndarray) -> np.ndarray:
        """Compute fused anomaly risk score in [0, 1]."""
        if not self.is_fitted:
            raise RuntimeError("EmbeddingAnomalyDetector is not fitted yet.")

        # Raw scores
        raw_iso = -self.iso_forest.decision_function(embeddings).reshape(-1, 1)
        norm_iso = np.clip(self.iso_scaler.transform(raw_iso).ravel(), 0.0, 1.0)

        knn_dists, _ = self.knn.kneighbors(embeddings)
        raw_knn = np.mean(knn_dists, axis=1).reshape(-1, 1)
        norm_knn = np.clip(self.knn_scaler.transform(raw_knn).ravel(), 0.0, 1.0)

        # Fused anomaly score (balanced combination)
        fused_score = 0.5 * norm_iso + 0.5 * norm_knn
        return np.clip(fused_score, 0.0, 1.0)

    def predict(self, embeddings: np.ndarray) -> np.ndarray:
        """Predict binary anomaly flag using tuned threshold."""
        scores = self.score_samples(embeddings)
        return (scores >= self.threshold).astype(int)

    def save(self, path: Optional[Union[str, Path]] = None) -> Path:
        """Save model state to disk."""
        target_path = Path(path) if path else (MODELS_DIR / "anomaly_detector.joblib")
        target_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({
            "iso_forest": self.iso_forest,
            "knn": self.knn,
            "iso_scaler": self.iso_scaler,
            "knn_scaler": self.knn_scaler,
            "threshold": self.threshold
        }, target_path)
        return target_path

    @classmethod
    def load(cls, path: Optional[Union[str, Path]] = None) -> "EmbeddingAnomalyDetector":
        """Load model state from disk."""
        target_path = Path(path) if path else (MODELS_DIR / "anomaly_detector.joblib")
        data = joblib.load(target_path)
        detector = cls()
        detector.iso_forest = data["iso_forest"]
        detector.knn = data["knn"]
        detector.iso_scaler = data["iso_scaler"]
        detector.knn_scaler = data["knn_scaler"]
        detector.threshold = data["threshold"]
        detector.is_fitted = True
        return detector
