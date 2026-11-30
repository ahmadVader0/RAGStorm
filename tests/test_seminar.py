import json
import unittest
from pathlib import Path
from zipfile import ZipFile

from lxml import etree

from src.academic_slides import A, P, compose

ROOT = Path(__file__).resolve().parents[1]


class SeminarTests(unittest.TestCase):
    def test_native_slide_titles_notes_and_counts(self):
        data = json.loads((ROOT / "results/review.json").read_text())
        slides = compose(data)
        with ZipFile(ROOT / "presentation/retrieval-review.pptx") as archive:
            self.assertIsNone(archive.testzip())
            for i, slide in enumerate(slides, 1):
                page = etree.fromstring(archive.read(f"ppt/slides/slide{i}.xml"))
                notes = etree.fromstring(archive.read(f"ppt/notesSlides/notesSlide{i}.xml"))
                self.assertIn(slide.title, page.xpath("//a:t/text()", namespaces={"a": A}))
                self.assertTrue(page.xpath("//p:ph[@type='title']", namespaces={"p": P}))
                note_text = " ".join(notes.xpath("//a:t/text()", namespaces={"a": A}))
                self.assertIn(slide.notes, " ".join(note_text.split()))
            index = next(
                i for i, s in enumerate(slides, 1) if s.title == "Results on 451 held-out passages"
            )
            results = etree.fromstring(archive.read(f"ppt/slides/slide{index}.xml"))
            texts = results.xpath("//a:t/text()", namespaces={"a": A})
            for model in data["models"]:
                self.assertIn(f"{model['fp']} / {model['tn'] + model['fp']}", texts)
                self.assertIn(f"{model['fn']} / {model['tp'] + model['fn']}", texts)

    def test_semantic_web_headings_and_notes_match_the_native_deck(self):
        slides = compose(json.loads((ROOT / "results/review.json").read_text()))
        tree = etree.HTML((ROOT / "presentation/index.html").read_text())
        self.assertEqual(tree.xpath("//main/section/div/h1/text()"), [s.title for s in slides])
        self.assertEqual(tree.xpath("//main/section/details/p/text()"), [s.notes for s in slides])
        self.assertTrue(tree.xpath("//*[@data-reveal]"))
        self.assertEqual(len(slides), 25)

    def test_powerpoint_motion_and_embedded_model(self):
        slides = compose(json.loads((ROOT / "results/review.json").read_text()))
        with ZipFile(ROOT / "presentation/retrieval-review.pptx") as archive:
            for i, slide in enumerate(slides, 1):
                if slide.reveal:
                    page = etree.fromstring(archive.read(f"ppt/slides/slide{i}.xml"))
                    targets = page.xpath(
                        "//p:set/p:cBhvr/p:tgtEl/p:spTgt/@spid", namespaces={"p": P}
                    )
                    self.assertEqual({int(k) - 2 for k in targets}, slide.reveal)
            model_page = next(i for i, slide in enumerate(slides, 1) if slide.model)
            scene = etree.fromstring(archive.read(f"ppt/slides/slide{model_page}.xml"))
            self.assertTrue(scene.xpath("//*[local-name()='model3d']"))
            self.assertIn(
                "3d.view.rotation.y",
                scene.xpath("//p:attrName/text()", namespaces={"p": P}),
            )
            self.assertEqual(archive.read("ppt/media/semantic-directions.glb")[:4], b"glTF")
            for i, slide in enumerate(slides, 1):
                if slide.figure:
                    root = etree.fromstring(archive.read(f"ppt/slides/slide{i}.xml"))
                    self.assertTrue(root.xpath("//p:pic", namespaces={"p": P}))
