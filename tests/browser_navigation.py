"""Run from the project root with python -m tests.browser_navigation."""

import subprocess
import tempfile
from pathlib import Path
from threading import Thread

from werkzeug.serving import make_server

from app import app
from database.db_manager import DatabaseManager


def main():
    browsers = [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ]
    installed = [path for path in browsers if path.is_file()]
    if not installed:
        raise SystemExit("Install Chrome or Edge to run the browser checks.")

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        app.config["DATABASE"] = Path(folder) / "navigation.db"
        db = DatabaseManager(app.config["DATABASE"])
        food = db.add_category("Food", "expense")
        db.add_transaction("3.25", "2026-12-01", food, "expense", "Lunch")

        @app.get("/navigation-test")
        def navigation_test():
            return Path(__file__).with_name("navigation.html").read_text(encoding="utf-8")

        with make_server("127.0.0.1", 0, app, threaded=True) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for browser in installed:
                    result = subprocess.run(
                        [
                            str(browser), "--headless=new", "--no-first-run",
                            "--disable-background-networking", "--disable-extensions",
                            f"--user-data-dir={Path(folder) / browser.stem}",
                            "--virtual-time-budget=30000", "--dump-dom",
                            f"http://127.0.0.1:{server.server_port}/navigation-test",
                        ],
                        capture_output=True, timeout=60, check=True,
                    )
                    html = result.stdout.decode("utf-8", errors="replace")
                    if "<title>PASS</title>" not in html:
                        raise SystemExit(f"{browser.stem} failed: {html[:500]}")
                    print(f"{browser.stem} navigation passed")
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    main()
