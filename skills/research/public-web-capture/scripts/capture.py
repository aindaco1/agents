"""Read one public web page and emit selected records with provenance."""

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from urllib import error, parse, request

from lxml import html
from lxml.cssselect import CSSSelector
from protego import Protego

AGENT = "DustWaveResearch/1.0"
RUNTIME = Path.home() / ".local/share/dustwave/public-web-capture"
CAMOUFOX = RUNTIME / "camoufox-159.0-beta.44/Camoufox.app/Contents/MacOS/camoufox"
MAX_PAGE = 8 * 1024 * 1024


class CaptureError(ValueError):
    pass


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def origin(url):
    parsed = parse.urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username is not None:
        raise CaptureError("Use an HTTP(S) page URL without credentials.")
    return parsed.scheme, parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80)


class Source:
    """All network reads, including renderer assets, pass through this reader."""

    def __init__(self, url):
        self.origin = origin(url)
        self.opener = request.build_opener(NoRedirect(), request.ProxyHandler({}))
        self.remaining = 32 * 1024 * 1024
        self.calls = 0
        self.deadline = time.monotonic() + 60
        self.spacing = 0.0
        self.last_request = 0.0
        robots_url = parse.urljoin(url, "/robots.txt")
        # A missing robots file permits access. An unreadable policy stops capture.
        policy, _, _ = self.read(robots_url, policy=True)
        self.rules = Protego.parse(policy.decode("utf-8-sig", errors="replace"))
        rate = self.rules.request_rate(AGENT)
        self.spacing = max(self.rules.crawl_delay(AGENT) or 0, rate.seconds / rate.requests if rate else 0)

    def read(self, url, *, policy=False):
        for _ in range(5):
            if origin(url) != self.origin:
                raise CaptureError("Redirect leaves the source origin. Review the destination separately.")
            if not policy and not self.rules.can_fetch(url, AGENT):
                raise CaptureError("Source robots.txt disallows this path.")
            self.calls += 1
            delay = max(0, self.spacing - (time.monotonic() - self.last_request))
            seconds = self.deadline - time.monotonic() - delay
            if self.calls > 80 or seconds <= 0:
                raise CaptureError("Capture request or time limit reached.")
            if delay:
                time.sleep(delay)
            self.last_request = time.monotonic()
            req = request.Request(url, headers={"User-Agent": AGENT, "Accept-Encoding": "identity"})
            try:
                response = self.opener.open(req, timeout=min(12, seconds))
            except error.HTTPError as exc:
                with exc:
                    if exc.code in (301, 302, 303, 307, 308) and exc.headers.get("Location"):
                        url = parse.urljoin(url, exc.headers["Location"])
                        continue
                    if policy and exc.code in (404, 410):
                        return b"", url, {}
                    raise
            with response:
                limit = min(512_000 if policy else MAX_PAGE, self.remaining)
                raw = response.read(limit + 1)
                if len(raw) > limit:
                    raise CaptureError("Source exceeds the capture size limit.")
                self.remaining -= len(raw)
                return raw, url, response.headers
        raise CaptureError("Too many redirects.")


def check_page(tree):
    title = " ".join(tree.xpath("//title/text()")).strip().lower()
    gates = tree.xpath('//*[@data-testid="paywall" and @data-component-name="Paywall"]'
                       ' | //form[@id="challenge-form"] | //input[@type="password"]')
    if gates or title in {"just a moment...", "access denied", "verify you are human"}:
        raise CaptureError("Access restriction or login detected. Record partial coverage.")


