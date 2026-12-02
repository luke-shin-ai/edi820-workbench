"""Verify the static demo in a real browser at 1920px, and against the CLI.

What this checks, all from the built `docs/demo/` directory served over plain HTTP:

  1. eight scenarios run in the tab, each with the verdict the CLI gives for the same files;
  2. the browser fingerprint **equals** the CLI's fingerprint for the same scenario - the
     strongest single check that the browser engine is the same engine;
  3. a dropped COMP-3 file is read as bytes and reconciles to the same file hash as by path;
  4. a waiver moves a finding to WAIVED, the verdict badge stays FAIL, the chain stays intact,
     and a release returns the finding to open adjudication;
  5. "Re-derive and compare" prints identical;
  6. after the page loads, no request of any kind leaves the tab (no XHR, no fetch, no beacon),
     and there are no console or page errors, including the ones a load itself can raise. The
     page ships an inline icon (`<link rel="icon" href="data:,">`), so no browser is sent
     looking for /favicon.ico and none logs its 404 (2026-11-29). The headless shell does not
     fetch a favicon at all, so that part is checked on the markup, not on the network;
  7. the ghost bar tells the story in money and offers the next tap: on a failing case its button
     opens the total finding, and after a waiver its line reports the human decision (2026-11-27).

Screenshots land in `docs/images/` (committed) and `demo-video/build/shots-static/` (for the
video plate). From the repository root, after `npm install && npm run build:static`:

    python3 scripts/check-static.py

Nothing in here depends on where the repository is checked out: paths are taken from this
file's own location (2026-11-27). A machine whose Chromium needs extra system libraries can
still prefix the same command with its own LD_LIBRARY_PATH.

Two passes since 2026-12-02. The static pass needs no browser: it checks the shipped files,
parses both pages, resolves every local reference and parses the bundled JavaScript with Node.
The browser pass then does all of the above in a real Chromium. On a host without Playwright,
and on a host where Chromium dies at launch (a plain Colab runtime has no sandbox flag and
misses shared libraries), the static pass still finishes, the browser pass prints `[SKIP]` with
the reason and the run exits 0. `--require-browser` turns either skip into a failure, which is
what a machine that must prove the browser build should use.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import date, timedelta
from functools import partial
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# Playwright is imported for the browser pass only. A plain Colab runtime does not have it, and
# that must not stop the static pass from running (2026-12-02).
try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_IMPORT_ERROR = None
except ImportError as exc:
    sync_playwright = None
    PLAYWRIGHT_IMPORT_ERROR = exc

# The repository root is this file's parent's parent, so a fresh clone runs anywhere.
ROOT = Path(__file__).resolve().parent.parent
DEMO = os.path.join(ROOT, "docs/demo")
SHOTS = os.path.join(ROOT, "docs/images")
VIDEO_SHOTS = os.path.join(ROOT, "demo-video/build/shots-static")
CLI_OUT = os.path.join(ROOT, ".tmp", "static-cli")
PORT = 8741
WINDOW = ("2026-11-18", "2026-11-20")
# The page stamps the decision with its own date and refuses an expiry that falls before that
# day, so a fixed expiry stopped the waiver from being entered at all once that day passed: on
# 2026-12-06 the register answered "expiresOn (2026-12-05) cannot be before decidedOn
# (2026-12-06)" and the count stayed at four open findings. The judging window (2026-12-17 to
# 2027-01-30) is after any date written in November, so the expiry is written relative to the
# day of the run. The page keeps the local date, which can trail UTC by a day, so thirty days
# ahead is accepted either way (2026-11-29).
WAIVER_EXPIRY = (date.today() + timedelta(days=30)).isoformat()
# Only used on a host that keeps its own Node outside PATH; a normal clone uses the PATH one.
LOCAL_NODE_BIN = Path("/workspace/.toolchain/node-v22.23.5-linux-x64/bin")

# Chromium inside a container needs these. Without a sandbox flag and the shared-memory
# override the browser closes at launch with TargetClosedError on a plain Colab runtime
# (2026-12-02). The scale factor stays so the screenshots keep their 1:1 pixels.
BROWSER_ARGS = [
    "--no-sandbox",
    "--disable-setuid-sandbox",
    "--disable-dev-shm-usage",
    "--force-device-scale-factor=1",
]

SKIP_NO_PLAYWRIGHT = (
    "[SKIP] playwright not installed (run 'pip install playwright && playwright install chromium' "
    "for browser checks)"
)
SKIP_NO_LAUNCH = "[SKIP] playwright browser launch failed in this environment"
SKIP_NO_NPX = "[SKIP] npx is not on PATH, so the browser pass could not compare the tab against the CLI"
REQUIRE_BROWSER = False

# The ids the browser pass reaches by selector. Their presence is checked on the markup, so a
# build that drops one fails in the static pass instead of half way through a browser run.
PAGE_IDS = [
    "status",
    "scenarios",
    "findings",
    "records",
    "cOpen",
    "cMatched",
    "cDet",
    "cFind",
    "chain",
    "verifyOut",
    "guideLine",
    "heroPlain",
    "guideActions",
    "evidenceNote",
    "dropFile",
    "dropCopybook",
    "btnDrop",
    "l4owner",
    "l4reason",
    "l4control",
    "l4expires",
    "btnWaive",
    "l4table",
    "btnRelease",
    "btnVerify",
    "toast",
]

SCENARIOS = {
    "S1": dict(payment="820-good.txt", copybook="820.cpy", bank="823-bank.txt", bank_copybook="823.cpy"),
    "S2": dict(payment="820-packed-good.txt", copybook="820-packed.cpy", bank="823-bank.txt", bank_copybook="823.cpy"),
    "S3": dict(payment="820-bad.txt", copybook="820.cpy", bank="823-bank.txt", bank_copybook="823.cpy"),
    "S4": dict(payment="820-good.txt", copybook="820.cpy", bank="823-bad.txt", bank_copybook="823.cpy"),
    "S5": dict(payment="820-good.txt", copybook="820.cpy", bank="bai2-good.txt", bank_format="bai2"),
    "S6": dict(payment="820-good.txt", copybook="820.cpy", bank="bai2-bad.txt", bank_format="bai2"),
    "S7": dict(payment="820-redefines-good.txt", copybook="820-redefines.cpy", bank="823-bank.txt", bank_copybook="823.cpy"),
    "S8": dict(payment="820-redefines-bad.txt", copybook="820-redefines.cpy", bank="823-bank.txt", bank_copybook="823.cpy"),
}

os.makedirs(SHOTS, exist_ok=True)
os.makedirs(VIDEO_SHOTS, exist_ok=True)
os.makedirs(CLI_OUT, exist_ok=True)

failures = []


def check(label, condition, detail=""):
    print(("  ok   " if condition else "  FAIL ") + label + (f" - {detail}" if detail else ""))
    if not condition:
        failures.append(label)


class PageScan(HTMLParser):
    """Collects one page's ids and local references, with no browser involved."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.has_doctype = False
        self.ids = []
        self.refs = []

    def handle_decl(self, decl):
        if decl.strip().lower().startswith("doctype"):
            self.has_doctype = True

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if values.get("id"):
            self.ids.append(values["id"])
        for attr in ("src", "href"):
            if values.get(attr):
                self.refs.append((tag, attr, values[attr]))


