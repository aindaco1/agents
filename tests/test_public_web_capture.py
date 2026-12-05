"""Exercise the capture CLI on deterministic HTTP and JavaScript pages."""

import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Thread

import pytest

pytest.importorskip("protego")
pytest.importorskip("lxml.cssselect")
CAPTURE = Path(__file__).resolve().parents[1] / "skills/research/public-web-capture/scripts/capture.py"
ARTICLE = ("The archive published the screening calendar after checking each print with the projectionist. "
           "The public program includes a restoration demonstration and an introduction from the archivist. "
           "Visitors can attend the afternoon session or read the program at the welcome desk.")


class Calendar(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.seen.append((self.path, self.headers["User-Agent"]))
        title = "Día del archivo"
        base = f"http://127.0.0.1:{self.server.server_port}"
        header = f"<title>{title}</title><link rel='canonical' href='{base}{self.path}'>"
        record = "<section class='event'><h2>Opening night</h2><time>Friday</time></section>"
        content_type = "text/html; charset=utf-8"
        status = 200
        if self.path == "/robots.txt":
            content_type = "text/plain"
            body = "User-agent: *\nDisallow: /private*\n"
        elif self.path == "/static":
            body = header + record + "<section class='event'><h2>Matinée</h2></section>"
        elif self.path in ("/dynamic", "/preview", "/limited-asset"):
            script = "/limited" if self.path == "/limited-asset" else "/program.js"
            gate = '<div data-testid="paywall" data-component-name="Paywall">Subscribe</div>' if self.path == "/preview" else ""
            body = header + gate + f"<main></main><script defer src='{script}'></script>"
        elif self.path == "/program.js":
            content_type = "application/javascript; charset=utf-8"
            fragment = record + "<article><p>" + ARTICLE + "</p></article>"
            body = "document.querySelector('main').innerHTML = " + json.dumps(fragment)
        elif self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/static")
            self.end_headers()
            return
        elif self.path in ("/denied", "/limited"):
            status = 403 if self.path == "/denied" else 429
            body = "Unavailable"
        else:
            self.send_error(404)
            return
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        if status == 429:
            self.send_header("Retry-After", "120")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *args):
        pass


@pytest.fixture
def calendar():
    with ThreadingHTTPServer(("127.0.0.1", 0), Calendar) as server:
        server.seen = []
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", server.seen
        finally:
            server.shutdown()
            thread.join()


def run(*args):
    return subprocess.run([sys.executable, str(CAPTURE), *args], capture_output=True, text=True, timeout=40)


def test_static_fields_redirects_and_missing_data(calendar):
    root, seen = calendar
    output = run(root + "/redirect", "--row", ".event", "--field", "name=h2", "--field", "day=time")
    assert output.returncode == 0, output.stderr
    result = json.loads(output.stdout)
    assert result["source_url"].endswith("/redirect") and result["final_url"].endswith("/static")
    assert result["method"] == "http" and result["title"] == "Día del archivo"
    assert result["records"] == [{"name": "Opening night", "day": "Friday"}, {"name": "Matinée", "day": None}]
    assert all(agent == "DustWaveResearch/1.0" for _, agent in seen)
    missing = run(root + "/dynamic", "--row", ".event")
    assert missing.returncode == 1 and "No rows matched" in missing.stderr


@pytest.mark.parametrize(("path", "expected"), [
    ("/private-area", "robots.txt"), ("/denied", "403"), ("/limited", "429"), ("/preview", "restriction"),
])
def test_restriction_stops_before_browser(calendar, tmp_path, path, expected):
    root, seen = calendar
    out = tmp_path / "result.html"
    result = run(root + path, "--method", "camoufox", "--row", "body", "--html-out", str(out))
    assert result.returncode == 1 and expected in result.stderr
    assert not out.exists()
    paths = [p for p, _ in seen]
    assert "/program.js" not in paths
    if path.startswith("/private"):
        assert paths == ["/robots.txt"]
    if path == "/limited":
        assert json.loads(result.stderr)["retry_after"] == "120"


@pytest.mark.skipif(os.environ.get("PUBLIC_WEB_CAPTURE_TEST_BROWSERS") != "1", reason="requires installed browsers")
@pytest.mark.parametrize("method", ["chromium", "camoufox"])
def test_rendered_article_and_export(calendar, tmp_path, method):
    root, seen = calendar
    out = tmp_path / "result.html"
    args = (root + "/dynamic", "--method", method, "--row", "article", "--wait-for", "article p", "--html-out", str(out))
    result = run(*args)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["records"] == [{"text": ARTICLE}]
    assert data["method"] == method and data["browser_version"]
    assert data["html_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()
    assert [p for p, _ in seen].count("/dynamic") == 1
    assert all(agent == "DustWaveResearch/1.0" for _, agent in seen)
    assert run(*args).returncode == 1
    assert data["html_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()