def render(source, url, initial, headers, method, wait_for):
    from playwright.sync_api import sync_playwright

    fatal = []
    with sync_playwright() as driver:
        if method == "camoufox":
            executable = Path(os.environ.get("PUBLIC_WEB_CAPTURE_CAMOUFOX", CAMOUFOX))
            if not executable.is_file():
                raise CaptureError("Camoufox executable is missing. See references/setup.md.")
            browser = driver.firefox.launch(executable_path=str(executable))
        else:
            browser = driver.chromium.launch()
        try:
            context = browser.new_context(user_agent=AGENT, accept_downloads=False, service_workers="block")
            context.route_web_socket("**/*", lambda socket: socket.close())
            page = context.new_page()
            started = False

            def fulfill(route):
                nonlocal started
                req = route.request
                if fatal or req.method != "GET" or req.resource_type in {"image", "media", "font"}:
                    return route.abort()
                try:
                    if origin(req.url) != source.origin:
                        return route.abort()
                    if req.is_navigation_request():
                        if started or req.frame != page.main_frame:
                            return route.abort()
                        body, page_headers = initial, headers
                        started = True
                    else:
                        body, _, page_headers = source.read(req.url)
                    kept = {k: page_headers[k] for k in ("Content-Type", "Content-Security-Policy",
                            "X-Content-Type-Options", "Content-Encoding") if page_headers.get(k)}
                    route.fulfill(status=200, headers=kept, body=body)
                except error.HTTPError as exc:
                    if exc.code in (401, 403, 429):
                        fatal.append(exc)
                    route.abort()
                except (OSError, ValueError) as exc:
                    fatal.append(exc)
                    route.abort()

            context.route("**/*", fulfill)
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=20000)
                page.locator(wait_for).first.wait_for(state="visible", timeout=10000)
                markup = page.content().encode("utf-8")
            finally:
                if fatal:
                    raise fatal[0]
            if not started or len(markup) > MAX_PAGE:
                raise CaptureError("Rendered page is unavailable or exceeds the size limit.")
            return markup, browser.version
        finally:
            browser.close()


def capture(args):
    requested = parse.urldefrag(args.url).url
    source = Source(requested)
    body, url, headers = source.read(requested)
    if headers.get_content_type() not in ("text/html", "application/xhtml+xml"):
        raise CaptureError("Expected HTML. Use the source's API, feed or download directly.")
    tree = html.document_fromstring(body, parser=html.HTMLParser(encoding=headers.get_content_charset()))
    check_page(tree)
    version = None
    if args.method != "http":
        body, version = render(source, url, body, headers, args.method, args.wait_for or args.row)
        tree = html.document_fromstring(body, parser=html.HTMLParser(encoding="utf-8"))
        check_page(tree)

    title = " ".join(tree.xpath("//title/text()")).strip()
    for node in tree.xpath("//script | //style | //template | //noscript | //*[@hidden]"):
        if node.getparent() is not None:
            node.drop_tree()
    rows = tree.cssselect(args.row)
    if not rows:
        raise CaptureError("No rows matched the selector. Check the page and the retrieval method.")
    if len(rows) > 1000:
        raise CaptureError("More than 1000 rows matched. Narrow the selector.")
    records = []
    for row in rows:
        fields = {name: selector(row) for name, selector in args.fields}
        if any(len(matches) > 1 for matches in fields.values()):
            raise CaptureError("A field matched multiple elements in a row. Narrow its selector.")
        record = {name: normalized(matches[0]) if matches else None for name, matches in fields.items()}
        records.append(record if fields else {"text": normalized(row)})
    if not any(value for record in records for value in record.values()):
        raise CaptureError("Matched rows contain no readable values.")
    result = dict(source_url=requested, final_url=url, retrieved_at=dt.datetime.now(dt.timezone.utc).isoformat(),
                  method=args.method, title=title, row_selector=args.row, records=records)
    if version:
        result["browser_version"] = version
    if args.html_out:
        if args.method == "http":
            raise CaptureError("--html-out requires a rendered UTF-8 page.")
        # Create exclusively. Remove only our own incomplete export on a failed write.
        with os.fdopen(os.open(args.html_out, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as out:
            try:
                out.write(body)
                out.flush()
            except BaseException:
                args.html_out.unlink()
                raise
        result["html_sha256"] = hashlib.sha256(body).hexdigest()
    return result


def normalized(node):
    return " ".join(node.text_content().split())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--method", choices=("http", "chromium", "camoufox"), default="http")
    parser.add_argument("--row", required=True, help="CSS selector for each article or record")
    parser.add_argument("--field", action="append", default=[], metavar="NAME=CSS", help="Text field inside each row")
    parser.add_argument("--wait-for", help="Visible content selector indicating rendering is complete")
    parser.add_argument("--html-out", type=Path, help="New private UTF-8 HTML file for reviewed wiki import")
    args = parser.parse_args()
    try:
        args.fields = []
        names = set()
        CSSSelector(args.row)
        for field in args.field:
            name, sep, css = field.partition("=")
            if not sep or not name.isidentifier() or name in names:
                parser.error("Use unique --field NAME=CSS pairs.")
            args.fields.append((name, CSSSelector(css, translator="html")))
            names.add(name)
        print(json.dumps(capture(args), ensure_ascii=False))
    except error.HTTPError as exc:
        retry = exc.headers.get("Retry-After")
        print(json.dumps({"error": "Source returned HTTP " + str(exc.code), "status": exc.code,
                          "retry_after": retry}), file=sys.stderr)
        return 1
    except Exception as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
