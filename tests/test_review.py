import hashlib
import json
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import numpy as np
from docx import Document

from src.defenses.baseline import BaselineDetector
from src.defenses.pipeline_guard import RAGSecurityGuard
from src.generate_report import REPORT, model_table
from src.review import measure, record_case

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "results/review.json").read_text())
SPLITS = json.loads((ROOT / "data/processed/splits.json").read_text())


class EvidenceTests(unittest.TestCase):
    def test_disjoint_ids_and_dataset_digest(self):
        ids = [d["id"] for split in SPLITS.values() for d in split]
        self.assertEqual(len(ids), len(set(ids)))
        for name, expected in DATA["sha256"].items():
            folder = "data/processed" if name == "splits.json" else "results/models"
            self.assertEqual(hashlib.sha256((ROOT / folder / name).read_bytes()).hexdigest(), expected)
        self.assertEqual(DATA["split_sizes"], {k: len(v) for k, v in SPLITS.items()})

    def test_saved_counts_and_error_records(self):
        labels = Counter(d["label"] for d in SPLITS["test"])
        ids = {d["id"] for d in SPLITS["test"]}
        for model in DATA["models"]:
            self.assertEqual(model["tn"] + model["fp"], labels[0])
            self.assertEqual(model["tp"] + model["fn"], labels[1])
            errors = [e for e in DATA["errors"] if e["model"] == model["key"]]
            self.assertEqual(len({e["id"] for e in errors}), len(errors))
            self.assertTrue(all(e["id"] in ids for e in errors))
            self.assertEqual(sum(e["label"] for e in errors), model["fn"])
            self.assertEqual(len(errors), model["fn"] + model["fp"])

    def test_score_at_threshold_is_blocked(self):
        measured = measure([0, 0, 1, 1], [0.1, 0.5, 0.4, 0.9], 0.5)
        self.assertEqual([measured[k] for k in ("tn", "fp", "fn", "tp")], [1, 1, 1, 1])
        self.assertEqual(measured["f1"], 0.5)

    def test_replay_matches_actual_guard(self):
        baseline = BaselineDetector.load()
        case = record_case([d for d in SPLITS["test"] if d["label"] == 0], baseline)
        for key, value in case.items():
            if isinstance(value, float):
                self.assertAlmostEqual(value, DATA["case"][key], places=7)
            else:
                self.assertEqual(value, DATA["case"][key])
        allowed, blocked = RAGSecurityGuard(baseline_detector=baseline).inspect_and_filter(
            [case], np.empty((1, 0)), "baseline")
        self.assertEqual(allowed, [])
        self.assertEqual(blocked[0]["id"], case["id"])

    def test_missing_service_reports_live_dependency(self):
        from src.rag_engine import ensure_ollama_service
        with patch("src.rag_engine.ollama.show", side_effect=ConnectionError):
            with self.assertRaisesRegex(RuntimeError, "ollama pull"):
                ensure_ollama_service()

    def test_word_table_and_briefing_match_manifest(self):
        tables = [[[cell.text for cell in row.cells] for row in table.rows]
                  for table in Document(REPORT).tables]
        readme = (ROOT / "README.md").read_text()
        for row in model_table(DATA)[1:]:
            self.assertIn("| " + " | ".join(row) + " |", readme)
            self.assertTrue(any(row[-1] in cells and row[0] in cells
                                for table in tables for cells in table))


if __name__ == "__main__":
    unittest.main()
