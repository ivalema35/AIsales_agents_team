# -*- coding: utf-8 -*-
"""Site package sirf kuch leads ka banata hai (baaki live pages ko chhue bina): agent/state/site_pages_pkg.tgz (vps_site_pages.sh yahi naam padhta hai; vps_run.sh file ko usi naam se /root par rakhta hai).
Pehle build_site_pages.py <key> chala lo. Local checks: site shell include, noindex, no boss number, assets maujood, Jinja syntax.
  backend\venv\Scripts\python.exe agent/pages/pack_subset.py shyamal vistara blj namasya      (jinja2 sirf backend venv me hai)"""
import json
import os
import re
import shutil
import sys
import tarfile
from pathlib import Path

import jinja2

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "agent" / "state" / "site_dist"
TMP = REPO / "agent" / "state" / "_sp_subset"
OUT = REPO / "agent" / "state" / "site_pages_pkg.tgz"
keys = sys.argv[1:]
assert keys, "usage: pack_subset.py <key> [key ...]"
cfg = json.loads((REPO / "agent" / "pages" / "leads.json").read_text(encoding="utf-8"))
slugs = {l["key"]: l["slug"] for l in cfg["leads"]}
allp = json.loads((SRC / "pages.json").read_text(encoding="utf-8"))["pages"]
shutil.rmtree(TMP, ignore_errors=True)
(TMP / "templates" / "campaign").mkdir(parents=True)
(TMP / "assets" / "campaign").mkdir(parents=True)
keep = {}
for k in keys:
    s = slugs[k]
    t = allp[s]
    keep[s] = t
    shutil.copy(SRC / "templates" / t, TMP / "templates" / t)
    shutil.copytree(SRC / "assets" / "campaign" / s, TMP / "assets" / "campaign" / s)
(TMP / "pages.json").write_text(json.dumps({"pages": keep}, indent=2), encoding="utf-8")
env = jinja2.Environment(loader=jinja2.FileSystemLoader(str(TMP / "templates")), autoescape=True)
for slug, tpl in keep.items():
    for f in ("page.css", "page.js", "video.mp4", "poster.jpg", "e.gif", "logo.png", "email_banner.jpg", "fonts/inter.woff2", "fonts/space-grotesk.woff2"):
        assert (TMP / "assets" / "campaign" / slug / f).is_file(), (slug, f)
    t = (TMP / "templates" / tpl).read_text(encoding="utf-8")
    assert "noindex" in t and 'id="cmp"' in t and "wa.me/" in t, slug
    assert "99244" not in re.sub(r"\D", "", t), "boss number in " + slug
    assert "info@ivinfotech.com" not in t, "old info@ address in " + slug
    standalone = "{#- standalone-v2" in t
    assert standalone or ("include 'components/navbar.html'" in t and "include 'components/footer.html'" in t), "site shell missing: " + slug
    env.get_template(tpl)                                  # syntax compile only (includes resolve on the server)
with tarfile.open(OUT, "w:gz") as tf:
    tf.add(TMP / "templates", arcname="templates")
    tf.add(TMP / "assets", arcname="assets")
    tf.add(TMP / "pages.json", arcname="pages.json")
shutil.rmtree(TMP)
print("package", OUT.name, os.path.getsize(OUT) // 1024, "KB,", len(keep), "pages:", ", ".join(keep))
