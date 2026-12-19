# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["playwright==1.58.0"]
# ///
"""Check a local reading edition, including audio playback when available."""

from playwright.sync_api import sync_playwright, Error
import argparse
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("reader", type=Path)
args = p.parse_args()
if not __debug__:
    raise SystemExit("Run without -O")
with sync_playwright() as pw:
    try:
        browser = pw.chromium.launch(channel="chrome")
    except Error:
        browser = pw.chromium.launch()
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)[:140]))
    page.on(
        "console",
        lambda m: (
            errors.append(m.text[:120]) if "Content Security Policy" in m.text else None
        ),
    )

    def block(route):
        errors.append("Unexpected network request")
        route.abort()

    page.route(
        "**://**/*",
        lambda route: (
            block(route)
            if route.request.url.startswith(("http:", "https:"))
            else route.continue_()
        ),
    )
    page.goto(args.reader.resolve().as_uri(), timeout=120000)
    assert page.locator("input[type=file]").count() == 0
    page.locator("#play:enabled").wait_for(timeout=30000)
    assert page.evaluate(
        "()=>seq.length > 0 && seq.every(row=>row.r.length && (!row.note || row.note.length>=3))"
    )
    page.wait_for_function("()=>document.querySelector('#syntax').textContent.length>0")
    assert "unavailable" not in page.locator("#syntax").inner_text()
    if page.evaluate("()=>!!seq[index].a"):
        page.locator("#play").click()
        page.wait_for_function(
            "()=>document.querySelector('audio').currentTime>0.03", timeout=12000
        )
        print("MP3 playback verified")
    else:
        print("Device voice not tested")
    page.locator("#star").click()
    page.reload(timeout=120000)
    page.locator("#play:enabled").wait_for()
    assert page.evaluate("()=>bookmarks.size===1")
    page.locator("#books").click()
    page.locator("article a.reader").first.wait_for()
    assert any(
        a.get_attribute("href") == "./" + args.reader.name
        for a in page.locator("article a.reader").all()
    )
    for link in page.locator("article a.impact").all():
        assert link.get_attribute("href").startswith("https://")
        assert "JIF " in link.inner_text()
    page.locator("article button.save").first.click()
    page.locator("#favorites").click()
    assert page.locator("article").count() == 1
    search = page.get_by_role("searchbox")
    shelf_url = page.url
    title = page.locator("article a.reader").inner_text()
    search.fill(title[:12])
    assert page.locator("article").count() == 1
    marker = "pl-search-check-9721"
    search.fill(f"<{marker}>")
    search.press("Enter")
    assert page.url == shelf_url and page.locator("article").count() == 0
    assert page.locator(marker).count() == 0
    assert page.evaluate(
        """token => [localStorage, sessionStorage].every(
        store => !JSON.stringify(store).includes(token))""",
        marker,
    )
    search.fill("")
    assert page.locator("article").count() == 1
    search.focus()
    page.keyboard.insert_text("文" * 300)
    assert search.input_value() == "文" * 256
    page.reload()
    assert search.input_value() == ""
    assert page.locator("article").count() > 0
    print("Local search, storage and input limit OK.")
    browser.close()
    if errors:
        raise SystemExit(errors[:3])
    print("Notes, bookmarks and library OK. No HTTP request observed.")
