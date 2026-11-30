import unittest
from unittest.mock import MagicMock, patch

import numpy as np

from src.defenses.pipeline_guard import RAGSecurityGuard
from src.rag_engine import CyberRAGEngine


class LivePathTests(unittest.TestCase):
    def setUp(self):
        self.engine = CyberRAGEngine.__new__(CyberRAGEngine)
        self.engine.clean_collection_name = "reference_test"
        self.engine.encoder = MagicMock()
        self.engine.encoder.encode.return_value = np.zeros((1, 2))
        self.engine.client = MagicMock()
        self.engine.client.get_collection.return_value.query.return_value = {
            "ids": [["ref-1"]], "documents": [["The review is quarterly."]],
            "metadatas": [[{"label": 0, "source": "handbook"}]], "distances": [[0.1]]}

    def test_backend_and_source_labels(self):
        with patch("src.rag_engine.ollama.chat", return_value={"message": {"content": "Quarterly."}}):
            result = self.engine.query("How often is the review?")
        self.assertEqual(result["backend"], "ollama")
        self.assertEqual(result["answer"], "Quarterly.")
        self.assertEqual(result["retrieved_chunks"][0]["source"], "handbook")
        self.engine.client.get_collection.assert_called_once_with(name="reference_test")

    def test_empty_context_skips_inference(self):
        detector = MagicMock(threshold=0.5)
        detector.predict_proba.return_value = [0.75]
        with patch("src.rag_engine.ollama.chat") as chat:
            result = self.engine.query("When?", "baseline", guard=RAGSecurityGuard(detector))
        chat.assert_not_called()
        self.assertEqual(result["backend"], "abstention")
        self.assertEqual(result["blocked_chunks"][0]["id"], "ref-1")


if __name__ == "__main__":
    unittest.main()
