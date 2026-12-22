#!/usr/bin/env python3
"""Add ?v=<first 10 hex of the file's sha256> to the style, script and icon links of every HTML page in SITE.
Usage: python3 tools/stamp_assets.py _site
A changed file gets a new address, so a browser or CDN that keeps the old copy for hours still loads the new one. Reads and writes local files only.
Fails (exit 1) if a page links one of these assets and the file is not in SITE."""
import hashlib
import os
import re
import sys

ASSETS = ("style.css", "app.js", "wiki.js", "play.js", "404.js", "favicon.svg")
LINK = re.compile(r'(<(?:link|script)\b[^>]*?\s(?:href|src)=")((?:\.\./)*/?|/)(' + "|".join(re.escape(a) for a in ASSETS) + r')(")')


def stamp(site):
    sums = {}
    for a in ASSETS:
        p = os.path.join(site, a)
        if os.path.isfile(p):
            with open(p, "rb") as f:
                sums[a] = hashlib.sha256(f.read()).hexdigest()[:10]
    changed = 0
    for base, _dirs, names in os.walk(site):
        for name in names:
            if not name.endswith(".html"):
                continue
            path = os.path.join(base, name)
            with open(path, encoding="utf-8") as f:
                text = f.read()

            def sub(m):
                if m.group(3) not in sums:
                    raise SystemExit(f"fail: {os.path.relpath(path, site)} links {m.group(3)} but it is not in the site")
                return f"{m.group(1)}{m.group(2)}{m.group(3)}?v={sums[m.group(3)]}{m.group(4)}"

            new = LINK.sub(sub, text)
            if new != text:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(new)
                changed += 1
    return changed


if __name__ == "__main__":
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        raise SystemExit("usage: stamp_assets.py SITE_DIR")
    print(f"stamped {stamp(sys.argv[1])} pages")
