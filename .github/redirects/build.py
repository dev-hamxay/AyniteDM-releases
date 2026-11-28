"""Builds the GitHub Pages site of this repository now that the website lives at https://adm.aynitesoft.com/.

Every page the old site had (and every page of the new site) becomes a small page that sends visitors and search
engines to the same page on adm.aynitesoft.com: a canonical link, an immediate refresh and a script that keeps the
query and the #anchor. Unknown addresses get a 404 page that does the same. The files installed copies of ADM still
read from here are kept: ads.json (the house-ad feed of ADM 1.7.0 to 1.8.0) and downloads/ (fetched by the workflow).

    python3 .github/redirects/build.py out
"""
from __future__ import annotations

import html
import json
import os
import re
import shutil
import sys
import urllib.request

NEW = "https://adm.aynitesoft.com/"
BASE = "/AyniteDM-releases/"            # where GitHub Pages serves this repository
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
SKIP_DIRS = {"src", "scripts", "public", "node_modules", "dist", "entries"}


def stub(target: str, root: bool = False) -> str:
    t = html.escape(target, quote=True)
    js_target = json.dumps(target)
    # ADM 1.7.0 opened the add-on section as <site>/#extension; it is its own page now
    extra = (f'if(location.hash==="#extension"){{t={json.dumps(NEW + "browser-extension/")};h="";}}' if root else "")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Aynite Download Manager has moved to adm.aynitesoft.com</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="canonical" href="{t}">
<meta http-equiv="refresh" content="0; url={t}">
<script>var t={js_target},h=location.search+location.hash;{extra}location.replace(t+h);</script>
</head>
<body style="font-family:system-ui,sans-serif;margin:3rem 1rem;text-align:center">
<p>The Aynite Download Manager website has moved to <a href="{t}">{t}</a>.</p>
</body>
</html>
"""


NOT_FOUND = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Aynite Download Manager has moved to adm.aynitesoft.com</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<script>var b={json.dumps(BASE)},p=location.pathname;p=p.indexOf(b)===0?p.slice(b.length):p.replace(/^\\//,"");
location.replace({json.dumps(NEW)}+p+location.search+location.hash);</script>
</head>
<body style="font-family:system-ui,sans-serif;margin:3rem 1rem;text-align:center">
<p>The Aynite Download Manager website has moved to <a href="{NEW}">{NEW}</a>.</p>
</body>
</html>
"""


def old_pages() -> set[str]:
    """Paths of the pages the old site had: every folder of website/ with an index.html."""
    found = {""}
    for root, dirs, files in os.walk("website"):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        if "index.html" in files:
            rel = os.path.relpath(root, "website").replace("\\", "/")
            found.add("" if rel == "." else rel + "/")
    return found


def new_pages() -> set[str]:
    try:
        text = urllib.request.urlopen(NEW + "sitemap.xml", timeout=30).read().decode("utf-8")
    except Exception as e:  # noqa: BLE001 - the old pages alone are still a complete set
        print("could not read the new sitemap:", e)
        return set()
    return {loc[len(NEW):] for loc in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", text)
            if loc.startswith(NEW) and (loc.endswith("/") or loc == NEW)}


def main() -> int:
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    pages = old_pages() | new_pages()
    for p in sorted(pages):
        folder = os.path.join(OUT, p)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "index.html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(stub(NEW + p, root=(p == "")))
    with open(os.path.join(OUT, "privacy.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(stub(NEW + "privacy.html"))
    with open(os.path.join(OUT, "404.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(NOT_FOUND)
    # Crawlers may read the redirects (they need to, to follow them); no sitemap here any more.
    with open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("User-agent: *\nAllow: /\n")
    for keep in ("ads.json", "b2588fdfd57248248b76154eb78098fc.txt", "logo.svg", "favicon-32.png"):
        src = os.path.join("website", "public", keep)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(OUT, keep))
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    print(f"{len(pages) + 1} redirect pages, 404.html, robots.txt and ads.json written to {OUT}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
