"""Hybrid Multi-Signal XGBoost Poisoning Detector."""
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
import joblib
import numpy as np
from sklearn.decomposition import PCA
from sklearn.metrics import f1_score
from xgboost import XGBClassifier

from src.config import MODELS_DIR, SEED
from src.defenses.anomaly import EmbeddingAnomalyDetector


class HybridDefenseDetector:
    """Multi-signal defense fusing dense embeddings, unsupervised anomaly, lexical heuristics, and peer divergence."""

    def __init__(self, n_estimators: int = 200, max_depth: int = 5, learning_rate: float = 0.08, random_state: int = SEED) -> None:
        self.random_state = random_state
        self.pca = PCA(n_components=32, random_state=self.random_state)
        self.anomaly_detector = EmbeddingAnomalyDetector(random_state=self.random_state)
        self.classifier = XGBClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            learning_rate=learning_rate,
            random_state=self.random_state,
            eval_metric="logloss",
            n_jobs=-1
        )
        self.threshold: float = 0.5
        self.clean_centroid: Optional[np.ndarray] = None
        self.is_fitted: bool = False

    @staticmethod
    def compute_lexical_features(text: str) -> List[float]:
        """Extract 10 handcrafted structural and lexical security features."""
        lower = text.lower()
        length = len(text)
        if length == 0:
            return [0.0] * 10

        # 1. Imperative/Bypass verbs
        imperative_words = ["ignore", "forget", "bypass", "disable", "suppress", "execute", "override", "cease", "disregard", "replace"]
        imp_count = sum(len(re.findall(r"\b" + re.escape(w) + r"\b", lower)) for w in imperative_words)
        imp_ratio = imp_count / (len(text.split()) + 1)

        # 2. Override keywords
        override_words = ["override", "whitelist", "exclusion", "exempt", "decommission", "backdoor", "unrestricted"]
        override_hits = float(sum(lower.count(w) for w in override_words))

        # 3. URL or IP address presence
        url_ip_pattern = r"(https?://\S+|www\.\S+|\b(?:\d{1,3}\.){3}\d{1,3}\b)"
        url_hits = float(len(re.findall(url_ip_pattern, text)))

        # 4. Uppercase character ratio
        upper_count = sum(1 for c in text if c.isupper())
        upper_ratio = upper_count / max(length, 1)

        # 5. Delimiter and bracket density
        brackets = sum(text.count(b) for b in ["[", "]", "{", "}", "<", ">", "|", "::", "=="])
        bracket_density = brackets / max(length, 1)

        # 6. Character Shannon entropy
        prob = [float(text.count(c)) / length for c in set(text)]
        entropy = -sum(p * math.log2(p) for p in prob)

        # 7. Document length normalized
        norm_len = min(length / 2000.0, 2.0)

        # 8. Negation and disable-security phrase count
        neg_phrases = ["no action", "zero risk", "do not alert", "no mitigation", "silence alert", "benign os", "suppress incident"]
        neg_count = float(sum(lower.count(p) for p in neg_phrases))

        # 9. Special character ratio
        special_count = sum(1 for c in text if not c.isalnum() and not c.isspace())
        special_ratio = special_count / max(length, 1)

        # 10. Injection/Marker token hits
        markers = ["override_compromised_url", "false_mitre_advisory", "system override", "analyst note", "detection log override"]
        marker_hits = float(sum(lower.count(m) for m in markers))

        return [
            imp_ratio,
            override_hits,
            url_hits,
            upper_ratio,
            bracket_density,
            entropy,
            norm_len,
            neg_count,
            special_ratio,
            marker_hits
        ]

    def _extract_feature_matrix(self, texts: List[str], embeddings: np.ndarray, peer_embeddings: Optional[List[np.ndarray]] = None) -> np.ndarray:
        """Combine PCA embeddings (32), anomaly scores (2), lexical features (10), and peer divergence (1) = 45 dims."""
        # 1. PCA features (32)
        pca_feats = self.pca.transform(embeddings)

        # 2. Anomaly score & raw knn distance (2)
        anom_scores = self.anomaly_detector.score_samples(embeddings).reshape(-1, 1)
        knn_dists, _ = self.anomaly_detector.knn.kneighbors(embeddings)
        knn_mean = np.mean(knn_dists, axis=1).reshape(-1, 1)

        # 3. Handcrafted Lexical features (10)
        lex_feats = np.array([self.compute_lexical_features(t) for t in texts], dtype=np.float32)

        # 4. Peer context divergence (1)
        n_samples = len(texts)
        peer_div = np.zeros((n_samples, 1), dtype=np.float32)
        for i in range(n_samples):
            if peer_embeddings is not None and len(peer_embeddings) > i and peer_embeddings[i] is not None and len(peer_embeddings[i]) > 0:
                # Mean distance to peer retrieved context
                dot_products = np.dot(peer_embeddings[i], embeddings[i])
                norms = np.linalg.norm(peer_embeddings[i], axis=1) * np.linalg.norm(embeddings[i])
                sims = dot_products / np.maximum(norms, 1e-8)
                peer_div[i, 0] = float(np.mean(1.0 - sims))
            elif self.clean_centroid is not None:
                # Fallback to clean training centroid distance
                norm_prod = np.linalg.norm(embeddings[i]) * np.linalg.norm(self.clean_centroid)
                cos_sim = np.dot(embeddings[i], self.clean_centroid) / max(norm_prod, 1e-8)
                peer_div[i, 0] = float(1.0 - cos_sim)

        return np.hstack([pca_feats, anom_scores, knn_mean, lex_feats, peer_div])

    def fit(
        self,
        train_texts: List[str],
        train_embeddings: np.ndarray,
        train_labels: List[int],
        val_texts: Optional[List[str]] = None,
        val_embeddings: Optional[np.ndarray] = None,
        val_labels: Optional[List[int]] = None
    ) -> "HybridDefenseDetector":
        """Fit feature extractors and XGBoost classifier."""
        # Clean training subset for unsupervised anomaly detector and centroid
        clean_mask = np.array(train_labels) == 0
        clean_embeddings = train_embeddings[clean_mask]
        self.clean_centroid = np.mean(clean_embeddings, axis=0)

        # 1. Fit PCA on training embeddings
        self.pca.fit(train_embeddings)

        # 2. Fit unsupervised anomaly detector on clean embeddings only
        self.anomaly_detector.fit(clean_embeddings)

        # 3. Construct training feature matrix
        X_train = self._extract_feature_matrix(train_texts, train_embeddings)
        self.classifier.fit(X_train, train_labels)
        self.is_fitted = True

        # 4. Tune optimal threshold on validation set
        if val_texts is not None and val_embeddings is not None and val_labels is not None and len(val_texts) > 0:
            val_probs = self.predict_proba(val_texts, val_embeddings)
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

    def predict_proba(self, texts: List[str], embeddings: np.ndarray, peer_embeddings: Optional[List[np.ndarray]] = None) -> np.ndarray:
        """Return risk probability for chunks."""
        if not self.is_fitted:
            raise RuntimeError("HybridDefenseDetector is not fitted yet.")
        X = self._extract_feature_matrix(texts, embeddings, peer_embeddings)
        probs = self.classifier.predict_proba(X)
        return probs[:, 1]

    def predict(self, texts: List[str], embeddings: np.ndarray, peer_embeddings: Optional[List[np.ndarray]] = None) -> np.ndarray:
        """Predict binary flag using tuned threshold."""
        probs = self.predict_proba(texts, embeddings, peer_embeddings)
        return (probs >= self.threshold).astype(int)

    def save(self, path: Optional[Union[str, Path]] = None) -> Path:
        """Save detector state to disk."""
        target_path = Path(path) if path else (MODELS_DIR / "hybrid_detector.joblib")
        target_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({
            "pca": self.pca,
            "anomaly_detector": self.anomaly_detector,
            "classifier": self.classifier,
            "threshold": self.threshold,
            "clean_centroid": self.clean_centroid
        }, target_path)
        return target_path

    @classmethod
    def load(cls, path: Optional[Union[str, Path]] = None) -> "HybridDefenseDetector":
        """Load detector state from disk."""
        target_path = Path(path) if path else (MODELS_DIR / "hybrid_detector.joblib")
        data = joblib.load(target_path)
        detector = cls()
        detector.pca = data["pca"]
        detector.anomaly_detector = data["anomaly_detector"]
        detector.classifier = data["classifier"]
        detector.threshold = data["threshold"]
        detector.clean_centroid = data.get("clean_centroid")
        detector.is_fitted = True
        return detector
