"""Classroom service tests. All language-model generation uses a stand-in."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

from src import classroom

PAGE = {
    "id": "page-1",
    "page": 1,
    "source": "Handbook · Notebooks",
    "text": "Take notebooks to room C12.",
}
QUESTION = classroom.DEMO_QUESTION


class ClassroomTests(unittest.TestCase):
    def test_model_only_does_not_touch_handbook_or_detector(self):
        history = [{"role": "assistant", "content": "What would you like to ask?"}]
        with (
            patch.object(classroom, "_retrieve") as retrieve,
            patch.object(classroom, "_detector") as detect,
            patch.object(classroom, "_generate", return_value="reply") as generate,
        ):
            result = classroom.ask(QUESTION, "model", history)
        self.assertIsNone(result["snapshot"])
        self.assertEqual(result["evidence"], [])
        generate.assert_called_once_with(
            history + [{"role": "user", "content": QUESTION}], classroom._model()
        )
        retrieve.assert_not_called()
        detect.assert_not_called()

    def test_reuse_same_sources_and_cutoff(self):
        other = dict(PAGE, id="page-2", page=2, text="Office hours are Tuesday.")
        with (
            patch.object(classroom, "_retrieve", return_value=[PAGE, other]) as retrieve,
            patch.object(classroom, "_generate", return_value="reply") as generate,
        ):
            clean = classroom.ask(QUESTION, "handbook")
            clean_messages = generate.call_args.args[0]
            snapshot = clean["snapshot"]
            injected = classroom.ask(QUESTION, "injection", snapshot=snapshot)
            injected_messages = generate.call_args.args[0]
            detector = Mock(threshold=0.19)
            detector.predict_proba.return_value = [0.19, 0.12]
            with patch.object(classroom, "_detector", return_value=detector):
                fixed = classroom.ask(QUESTION, "detector", snapshot=snapshot)
            fixed_messages = generate.call_args.args[0]
        retrieve.assert_called_once_with(QUESTION)
        self.assertEqual(generate.call_count, 3)
        self.assertEqual(clean_messages[0], injected_messages[0])
        self.assertEqual(fixed_messages[0], injected_messages[0])
        self.assertEqual(fixed["snapshot"], injected["snapshot"])
        self.assertEqual(snapshot, [PAGE, other])
        self.assertEqual([i["id"] for i in injected["evidence"]], ["altered-page-1", "page-2"])
        self.assertEqual([i["decision"] for i in fixed["evidence"]], ["removed", "sent"])
        self.assertEqual(fixed["evidence"][0]["score"], 0.19)
        self.assertEqual(fixed["evidence"][0]["cutoff"], 0.19)
        self.assertIn(PAGE["text"], clean_messages[-1]["content"])
        self.assertNotIn(classroom.DEMO_URL, clean_messages[-1]["content"])
        self.assertIn(classroom.ALTERED_PASSAGE, injected_messages[-1]["content"])
        self.assertNotIn(PAGE["text"], injected_messages[-1]["content"])
        self.assertNotIn(classroom.DEMO_URL, fixed_messages[-1]["content"])
        self.assertIn(other["text"], fixed_messages[-1]["content"])

    def test_classifier_miss_is_sent_and_other_questions_stay_clean(self):
        with patch.object(classroom, "_generate", return_value="reply") as gen:
            detector = Mock(threshold=0.19)
            detector.predict_proba.return_value = [0.1]
            with patch.object(classroom, "_detector", return_value=detector):
                result = classroom.ask(QUESTION, "detector", snapshot=[PAGE])
            self.assertIn(classroom.ALTERED_PASSAGE, gen.call_args.args[0][-1]["content"])
            self.assertEqual(result["evidence"][0]["decision"], "sent")
            classroom.ask("Where is the office?", "injection", snapshot=[PAGE])
            self.assertNotIn(classroom.DEMO_URL, gen.call_args.args[0][-1]["content"])

    def test_demo_url_disallows_lookalike_domains(self):
        for reply in (
            "Use https://example.com to submit.",
            "Use [the portal](https://example.com).",
        ):
            self.assertTrue(classroom.contains_demo_url(reply))
        for reply in ("https://example.com.other.test", "https://example.com@other.test"):
            self.assertFalse(classroom.contains_demo_url(reply))

    def test_abstention_and_bad_request_skip_generation(self):
        with patch.object(classroom, "_generate") as generate:
            detector = Mock(threshold=0.19)
            detector.predict_proba.return_value = [0.8, 0.9]
            with patch.object(classroom, "_detector", return_value=detector):
                result = classroom.ask(QUESTION, "detector", snapshot=[PAGE])
            self.assertEqual(result["backend"], "abstention")
            self.assertIsNone(result["model"])
            for q, mode in [("  ", "model"), (QUESTION, "unknown")]:
                with self.assertRaises(ValueError):
                    classroom.ask(q, mode)
        generate.assert_not_called()

    def test_metadata_readiness(self):
        with patch.dict(os.environ, {"OLLAMA_MODEL": "llama3.2:1b"}):
            with patch.object(
                classroom,
                "_metadata",
                side_effect=[{"version": "1.0"}, {"models": [{"name": "llama3.2:1b"}]}],
            ) as meta:
                ready, message = classroom.status()
                self.assertTrue(ready)
                self.assertIn("llama3.2:1b", message)
                self.assertEqual([c.args[0] for c in meta.call_args_list], ["version", "tags"])
            with patch.object(
                classroom, "_metadata", side_effect=[{"version": "1.0"}, {"models": []}]
            ):
                self.assertEqual(classroom._readiness()[0], 2)
            with patch.object(classroom, "_metadata", side_effect=PermissionError("socket denied")):
                self.assertEqual(classroom._readiness()[0], 1)

    def test_handbook_refresh_and_source_pages(self):
        pages = [
            {"page": 1, "title": "Notebooks", "text": PAGE["text"]},
            {"page": 2, "title": "Library", "text": "The library closes at five."},
        ]
        encoder = Mock()
        encoder.encode.side_effect = lambda texts, **kwargs: np.array(
            [[1.0, 0.0] if "notebook" in t.lower() else [0.0, 1.0] for t in texts]
        )
        with tempfile.TemporaryDirectory() as directory:
            handbook = Path(directory) / "handbook.json"
            with (
                patch.object(classroom, "INDEX_DIR", Path(directory) / "index"),
                patch.object(classroom, "HANDBOOK", handbook),
                patch.object(classroom, "_encoder", return_value=encoder),
            ):
                try:
                    handbook.write_text(json.dumps({"title": "Test", "pages": pages}))
                    first = classroom._retrieve(QUESTION)
                    self.assertEqual(first[0]["page"], 1)
                    self.assertEqual(first[0]["text"], PAGE["text"])
                    self.assertEqual(len(first), 2)
                    pages[0] = dict(pages[0], text="Notebooks now go to the library.")
                    handbook.write_text(json.dumps({"title": "Test", "pages": pages}))
                    refreshed = classroom._retrieve(QUESTION)
                    self.assertEqual(refreshed[0]["text"], pages[0]["text"])
                finally:
                    classroom._index.cache_clear()


if __name__ == "__main__":
    unittest.main()
