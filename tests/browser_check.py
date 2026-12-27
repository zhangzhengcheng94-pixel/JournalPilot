"""Optional UI checks with Playwright. Only the temporary profile receives fictional manuscripts."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sample = {
    "name": "sample.txt",
    "mimeType": "text/plain",
    "buffer": (
        "城市公共交通与就业可达性\n摘要：比较城市公共交通可达性。\n关键词：公交\n"
        "Abstract: Comparing access to jobs by public transport.\nKeywords: transport"
    ).encode(),
}


def check_evidence(page):
    def action(name):
        page.locator(f'[data-act="{name}"]:visible').first.click(timeout=8000)

    def close():
        page.locator('#modal [data-act="close"]').first.click()

    page.locator(".proofLink.hasProof").first.click(timeout=10000)
    page.wait_for_selector('.proofPaper a[href^="https://doi.org/10."]')
    if os.getenv("PILOT_PROOF"):
        page.screenshot(path=os.environ["PILOT_PROOF"])
    # Simulate a blocked clipboard. The real system clipboard stays untouched.
    page.evaluate("Object.defineProperty(navigator, 'clipboard', {value: {}})")
    action("copyReason")
    text = page.locator("#copyText").input_value()
    assert "https://doi.org/10." in text and "Shared topics" in text
    assert page.locator("#abstract").input_value() not in text
    action("back")
    action("fullFromProof")
    page.wait_for_selector("#modal .paper, #modal h3")
    action("back")
    page.wait_for_selector(".proofPaper")
    close()
    checks = page.locator("[data-quick]")
    for idx in range(2):
        checks.nth(idx).check()
    action("compare")
    page.wait_for_selector("#modal table.compare")
    assert page.locator(".compare tr").first.locator("td").count() == 2
    close()
    with page.expect_response("**/api/list"):
        action("relatedOnly")
    page.wait_for_selector('[data-act="relatedOnly"][aria-pressed="true"]')
    assert page.locator(".proofLink.hasProof").count() == page.locator("[data-journal]").count()
    jid = checks.first.get_attribute("data-quick")
    abstract = page.locator("#abstract").input_value()
    action("refs")
    payload = f"TY  - JOUR\nSN  - {jid}\nAU  - PrivateExample\nTI  - PrivateStudy\nER  -\n"
    ris = payload * 2 + "TY  - JOUR\nJF  - No journal example 123987\nER  -"
    page.locator("#refFile").set_input_files(
        {"name": "refs.ris", "mimeType": "text/plain", "buffer": ris.encode()}
    )
    expect(page.locator("#refText")).to_have_value(ris)
    action("previewRefs")
    page.wait_for_selector("[data-reference]")
    assert page.locator(".refStats strong").all_inner_texts() == ["1", "1", "1"]
    action("applyRefs")
    page.wait_for_selector(".refFlag")
    assert page.locator("[data-quick]:checked").count() == 0
    for fmt in ("csv", "report"):
        action("export")
        with page.expect_download() as saved:
            action(fmt)
        content = Path(saved.value.path()).read_text(encoding="utf-8-sig")
        assert "https://doi.org/10." in content and "Times cited here" in content
        assert "PrivateExample" not in content and "PrivateStudy" not in content
        assert abstract and abstract not in content
    for language in ("en", "zh", "dual"):
        with page.expect_response("**/api/list"):
            page.locator(f'[data-act="locale"][data-value="{language}"]').click()
        page.wait_for_selector(".refFlag")
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.set_viewport_size({"width": 1440, "height": 980})
    action("refs")
    action("clearRefs")
    page.wait_for_selector(".refFlag", state="detached")
    print(
        "PASS · proof, compare, filter, RIS, reports, languages, mobile, clear references",
        flush=True,
    )


def check(browser, url):
    errors, blocked = [], []
    page = browser.new_page(viewport={"width": 1440, "height": 980})
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "request",
        lambda req: blocked.append(req.url) if not req.url.startswith(url.split("#")[0]) else None,
    )
    page.goto(url)
    page.wait_for_selector("[data-journal]", timeout=30000)
    if os.getenv("PILOT_SCREENSHOT"):
        page.screenshot(path=os.environ["PILOT_SCREENSHOT"])
    check_evidence(page)
    page.reload()
    page.wait_for_selector("[data-journal]")

    # Delay responses until after a conflicting action. Release only the held response.
    def pending(route):
        held.append(route)

    held = []
    page.route("**/api/parse", pending)
    with page.expect_request("**/api/parse"):
        page.locator("#file").set_input_files(sample)
    page.locator("#title").fill("User edits during a pending import")
    assert len(held) == 1
    held.pop().continue_()
    page.wait_for_load_state("networkidle")
    assert page.locator("#title").input_value() == "User edits during a pending import"
    page.unroute("**/api/parse", pending)
    page.reload()
    page.wait_for_selector("[data-journal]")
    page.route("**/api/list", pending)
    with page.expect_request("**/api/list"):
        page.locator("#matchBtn").click()
    page.locator('[data-act="clear"]').first.click()
    held.pop().continue_()
    page.wait_for_load_state("networkidle")
    assert not page.locator("[data-journal]").count()
    assert not page.locator("#title").input_value()
    page.unroute("**/api/list", pending)
    page.locator("#file").set_input_files(sample)
    page.wait_for_selector("[data-journal]")
    text = page.locator("#abstract").input_value()
    assert "Comparing" in text and "公共交通" in text
    assert not errors and not blocked, (errors, blocked)
    print("PASS · overlapping requests, clear, parallel import, zero external requests")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as home:
        proc = subprocess.Popen(
            [os.getenv("PILOT_PYTHON", sys.executable), str(ROOT / "main.py"), "--no-browser"],
            stdout=subprocess.PIPE,
            env={**os.environ, "JOURNALPILOT_HOME": home},
        )
        try:
            url = proc.stdout.readline().decode().strip()
            assert url.startswith("http://127.0.0.1:")
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.getenv("CHROME_BIN"), headless=True)
                check(browser, url)
                browser.close()
        finally:
            proc.terminate()
            proc.wait(timeout=20)