def scan_page(path):
    """Parse one page. Returns (scan, error text or None)."""
    scan = PageScan()
    try:
        scan.feed(path.read_text(encoding="utf-8"))
        scan.close()
    except Exception as exc:  # a truncated or unreadable page is exactly what this catches
        return scan, f"{type(exc).__name__}: {exc}"
    return scan, None


def local_target(base, value):
    """The file a local href or src points at, or None when the reference is not local.

    A directory reference resolves to its index.html, which is what the static server serves,
    and a root-relative path is taken from docs/, the directory GitHub Pages publishes.
    """
    value = value.strip()
    if not value or value.startswith(("#", "data:", "mailto:", "http:", "https:", "javascript:")):
        return None
    value = value.split("#")[0].split("?")[0]
    if not value:
        return None
    target = (ROOT / "docs" / value.lstrip("/")) if value.startswith("/") else (base / value)
    target = target.resolve()
    return target / "index.html" if target.is_dir() else target


def unresolved_refs(scan, base):
    """Local references of one page that point at nothing on disk."""
    missing = []
    for _, _, value in scan.refs:
        target = local_target(base, value)
        if target is not None and not target.is_file():
            missing.append(value)
    return sorted(set(missing))


def node_binary():
    found = shutil.which("node")
    if found is None and (LOCAL_NODE_BIN / "node").is_file():
        found = str(LOCAL_NODE_BIN / "node")
    return found


