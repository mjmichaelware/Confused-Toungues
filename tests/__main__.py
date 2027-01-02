"""One command, one answer: python3 -m tests. Each file runs in its own process, side by side."""

import concurrent.futures
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(path):
    start = time.time()
    done = subprocess.run([sys.executable, "-m", "unittest", f"tests.{path.stem}"], cwd=ROOT, capture_output=True, text=True)
    ran = re.search(r"Ran (\d+) test", done.stderr)
    return path.stem, done.returncode == 0 and ran and int(ran.group(1)) > 0, int(ran.group(1)) if ran else 0, time.time() - start, done.stderr


def browser():
    """The pages in a real browser. Only where Node and Playwright are installed; a phone has neither, and the last line says so."""
    start = time.time()
    done = subprocess.run(["node", "tests/browser.js"], cwd=ROOT, capture_output=True, text=True, env=os.environ | {"PYTHON": sys.executable})
    ran = re.search(r"Ran (\d+) tests", done.stdout)
    return "browser", done.returncode == 0, int(ran.group(1)) if ran else 0, time.time() - start, done.stdout + done.stderr


def has_browser():
    try:
        return subprocess.run(["node", "-e", "require('playwright')"], cwd=ROOT, capture_output=True).returncode == 0
    except FileNotFoundError:
        return False


def main(wanted):
    files = [p for p in sorted((ROOT / "tests").glob("*_test.py")) if not wanted or p.stem in wanted]
    pages = (not wanted or "browser" in wanted) and has_browser()
    with concurrent.futures.ThreadPoolExecutor(max(2, (os.cpu_count() or 2) - 1)) as pool:
        drawn = pool.submit(browser) if pages else None
        found = list(pool.map(run, files)) + ([drawn.result()] if drawn else [])
    for name, good, count, seconds, _ in found:
        print(f"{'pass' if good else 'FAIL'}  {name}: {count} tests, {seconds:.0f} s")
    broken = [(name, text) for name, good, _, _, text in found if not good]
    for name, text in broken:
        print(f"\n--- {name}\n{text[-3000:]}")
    if not wanted and not pages:
        print("not run  browser: it needs Node and Playwright")
    print(f"\n{'All green' if not broken else 'Not done'}: {sum(c for _, _, c, _, _ in found)} tests in {len(found)} files.")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
