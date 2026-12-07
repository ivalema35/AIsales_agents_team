"""Landing page ke section-wise screenshots + overflow/console audit.
Usage: python shoot_page.py <width> [lang]   -> dist/campaign/rh-7k3q9x/shots_<width>_<lang>/<section>.png
"""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
SITE = HERE / "dist" / "campaign" / "rh-7k3q9x"
W = int(sys.argv[1]); LANG = sys.argv[2] if len(sys.argv) > 2 else "en"
H = 844 if W < 600 else (1024 if W < 1000 else 800)
out = SITE / f"shots_{W}_{LANG}"; out.mkdir(exist_ok=True)
AUDIT = """() => {
  const vw = document.documentElement.clientWidth, bad = [];
  document.querySelectorAll('body *').forEach(el => {
    const r = el.getBoundingClientRect();
    if (r.width && (r.right > vw + 1 || r.left < -1)) {
      let p = el.parentElement, scroller = false;
      while (p && p !== document.body) { const o = getComputedStyle(p).overflowX; if (o === 'auto' || o === 'scroll' || o === 'hidden') { scroller = true; break; } p = p.parentElement; }
      if (!scroller) bad.push((el.tagName + '.' + (el.className.baseVal ?? el.className)).slice(0, 50) + ' ' + Math.round(r.left) + '..' + Math.round(r.right));
    }
  });
  const small = [...document.querySelectorAll('p,span,small,b,h4,li,a,button')].filter(e => e.children.length === 0 && e.textContent.trim() && parseFloat(getComputedStyle(e).fontSize) < 12 && e.getBoundingClientRect().width).length;
  return {vw, scrollW: document.documentElement.scrollWidth, overflow: bad.slice(0, 12), smallTextEls: small, docH: document.documentElement.scrollHeight};
}"""
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=1.5 if W < 600 else 1, is_mobile=W < 600, has_touch=W < 600, locale="gu-IN" if LANG == "gu" else "en-IN")
    page = ctx.new_page()
    msgs = []
    page.on("console", lambda m: msgs.append(f"{m.type}: {m.text[:140]}") if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: msgs.append("pageerror: " + str(e)[:140]))
    page.on("requestfailed", lambda r: msgs.append("reqfailed: " + r.url[-60:]))
    page.goto((SITE / "index.html").as_uri() + ("?lang=gu" if LANG == "gu" else ""))
    page.evaluate("document.fonts.ready")
    page.add_style_tag(content=".js .rv{opacity:1!important;transform:none!important}.sticky{display:none!important}")
    page.wait_for_timeout(600)
    for sid in ["top", "noticed", "fix", "preview", "compare", "market", "proof", "voices", "how", "video", "faq", "contact"]:
        el = page.query_selector("#" + sid)
        if sid == "market":                       # teeno tabs ek ek karke
            el.screenshot(path=str(out / "market_diy.png"))
            for t in ("crm", "fr"):
                page.click(f"#tab-{t}"); page.wait_for_timeout(150)
                el.screenshot(path=str(out / f"market_{t}.png"))
            page.click("#tab-diy")
            continue
        if el:
            el.screenshot(path=str(out / f"{sid}.png"))
    print(json.dumps(page.evaluate(AUDIT), ensure_ascii=False))
    print("console:", msgs[:8])
    b.close()
print("shots ->", out)