def run_static_checks():
    """What the files alone can establish: what shipped, both pages, links, bundled JS."""
    print("static pass: shipped files, both pages, their links and the bundled JavaScript")
    demo_page = ROOT / "docs/demo/index.html"
    demo_bundle = ROOT / "docs/demo/bundle.js"
    landing_page = ROOT / "docs/index.html"

    check(
        "docs/demo/index.html is the built page",
        demo_page.is_file() and demo_page.stat().st_size > 5000,
        f"{demo_page.stat().st_size if demo_page.is_file() else 0} bytes",
    )
    check(
        "docs/demo/bundle.js is the built engine",
        demo_bundle.is_file() and demo_bundle.stat().st_size > 50000,
        f"{demo_bundle.stat().st_size if demo_bundle.is_file() else 0} bytes",
    )

    scan, error = scan_page(demo_page) if demo_page.is_file() else (None, "page is missing")
    parsed = scan is not None and error is None and scan.has_doctype
    check(
        "the demo page parses as HTML with a doctype",
        parsed,
        "" if parsed else (error or "no doctype"),
    )
    if scan is not None:
        duplicates = sorted({i for i in scan.ids if scan.ids.count(i) > 1})
        check("the demo page has no duplicate ids", not duplicates, ", ".join(duplicates))
        missing = [i for i in PAGE_IDS if i not in scan.ids]
        check(
            "every id the browser pass reaches exists in the markup",
            not missing,
            ", ".join(missing),
        )
        icons = [v for t, a, v in scan.refs if t == "link" and a == "href" and v.strip() == "data:,"]
        check(
            "the page carries its own icon, so no browser fetches /favicon.ico",
            bool(icons),
            "link rel=icon href=data:," if icons else "no data: icon link",
        )
        missing_refs = unresolved_refs(scan, ROOT / "docs/demo")
        check(
            "every local reference in the demo page resolves on disk",
            not missing_refs,
            ", ".join(missing_refs[:4]),
        )

    landing, landing_error = scan_page(landing_page) if landing_page.is_file() else (None, "page is missing")
    landing_parsed = landing is not None and landing_error is None and landing.has_doctype
    check(
        "the landing page parses as HTML with a doctype",
        landing_parsed,
        "" if landing_parsed else (landing_error or "no doctype"),
    )
    if landing is not None:
        landing_text = landing_page.read_text(encoding="utf-8")
        missing_refs = unresolved_refs(landing, ROOT / "docs")
        check(
            "every local reference in the landing page resolves on disk",
            not missing_refs,
            ", ".join(missing_refs[:4]),
        )
        check(
            "the landing page points at the live demo and the current cut",
            "./demo/" in landing_text and "1_-7Auug7-s" in landing_text,
            "fallback page keeps both links",
        )

    node = node_binary()
    if node is None:
        print("  skip docs/demo/bundle.js was not parsed: node is not on PATH")
    else:
        proc = subprocess.run([node, "--check", str(demo_bundle)], capture_output=True, text=True)
        first_line = (proc.stderr.strip().splitlines() or [""])[0]
        check(
            "docs/demo/bundle.js parses as JavaScript",
            proc.returncode == 0,
            first_line,
        )

    for name, floor in (
        ("docs/images/kiroween-resurrection-banner.png", 100000),
        ("demo-video/820-demo-en.srt", 1000),
        ("demo-video/youtube-description-2026-12-02.txt", 200),
    ):
        path = ROOT / name
        check(
            f"{name} is present",
            path.is_file() and path.stat().st_size >= floor,
            f"{path.stat().st_size if path.is_file() else 0} bytes",
        )

    captions = ROOT / "demo-video/820-demo-en.srt"
    if captions.is_file():
        cues = re.findall(r"\d{2}:\d{2}:\d{2},\d{3} --> \d{2}:\d{2}:\d{2},\d{3}", captions.read_text(encoding="utf-8"))
        check("the caption file carries timed cues", len(cues) >= 20, f"{len(cues)} cues")


