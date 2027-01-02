"""A plain file server for the exported site, as dumb as a free host, except that each file is written when it is first asked for: python3 tests/site_server.py PORT"""

import functools
import http.server
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.data.store import connect  # noqa: E402
from src.serve import export  # noqa: E402

LOCK = threading.Lock()


class Files(http.server.SimpleHTTPRequestHandler):
    files = {}

    def do_GET(self):
        name = self.path.split("?")[0].removeprefix("/data/").removesuffix(".json")
        out = Path(self.directory)
        with LOCK:
            if self.path.startswith("/data/") and name in self.files and not (out / "data" / f"{name}.json").exists() and not (out / "data" / name).is_file():
                export.write(out, {name: self.files[name]})
        super().do_GET()

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="hebrew-book-site-") as folder:
        db = connect(readonly=True)
        Files.files = export.plan(db)
        export.start(Path(folder), db)
        http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), functools.partial(Files, directory=folder)).serve_forever()
