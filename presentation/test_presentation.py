"""Phase 6 Verification Gate: Playwright Headless Chromium Test for 3D Spatial Presentation."""
import logging
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.config import SCREENSHOTS_DIR, PRESENTATION_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

CHROME_BIN = "/home/ahmad/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome"
PORT = 8080


def run_phase6_verification():
    logger.info("=== Starting Phase 6 Verification Gate ===")
    server_proc = None
    console_errors = []

    try:
        # 1. Start presentation server on port 8080
        logger.info("Starting local server on port %d...", PORT)
        server_proc = subprocess.Popen(
            [sys.executable, "presentation/serve.py", str(PORT)],
            cwd=str(PROJECT_ROOT),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        time.sleep(2)

        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            logger.info("Launching Chromium headless with SwiftShader WebGL...")
            browser = p.chromium.launch(
                executable_path=CHROME_BIN if os.path.exists(CHROME_BIN) else None,
                headless=True,
                args=[
                    "--use-gl=angle",
                    "--use-angle=swiftshader",
                    "--no-sandbox",
                    "--disable-dev-shm-usage"
                ]
            )
            page = browser.new_page(viewport={"width": 1440, "height": 900})

            # Capture console errors & unhandled exceptions (ignoring harmless favicon)
            page.on("console", lambda msg: console_errors.append(f"CONSOLE: {msg.text}") if msg.type == "error" and "favicon" not in msg.text else None)
            page.on("pageerror", lambda err: console_errors.append(f"PAGE_ERROR: {str(err)}"))

            logger.info("Navigating to http://localhost:%d...", PORT)
            page.goto(f"http://localhost:{PORT}", timeout=30000)

            # Wait 3 seconds for Three.js WebGL context and data fetch
            time.sleep(3)

            # Assert presentation_data.json loaded
            corpus_text = page.locator("#hud-stat-corpus").inner_text()
            logger.info("HUD Corpus Telemetry: '%s'", corpus_text)
            assert "CHUNK" in corpus_text or "3,000" in corpus_text or "3000" in corpus_text, f"Corpus telemetry not loaded: {corpus_text}"

            # Navigate through stations 1 to 7 via keyboard events
            for st in range(1, 8):
                logger.info("Navigating to Station %d...", st)
                page.keyboard.press(str(st))
                time.sleep(0.8)

                if st == 2:
                    # Capture Station 2: RAG Pipeline Sim
                    shot9 = SCREENSHOTS_DIR / "09_3d_pipeline_sim.png"
                    page.screenshot(path=str(shot9))
                    logger.info("Captured %s", shot9)

                elif st == 4:
                    # Capture Station 4: 3D UMAP Explorer
                    shot10 = SCREENSHOTS_DIR / "10_3d_umap_explorer.png"
                    page.screenshot(path=str(shot10))
                    logger.info("Captured %s", shot10)

            browser.close()

        # Copy captured 3D screenshots to presentation assets
        for sname in ["09_3d_pipeline_sim.png", "10_3d_umap_explorer.png"]:
            src_f = SCREENSHOTS_DIR / sname
            dest_f = PRESENTATION_DIR / "assets" / "screenshots" / sname
            if src_f.exists():
                shutil.copy2(src_f, dest_f)
                logger.info("Copied %s to %s", src_f, dest_f)

        # Verification asserts
        shot9 = SCREENSHOTS_DIR / "09_3d_pipeline_sim.png"
        shot10 = SCREENSHOTS_DIR / "10_3d_umap_explorer.png"
        assert shot9.exists() and shot9.stat().st_size > 20000, f"Missing or small 09_3d_pipeline_sim.png"
        assert shot10.exists() and shot10.stat().st_size > 20000, f"Missing or small 10_3d_umap_explorer.png"

        logger.info("Console errors encountered: %d", len(console_errors))
        if console_errors:
            for ce in console_errors:
                logger.warning("Captured error: %s", ce)
        assert len(console_errors) == 0, f"Page had {len(console_errors)} console errors: {console_errors}"

        logger.info("=== VERIFICATION GATE 6 PASSED PERFECTLY ===")

    finally:
        if server_proc is not None:
            server_proc.terminate()
            server_proc.wait()


if __name__ == "__main__":
    run_phase6_verification()