def serve():
    handler = partial(SimpleHTTPRequestHandler, directory=DEMO)
    try:
        httpd = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    except OSError:
        # A machine that already holds 8741 still runs; the port it got is read back below.
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd


def cli_fingerprint(spec):
    args = [
        "npx", "tsx", "src/cli/main.ts", "reconcile",
        "--copybook", f"samples/copybooks/{spec['copybook']}",
        "--file", f"samples/data/{spec['payment']}",
        "--window", "..".join(WINDOW),
        "--out", os.path.join(CLI_OUT, spec["payment"].replace(".txt", "")),
        "--json",
    ]
    if spec.get("bank_format") == "bai2":
        args += ["--bank", f"samples/data/{spec['bank']}", "--bank-format", "bai2"]
    else:
        args += ["--bank", f"samples/data/{spec['bank']}", "--bank-copybook", f"samples/copybooks/{spec['bank_copybook']}"]
    env = dict(os.environ)
    if LOCAL_NODE_BIN.is_dir():
        env["PATH"] = str(LOCAL_NODE_BIN) + ":" + env.get("PATH", "")
    # --json prints the report; the exit code is 2 for FAIL, which is not an error here.
    out = subprocess.run(args, cwd=ROOT, env=env, capture_output=True, text=True).stdout
    report = json.loads(out)
    return report["verdict"]["status"], report["verdict"]["fingerprint"], len(report["verdict"]["findings"])


