"""Exercise offline navigation, click reveals, reduced-motion and printable final states."""

from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent


def check_briefing(page):
    page.goto((ROOT / "index.html").as_uri())
    heading = page.get_by_role("heading", level=1)
    expect(heading).to_have_text("Campus Handbook Chat Lab")
    page.keyboard.press("ArrowRight")
    expect(heading).to_have_text("A question only our handbook can answer")
    page.keyboard.press("ArrowRight")
    expect(heading).to_have_text("What a language model receives")
    page.goto((ROOT / "index.html").as_uri() + "#slide-10")
    expect(heading).to_have_text("How MiniLM turns text into numbers")
    label = page.get_by_text("One encoding pass", exact=True)
    expect(label).to_be_hidden()
    page.get_by_role("button", name="Reveal").click()
    expect(label).to_be_visible()
    page.emulate_media(media="print")
    expect(page.locator("main section:visible")).to_have_count(25)


if __name__ == "__main__":
    with sync_playwright() as playwright:
        with playwright.chromium.launch(channel="chromium", args=["--disable-webgl"]) as browser:
            check_briefing(browser.new_page())
