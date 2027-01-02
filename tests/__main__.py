"""One command, one answer: python3 -m tests. Each file runs in its own process, side by side. All green, or not done; a test that was not run is named."""

import concurrent.futures
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from release import tested  # noqa: E402

SLOW = ("read_test", "data_test", "model_test", "agent_test", "phone_test", "links_test")  # begun first, so that nobody waits for them at the end


def _said(name, done, start, ran, text):
    return {"name": name, "good": done.returncode == 0 and ran > 0, "tests": ran, "seconds": time.time() - start, "text": text, "skipped": sum(int(n) for n in re.findall(r"skipped=(\d+)", text))}


def run(path):
    start = time.time()
    done = subprocess.run([sys.executable, "-m", "unittest", f"tests.{path.stem}"], cwd=ROOT, capture_output=True, text=True, check=False)
    ran = re.search(r"Ran (\d+) test", done.stderr)
    return _said(path.stem, done, start, int(ran[1]) if ran else 0, done.stderr)


def browser():
    """The pages in a real browser. Only where Node and Playwright are installed; a phone has neither, and the last line says so."""
    start = time.time()
    done = subprocess.run(["node", "tests/browser.js"], cwd=ROOT, capture_output=True, text=True, env=os.environ | {"PYTHON": sys.executable}, check=False)
    ran = re.search(r"Ran (\d+) tests", done.stdout)
    return _said("browser", done, start, int(ran[1]) if ran else 0, done.stdout + done.stderr)


def has_browser():
    try:
        return subprocess.run(["node", "-e", "require('playwright')"], cwd=ROOT, capture_output=True, check=False).returncode == 0
    except FileNotFoundError:
        return False


def first(text):
    """The first thing that went wrong, as a person would say it: what was being proved, and what came instead."""
    test = re.search(r"(?m)^(?:FAIL|ERROR): test_(\w+)", text) or re.search(r"(?m)^FAIL  (.+)", text)
    why = [line for line in re.findall(r"(?m)^(?:\w+\.)*\w*(?:Error|Exception|Halt|Problem|Refused|Exit)\b.*", text)]
    what = re.sub(r"^([A-Z])0?(\d{2})(?= )", r"\1-\2", test[1].replace("_", " ")) if test else "a file that could not be run"
    return f"{what}. {why[0][:400] if why else text.strip().splitlines()[-1][:400] if text.strip() else 'It said nothing.'}"


def main(wanted):
    was = None if wanted else tested.state(ROOT)
    files = sorted((p for p in (ROOT / "tests").glob("*.py") if re.search(r"_(test|fuzz)$", p.stem) and (not wanted or p.stem in wanted)), key=lambda p: (p.stem not in SLOW, p.stem))
    here = has_browser()
    with concurrent.futures.ThreadPoolExecutor(max(2, (os.cpu_count() or 2) - 1)) as pool:
        drawn = pool.submit(browser) if here and (not wanted or "browser" in wanted) else None
        found = list(pool.map(run, files)) + ([drawn.result()] if drawn else [])
    for one in found:
        print(f"{'pass' if one['good'] else 'FAIL'}  {one['name']}: {one['tests']} tests, {one['seconds']:.0f} s")
    broken, count = [one for one in found if not one["good"]], sum(one["tests"] for one in found)
    for one in broken:
        print(f"\n--- {one['name']}\n{one['text'][-3000:]}")
    left = [f"{one['skipped']} in {one['name']}" for one in found if one["skipped"]] + ([] if here or wanted else ["browser, which needs Node and Playwright"])
    print()
    if left:
        print("Not run: " + ", ".join(left) + ".")
    if broken or not found:
        print(f"Not done. The first thing wrong: {first(broken[0]['text']) if broken else 'there is no such test.'}")
        return 1
    print(f"All green: {count} tests in {len(found)} files." if not left else f"What was run is green: {count} tests in {len(found)} files.")
    if was and not left:
        tested.write(was, count, ROOT)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