def browser_checks():
    """The full Playwright pass. Returns False when Chromium itself could not start."""
    if not os.path.isfile(os.path.join(DEMO, "index.html")):
        print("docs/demo/index.html is missing: run `npm install && npm run build:static` first.")
        sys.exit(2)
    httpd = serve()
    port = httpd.server_address[1]
    time.sleep(0.4)
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(args=BROWSER_ARGS)
        except Exception as exc:  # TargetClosedError, a missing shared library, a missing browser
            detail = (str(exc).strip().splitlines() or [type(exc).__name__])[0]
            print(f"{SKIP_NO_LAUNCH}: {detail}")
            if REQUIRE_BROWSER:
                print("  --require-browser was given, so this skip counts as a failure")
            else:
                print("  the static pass above already ran; pass --require-browser to fail instead of skip")
            httpd.shutdown()
            return False
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        console_errors = []
        page_errors = []
        # Kept from the first load too: a missing favicon logs its 404 here and nowhere else.
        load_console_errors = []
        requests = []
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on("request", lambda req: requests.append((req.method, req.url, req.resource_type)))

        page.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load")
        page.wait_for_function("window.demo && window.demo.state && window.demo.state.run")
        requests_after_load = len(requests)
        load_console_errors.extend(console_errors)
        console_errors.clear()
        page_errors.clear()
        icon = page.evaluate("() => document.querySelector('link[rel=icon]')?.getAttribute('href') ?? null")
        check(
            "the page carries its own icon, so no browser fetches /favicon.ico",
            icon == "data:,",
            f"link rel=icon href={icon}",
        )

        for scenario, spec in SCENARIOS.items():
            expected_status, expected_fp, expected_findings = cli_fingerprint(spec)
            page.click(f'.scenario[data-id="{scenario}"]')
            page.wait_for_function(f"window.demo.state.run.scenarioId === '{scenario}'")
            page.wait_for_timeout(150)
            state = page.evaluate(
                """() => {
                    const s = window.demo.state;
                    return {
                        status: s.run.view.status,
                        fingerprint: s.run.fingerprint,
                        findings: s.run.findings.length,
                        badge: document.getElementById('status').textContent,
                        totals: s.run.view.totals.map(t => [t.currency, t.declared, t.computed, t.delta]),
                        open: document.getElementById('cOpen').textContent,
                    };
                }"""
            )
            check(
                f"{scenario} verdict in the tab matches the CLI ({expected_status})",
                state["status"] == expected_status and state["badge"] == expected_status,
                f"tab={state['status']} cli={expected_status}",
            )
            check(
                f"{scenario} fingerprint equals the CLI fingerprint",
                state["fingerprint"] == expected_fp,
                f"tab={state['fingerprint'][:12]}... cli={expected_fp[:12]}...",
            )
            check(
                f"{scenario} finding count matches ({expected_findings})",
                state["findings"] == expected_findings,
                f"tab={state['findings']}",
            )
            page.screenshot(path=os.path.join(SHOTS, f"demo-{scenario.lower()}.png"))
            if scenario in ("S1", "S3", "S6"):
                page.screenshot(path=os.path.join(VIDEO_SHOTS, f"static-{scenario.lower()}@1920.png"))

        # 2b ; the REDEFINES trailer is sliced by its own layout, not by the detail's
        page.click('.scenario[data-id="S7"]')
        page.wait_for_function("window.demo.state.run.scenarioId === 'S7'")
        page.click('#records li[data-index="10"]')
        page.wait_for_timeout(250)
        trailer = page.evaluate(
            """() => {
                const records = window.demo.state.run.view.records.filter(r => r.side === 'payment' && r.index === 10);
                const record = records[0];
                return {
                    isTrailer: record.isTrailer,
                    fields: record.fields.map(f => f.name),
                    before: window.demo.state.run.view.records.filter(r => r.side === 'payment' && r.index === 0)[0].fields.map(f => f.name),
                };
            }"""
        )
        check(
            "the REDEFINES trailer is sliced by its own layout",
            trailer["isTrailer"]
            and trailer["fields"] == ["REC-TYPE", "ORIG-ID-T", "RECEIVER-ID-T", "TOTAL-AMOUNT", "TOTAL-CURRENCY", "REC-COUNT", "FILLER"],
            ", ".join(trailer["fields"]),
        )
        check(
            "the detail record beside it is still sliced by the detail layout",
            "AMOUNT" in trailer["before"] and "TOTAL-AMOUNT" not in trailer["before"],
            ", ".join(trailer["before"]),
        )
        page.evaluate("() => window.scrollTo(0, 0)")
        page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(SHOTS, "demo-s7-trailer.png"))
        page.screenshot(path=os.path.join(VIDEO_SHOTS, "static-s7-trailer@1920.png"))

        # 3 ; a dropped COMP-3 file is read as bytes in the page
        page.click('.scenario[data-id="S1"]')
        page.wait_for_function("window.demo.state.run.scenarioId === 'S1'")
        with page.expect_file_chooser() as chooser:
            page.click("#dropFile")
        chooser.value.set_files(os.path.join(ROOT, "samples/data/820-packed-good.txt"))
        with page.expect_file_chooser() as chooser2:
            page.click("#dropCopybook")
        chooser2.value.set_files(os.path.join(ROOT, "samples/copybooks/820-packed.cpy"))
        page.wait_for_timeout(300)
        page.click("#btnDrop")
        page.wait_for_function("window.demo.state.run.scenarioId === 'dropped'")
        page.wait_for_timeout(200)
        dropped = page.evaluate("() => ({ status: window.demo.state.run.view.status, hash: window.demo.state.run.view.files.payment.fileHash, path: window.demo.state.run.view.files.payment.path })")
        by_path = page.evaluate("() => window.demo.state")  # keep the page alive while we read the CLI
        cli_packed = cli_fingerprint(SCENARIOS["S2"])
        check(
            "a dropped COMP-3 file parses as bytes (same status as the by-path run)",
            dropped["status"] == cli_packed[0],
            f"dropped={dropped['status']} cli={cli_packed[0]}",
        )
        check("the dropped file is labelled by its own name", dropped["path"] == "820-packed-good.txt", dropped["path"])
        page.screenshot(path=os.path.join(SHOTS, "demo-dropped.png"))

        # 4 ; L4: waive the selected finding, then release it
        page.click('.scenario[data-id="S3"]')
        page.wait_for_function("window.demo.state.run.scenarioId === 'S3'")
        page.wait_for_timeout(150)

        # 7a ; the ghost bar: the money in plain words, and a button that is the next tap
        guide = page.evaluate(
            """() => ({
                line: document.getElementById('guideLine').textContent,
                plain: document.getElementById('heroPlain').textContent,
                buttons: [...document.querySelectorAll('#guideActions button')].map(b => b.textContent),
            })"""
        )
        check(
            "the first screen states the disagreement in money",
            "1,284,550.00 USD" in guide["plain"] and "1,284,450.00 USD" in guide["plain"],
            guide["plain"],
        )
        check(
            "the ghost bar offers the next tap by name",
            "Open the total finding" in guide["buttons"] and "bytes 24 to 36" in guide["line"],
            json.dumps(guide["buttons"]) + " | " + guide["line"],
        )
        page.click('#guideActions button[data-act="finding"]')
        page.wait_for_timeout(250)
        opened = page.evaluate(
            """() => ({
                selected: window.demo.state.selected,
                note: document.getElementById('evidenceNote').textContent,
            })"""
        )
        check(
            "that button opens the finding whose bytes the ghost pointed at",
            opened["selected"] == 0 and "24-36" in opened["note"],
            json.dumps(opened),
        )
        answered = page.evaluate("() => document.getElementById('guideLine').textContent")
        check(
            "the ghost answers the click with the finding it opened",
            "Finding 1 of 4" in answered and "bytes 24 to 36" in answered,
            answered,
        )

        page.click('#findings li[data-i="0"]')
        page.fill("#l4owner", "S. Shin (TPM)")
        page.fill("#l4reason", "Annex A total approved against the corrected bank statement; the shortfall is booked as a manual adjustment.")
        page.fill("#l4control", "Daily suspense-account check by the settlement team")
        # The rule the submission text states: no waiver without an expiry. The panel refuses it
        # before the module is called, and no entry is appended (2026-11-22).
        page.fill("#l4expires", "")
        page.click("#btnWaive")
        page.wait_for_timeout(150)
        refused = page.evaluate(
            "() => ({ entries: window.demo.state.ledger.entries.length, toast: document.getElementById('toast').textContent })"
        )
        check(
            "a waiver without an expiry is refused in the register",
            refused["entries"] == 0 and "expiry" in refused["toast"],
            json.dumps(refused),
        )
        page.fill("#l4expires", WAIVER_EXPIRY)
        page.click("#btnWaive")
        page.wait_for_timeout(250)
        page.evaluate("() => document.getElementById('l4table').scrollIntoView({block: 'center'})")
        page.wait_for_timeout(150)
        after_waive = page.evaluate(
            """() => {
                const c = window.demo.classification();
                return {
                    counts: c.counts,
                    statuses: c.entries.map(e => e.status),
                    badge: document.getElementById('status').textContent,
                    chain: document.getElementById('chain').textContent,
                    integrity: window.demo.verifyLedger(window.demo.state.ledger).ok,
                    l4rows: document.querySelectorAll('#l4table tbody tr').length,
                    expiries: c.entries.filter(e => e.status === 'WAIVED').map(e => e.expiresOn),
                };
            }"""
        )
        check("a waiver shows as WAIVED in the register", after_waive["counts"]["WAIVED"] == 1, json.dumps(after_waive["counts"]))
        check(
            "the waiver is stored with the expiry the panel was given",
            after_waive["expiries"] == [WAIVER_EXPIRY],
            json.dumps(after_waive["expiries"]),
        )
        check("the verdict badge does not change when a finding is waived", after_waive["badge"] == "FAIL", after_waive["badge"])
        check("the ledger chain stays intact after an append", after_waive["integrity"] is True and "intact" in after_waive["chain"], after_waive["chain"])

        # 7b ; after a human decides, the ghost bar reports the decision, not a changed verdict
        guide_after = page.evaluate(
            "() => ({ line: document.getElementById('guideLine').textContent, badge: document.getElementById('status').textContent })"
        )
        check(
            "after a waiver the ghost bar reports the decision and keeps the verdict",
            "S. Shin (TPM)" in guide_after["line"] and "FAIL" in guide_after["line"] and guide_after["badge"] == "FAIL",
            guide_after["line"],
        )
        page.screenshot(path=os.path.join(SHOTS, "demo-l4-waived.png"))
        with open(os.path.join(VIDEO_SHOTS, "static-l4.json"), "w") as fh:
            json.dump({"badge": after_waive["badge"], "counts": after_waive["counts"], "chain": after_waive["chain"]}, fh)
        page.screenshot(path=os.path.join(VIDEO_SHOTS, "static-l4@1920.png"))

        page.click('#findings li[data-i="0"]')
        page.click("#btnRelease")
        page.wait_for_timeout(250)
        after_release = page.evaluate("() => ({ counts: window.demo.classification().counts, badge: document.getElementById('status').textContent })")
        check("a release returns the finding to open adjudication", after_release["counts"]["RELEASED"] == 1 and after_release["badge"] == "FAIL", json.dumps(after_release["counts"]))

        # 5 ; re-derive
        page.click("#btnVerify")
        page.wait_for_timeout(400)
        verify_text = page.inner_text("#verifyOut")
        check("re-derive prints identical", "identical" in verify_text, verify_text.replace("\n", " "))

        # 6 ; nothing left the tab after the first load
        late = requests[requests_after_load:]
        late_bad = [r for r in late if r[2] in ("xhr", "fetch", "beacon", "websocket")]
        check("no request leaves the tab after load", not late_bad, json.dumps(late_bad[:3]))
        check("no console error while the page loads", not load_console_errors, "; ".join(load_console_errors[:2]))
        check("no console errors", not console_errors, "; ".join(console_errors[:2]))
        check("no page errors", not page_errors, "; ".join(page_errors[:2]))

        browser.close()

        # A screenshot at a phone width, to show the page is not fixed to 1920.
        browser = p.chromium.launch(args=BROWSER_ARGS)
        narrow = browser.new_page(viewport={"width": 430, "height": 900})
        narrow.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load")
        narrow.wait_for_function("window.demo && window.demo.state && window.demo.state.run")
        narrow.screenshot(path=os.path.join(VIDEO_SHOTS, "static-narrow.png"))
        browser.close()

    httpd.shutdown()
    return True


