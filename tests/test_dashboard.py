"""Exercise each offline edition in Chromium. Run directly with Playwright installed."""
import argparse
import csv
import io
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def download(page, lang):
    with page.expect_download() as dl:
        page.locator("#csv").press("Enter")
    raw = dl.value.path().read_text(encoding="utf-8-sig")
    rows = list(csv.reader(io.StringIO(raw), delimiter=";" if lang == "it" else ","))
    assert all(len(r) == len(rows[0]) for r in rows)
    return [[float(x.replace(",", ".")) if x else None for x in r] for r in rows[1:]]


def check(page, lang, width, docs, captures):
    loc = page.locator
    url = (docs / lang / "index.html").resolve().as_uri()
    def press(selector):
        item = loc(selector)
        item.tap() if width <= 768 else item.press("Enter")

    def verify(view, test):
        assert loc("main").get_attribute("data-view") == view
        assert loc("nav [aria-current=page]").get_attribute("data-page") == view
        assert loc("#" + view).is_visible()
        assert loc("#" + view + " .pick[aria-pressed=true]").get_attribute("data-test") == str(test)
        assert loc("#" + view + " .stamp").inner_text().startswith("Test " + str(test) + " ")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.evaluate("Array.from(document.querySelectorAll('rect[width]')).every(r=>parseFloat(r.getAttribute('width'))>=0)")

    page.goto(url)
    page.evaluate("document.fonts.ready")
    verify("scarti", 11)
    assert loc("html").get_attribute("lang").startswith(lang)
    assert loc("#activeRate").inner_text() == ("0,20%" if lang == "it" else "0.20%")
    assert loc("#medianRate").inner_text() == ("13,39%" if lang == "it" else "13.39%")
    assert ("in 41 test" in loc("#entryFinding").inner_text()) == (lang == "it")
    if captures:
        page.screenshot(path=captures/f"{lang}-{width}-portfolio.png", full_page=True)
    data = page.evaluate("JSON.parse(document.getElementById('data').textContent)")
    examples = {r["test"]:r for r in data["examples"]}
    rows = download(page, lang)
    assert len(rows) == 50
    for i, row in enumerate(rows, 1):
        extra = list(examples[i].values())[1:7] if i in examples else [None]*6
        assert row == list(data["renewals"][i-1].values()) + extra
    press("#art")
    assert loc("#art").get_attribute("aria-pressed") == "true"
    press("#bars")
    assert loc("#bars").get_attribute("aria-pressed") == "true"
    press("#flow")
    press("#distribution")
    loc("#rankPicker").press("End")
    press("#openTest")
    verify("scarti", 33)
    press("#scarti [data-test='11']")
    press("#business")
    verify("rinnovi", 11)
    if captures:
        page.screenshot(path=captures/f"{lang}-{width}-renewals.png", full_page=True)
    loc("#rho").press("Home")
    assert download(page,lang) == [[n,0]+[examples[n]["net_eur"]]*5 for n in (1,11)]
    loc("#rho").press("ArrowRight")
    assert "1%" in loc("#scale").inner_text()
    press("#reset")
    assert loc("#rho").input_value() == "10"
    assert download(page,lang) == [[n,10,examples[n]["net_eur"]]+list(examples[n].values())[-4:] for n in (1,11)]
    press("#rinnovi [data-test='1']")
    verify("rinnovi", 1)
    press("#back")
    verify("scarti", 1)
    assert not loc("#scarti .bar").count()
    press("#science [data-page='modelli']")
    assert loc("#modelli").is_visible()
    if captures:
        page.screenshot(path=captures/f"{lang}-{width}-models.png", full_page=True)
    for key, n in [("lower",41),("joint",13),("four",9),("any",50)]:
        press(f"button[data-filter='{key}']")
        assert loc("#matrix button:enabled").count() == n
    press("#matrix [data-index='11']")
    assert "Test 11 " in loc("#rowDetails").inner_text()
    assert download(page,lang) == [list(row.values()) for row in data["paired"]]
    press("nav [data-page='scarti']")
    verify("scarti", 1)
    press("#info")
    assert loc("dialog").is_visible()
    page.keyboard.press("Escape")
    assert not loc("dialog").is_visible()
    for prefix, section, tests in (("renewals-test","rinnovi",(1,11)),("test","scarti",(1,11,33))):
        for n in tests:
            link = f"{url}#{prefix}={n}"
            page.goto(link)
            page.wait_for_selector(f"#{section} [data-test='{n}'][aria-pressed=true]")
            verify(section,n)
            page.reload()
            verify(section,n)


def main():
    from playwright.sync_api import sync_playwright
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--docs", type=Path, default=ROOT/"docs")
    arg.add_argument("--captures", type=Path)
    args = arg.parse_args()
    if args.captures:
        args.captures.mkdir(parents=True,exist_ok=False)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"),args=["--disable-gpu"])
        print("Chromium",browser.version,flush=True)
        for width, height in ((1440,900),(768,1024),(390,844),(320,710)):
            for lang in ("it","en"):
                p = browser.new_page(viewport=dict(width=width,height=height),offline=True,
                                     is_mobile=width<=768,has_touch=width<=768,reduced_motion="reduce")
                p.set_default_timeout(6000)
                errors=[]
                p.on("pageerror",lambda e: errors.append(str(e)))
                p.on("console",lambda m: errors.append(m.text[:120]) if m.type=="error" else None)
                p.on("request",lambda r: errors.append(r.url[:120]) if r.url.startswith("http") else None)
                p.goto((args.docs/"index.html").resolve().as_uri())
                p.locator(f"a[hreflang='{lang}']").press("Enter")
                p.wait_for_selector("#activeRate")
                assert p.locator("html").get_attribute("lang").startswith(lang)
                check(p, lang, width, args.docs, args.captures)
                assert not errors, errors
                print(lang,width,height,"PASS",flush=True)
                p.close()
        browser.close()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
