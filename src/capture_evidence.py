"""Capture verified app and briefing screens from a real Chromium session."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def capture(url, destination):
    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination) as temporary, sync_playwright() as p:
        stage = Path(temporary)
        with p.chromium.launch(channel="chromium") as browser:
            page = browser.new_page(viewport={"width": 1440, "height": 960})
            page.goto(url)
            expect(page.get_by_role("heading", name="Ask the campus handbook")).to_be_visible(timeout=30000)
            page.screenshot(path=stage / "classroom-chat.png", full_page=True)
            page.get_by_text("Research results", exact=True).click()
            page.get_by_text("Detector results", exact=True).click()
            expect(page.get_by_role("heading", name="Inspect a classification error")).to_be_visible()
            page.screenshot(path=stage / "detectors.png", full_page=True)
            page.goto((ROOT / "presentation/index.html").as_uri())
            expect(page.locator("h1:visible").first).to_be_visible()
            page.screenshot(path=stage / "briefing.png", full_page=True)
        for shot in stage.glob("*.png"):
            shot.replace(destination / shot.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8501")
    parser.add_argument("--output", type=Path, default=ROOT / "evidence/screenshots")
    args = parser.parse_args()
    capture(args.url, args.output)