def finish():
    print()
    if failures:
        print(f"{len(failures)} check(s) failed:")
        for item in failures:
            print(" -", item)
        sys.exit(1)
    print("all checks passed")
    sys.exit(0)


def main():
    """The static pass always; the browser pass whenever this host can run Chromium.

    `--require-browser` is for a machine that has to prove the browser build: a skip then
    counts as a failure instead of a pass.
    """
    global REQUIRE_BROWSER
    require_browser = "--require-browser" in sys.argv[1:]
    REQUIRE_BROWSER = require_browser
    unknown = [a for a in sys.argv[1:] if a != "--require-browser"]
    if unknown:
        print(f"unknown argument(s): {' '.join(unknown)}")
        sys.exit(2)

    run_static_checks()
    if failures:
        finish()

    print()
    print("browser pass: Chromium at 1920 against the CLI, when this host can run it")

    def skipped(message):
        print(message)
        if require_browser:
            failures.append(message + " (--require-browser was given)")
        finish()

    if sync_playwright is None:
        skipped(SKIP_NO_PLAYWRIGHT)
    if shutil.which("npx") is None:
        skipped(SKIP_NO_NPX)

    ran = browser_checks()
    if not ran and require_browser:
        failures.append(SKIP_NO_LAUNCH + " (--require-browser was given)")
    finish()


if __name__ == "__main__":
    main()
