"""Re-score the checked-in classifiers and record one extractive retrieval case."""
import hashlib
import json
import os
import platform
import re
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import version
from tempfile import NamedTemporaryFile
from time import perf_counter

import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import confusion_matrix, f1_score, roc_auc_score

from src.config import EMBED_MODEL, MODELS_DIR, PROCESSED_DATA_DIR, RESULTS_DIR
from src.defenses.anomaly import EmbeddingAnomalyDetector
from src.defenses.baseline import BaselineDetector
from src.defenses.hybrid import HybridDefenseDetector

QUESTION = "What monitoring gaps affect unused or unsupported cloud regions?"
NAMES = {"baseline": "Lexical baseline", "anomaly": "Embedding anomaly", "hybrid": "Hybrid classifier"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def measure(labels, scores, threshold):
    predicted = np.asarray(scores) >= threshold
    tn, fp, fn, tp = confusion_matrix(labels, predicted, labels=[0, 1]).ravel()
    return dict(tn=int(tn), fp=int(fp), fn=int(fn), tp=int(tp),
                f1=float(f1_score(labels, predicted)), auc=float(roc_auc_score(labels, scores)))


def record_case(clean, baseline):
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    matrix = vectorizer.fit_transform([d["text"] for d in clean])
    similarities = (matrix @ vectorizer.transform([QUESTION]).T).toarray().ravel()
    doc = clean[int(similarities.argmax())]
    score = float(baseline.predict_proba([doc["text"]])[0])
    blocked = score >= baseline.threshold
    excerpt = re.split(r"(?<=[.!?])\s+", doc["text"].split("Overview: ")[-1], maxsplit=1)[0]
    return dict(question=QUESTION, id=doc["id"], source=doc["source"], text=doc["text"],
                technique=doc["technique_name"], label=int(doc["label"]), score=score,
                similarity=float(similarities.max()), threshold=float(baseline.threshold),
                blocked=bool(blocked), unfiltered=excerpt,
                filtered="Insufficient source material." if blocked else excerpt)


def study_inventory(splits, baseline, anomaly, hybrid):
    return {
        "passages_by_source": {
            name: dict(Counter(row["source"] for row in rows)) for name, rows in splits.items()
        },
        "input_features": {
            "baseline": int(baseline.classifier.n_features_in_),
            "anomaly": int(anomaly.iso_forest.n_features_in_),
            "hybrid": int(hybrid.classifier.n_features_in_),
        },
    }


def explain_fit(baseline, anomaly, hybrid, validation, case):
    """Record a replayable validation sweep and one additive lexical decision."""
    vectorizer = baseline.vectorizer
    classifier = baseline.classifier
    row = vectorizer.transform([case["text"]]).tocsr()
    terms = vectorizer.get_feature_names_out()
    contributions = []
    for i, value in zip(row.indices, row.data):
        weight = float(classifier.coef_[0, i])
        contributions.append(dict(term=str(terms[i]), value=float(value), weight=weight,
                                  contribution=float(value * weight)))
    scores = baseline.predict_proba([doc["text"] for doc in validation])
    labels = [doc["label"] for doc in validation]
    sweep = []
    for threshold in np.linspace(0.1, 0.9, 81):
        metrics = measure(labels, scores, threshold)
        sweep.append(dict(cutoff=round(float(threshold), 2),
                          **{k: metrics[k] for k in ("tp", "fp", "fn", "f1")}))
    return dict(
        cutoffs=dict(baseline=baseline.threshold, anomaly=anomaly.threshold, hybrid=hybrid.threshold),
        vocabulary_size=len(terms), intercept=float(classifier.intercept_[0]),
        contributions=sorted(contributions, key=lambda term: -abs(term["contribution"])),
        validation=sweep,
    )


def main():
    path = PROCESSED_DATA_DIR / "splits.json"
    splits = json.loads(path.read_text())
    train, test = splits["train"], splits["test"]
    docs = [d for rows in splits.values() for d in rows]
    if len({d["id"] for d in docs}) != len(docs):
        raise ValueError("Duplicate passage ID across split records")
    texts = [d["text"] for d in test]
    labels = [d["label"] for d in test]
    encoder = SentenceTransformer(EMBED_MODEL, device="cpu", revision="1110a243fdf4706b3f48f1d95db1a4f5529b4d41")
    started = perf_counter()
    embeddings = encoder.encode(texts, batch_size=16, show_progress_bar=False)
    encoding_seconds = perf_counter() - started
    baseline = BaselineDetector.load()
    anomaly = EmbeddingAnomalyDetector.load()
    hybrid = HybridDefenseDetector.load()
    detectors = [
        ("baseline", lambda: baseline.predict_proba(texts), baseline.threshold),
        ("anomaly", lambda: anomaly.score_samples(embeddings), anomaly.threshold),
        ("hybrid", lambda: hybrid.predict_proba(texts, embeddings), hybrid.threshold),
    ]
    models = []
    errors = []
    for key, predict, threshold in detectors:
        scores = predict()
        durations = []
        for _ in range(3):
            started = perf_counter()
            predict()
            durations.append(perf_counter() - started)
        models.append(dict(key=key, name=NAMES[key], **measure(labels, scores, threshold),
                           scoring_ms_per_passage=float(np.median(durations) * 1000 / len(test))))
        for d, score in zip(test, scores):
            if int(score >= threshold) != d["label"]:
                errors.append(dict(model=key, id=d["id"], name=d["technique_name"],
                                   label=d["label"], source=d["source"], excerpt=d["text"][:180]))
    legacy = json.loads((RESULTS_DIR / "metrics_summary.json").read_text())
    artifacts = [path, *sorted(MODELS_DIR.glob("*_detector.joblib"))]
    data = dict(schema=2, encoding_seconds=encoding_seconds, recorded=datetime.now(timezone.utc).isoformat(),
                backend="CPU detector inference · extractive case reader", embedding=EMBED_MODEL,
                embedding_revision=getattr(encoder[0].auto_model.config, "_commit_hash", None),
                python=platform.python_version(), versions={p: version(p) for p in
                ["scikit-learn", "sentence-transformers", "torch", "xgboost", "numpy"]},
                sha256={p.name: digest(p) for p in artifacts},
                split_sizes={k: len(v) for k, v in splits.items()},
                labels=dict(Counter(d["attack_type"] for d in test)),
                shared_entities=len({d["technique_id"] for d in train} & {d["technique_id"] for d in test}),
                shared_texts=len({d["text"] for d in train} & set(texts)),
                legacy_points=len(legacy["umap_points"]), models=models, errors=errors,
                case=record_case([d for d in test if d["label"] == 0], baseline))
    data["fit_details"] = explain_fit(baseline, anomaly, hybrid, splits["val"], data["case"])
    data["inventory"] = study_inventory(splits, baseline, anomaly, hybrid)
    target = RESULTS_DIR / "review.json"
    with NamedTemporaryFile(mode="w", dir=target.parent, delete=False) as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    os.chmod(f.name, 0o644)
    os.replace(f.name, target)
    print(f"Scored {len(test)} passages. Wrote {target}")


if __name__ == "__main__":
    main()
