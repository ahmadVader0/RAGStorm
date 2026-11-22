"""Baseline TF-IDF + Logistic Regression Poisoning Detector."""
from pathlib import Path
from typing import List, Optional, Union
import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score

from src.config import MODELS_DIR, SEED


class BaselineDetector:
    """Supervised baseline using n-gram TF-IDF and balanced Logistic Regression."""

    def __init__(self, max_features: int = 10000, random_state: int = SEED) -> None:
        self.max_features = max_features
        self.random_state = random_state
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=self.max_features,
            sublinear_tf=True
        )
        self.classifier = LogisticRegression(
            max_iter=1000,
            class_weight="balanced",
            random_state=self.random_state
        )
        self.threshold: float = 0.5
        self.is_fitted: bool = False

    def fit(self, train_texts: List[str], train_labels: List[int], val_texts: Optional[List[str]] = None, val_labels: Optional[List[int]] = None) -> "BaselineDetector":
        """Fit vectorizer and classifier on train, tune threshold on val."""
        X_train = self.vectorizer.fit_transform(train_texts)
        self.classifier.fit(X_train, train_labels)
        self.is_fitted = True

        if val_texts is not None and val_labels is not None and len(val_texts) > 0:
            val_probs = self.predict_proba(val_texts)
            best_thresh = 0.5
            best_f1 = -1.0
            for t in np.linspace(0.1, 0.9, 81):
                preds = (val_probs >= t).astype(int)
                score = f1_score(val_labels, preds, zero_division=0)
                if score > best_f1:
                    best_f1 = score
                    best_thresh = float(t)
            self.threshold = best_thresh
        return self

    def predict_proba(self, texts: List[str]) -> np.ndarray:
        """Return probability of being poisoned for each text."""
        if not self.is_fitted:
            raise RuntimeError("BaselineDetector is not fitted yet.")
        X = self.vectorizer.transform(texts)
        probs = self.classifier.predict_proba(X)
        return probs[:, 1]

    def predict(self, texts: List[str]) -> np.ndarray:
        """Return binary prediction using tuned threshold."""
        probs = self.predict_proba(texts)
        return (probs >= self.threshold).astype(int)

    def save(self, path: Optional[Union[str, Path]] = None) -> Path:
        """Save detector state to disk."""
        target_path = Path(path) if path else (MODELS_DIR / "baseline_detector.joblib")
        target_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"vectorizer": self.vectorizer, "classifier": self.classifier, "threshold": self.threshold}, target_path)
        return target_path

    @classmethod
    def load(cls, path: Optional[Union[str, Path]] = None) -> "BaselineDetector":
        """Load detector state from disk."""
        target_path = Path(path) if path else (MODELS_DIR / "baseline_detector.joblib")
        data = joblib.load(target_path)
        detector = cls()
        detector.vectorizer = data["vectorizer"]
        detector.classifier = data["classifier"]
        detector.threshold = data["threshold"]
        detector.is_fitted = True
        return detector
