#!/usr/bin/env python3
"""Write SITE/manifest.json: every file of the built site (except the manifest itself) with its size and sha256.
Usage: python3 tools/make_manifest.py _site
The server that mirrors the site checks each fetched file against this list. Only local files are read; nothing is sent anywhere.
Fails (exit 1) on a path outside [A-Za-z0-9._/-], a leading dot, a symlink, an unlisted file type, or limits exceeded."""
import datetime as dt
import hashlib
import json
import os
import re
import sys

ALLOWED = {".html", ".css", ".js", ".json", ".svg", ".png", ".webp", ".ico", ".txt", ".xml", ".woff2"}
PATH_OK = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9._-]*(?:/[A-Za-z0-9_-][A-Za-z0-9._-]*)*")
MAX_FILES, MAX_TOTAL, MAX_MANIFEST = 2000, 20 * 1024 * 1024, 64 * 1024


def build(root):
    files, total, seen = [], 0, set()
    for base, dirs, names in os.walk(root, followlinks=False):
        dirs.sort()
        for d in dirs:
            if os.path.islink(os.path.join(base, d)):
                raise SystemExit(f"fail: {os.path.relpath(os.path.join(base, d), root)}: symlinked folder")
        for name in sorted(names):
            full = os.path.join(base, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            if rel == "manifest.json":
                continue
            if os.path.islink(full) or not os.path.isfile(full):
                raise SystemExit(f"fail: {rel}: not a regular file")
            if not PATH_OK.fullmatch(rel):
                raise SystemExit(f"fail: {rel}: path not allowed")
            if os.path.splitext(rel)[1] not in ALLOWED:
                raise SystemExit(f"fail: {rel}: file type not allowed")
            if rel.casefold() in seen:
                raise SystemExit(f"fail: {rel}: name clashes with another file when case is ignored")
            seen.add(rel.casefold())
            with open(full, "rb") as f:
                data = f.read()
            total += len(data)
            files.append({"path": rel, "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)})
    if len(files) > MAX_FILES or total > MAX_TOTAL:
        raise SystemExit(f"fail: {len(files)} files, {total} bytes: over the limit")
    return {"version": 1, "generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "files": files}


def main(argv):
    if len(argv) != 2 or not os.path.isdir(argv[1]):
        raise SystemExit("usage: make_manifest.py SITE_DIR")
    m = build(argv[1])
    text = json.dumps(m, separators=(",", ":"))
    if len(text) > MAX_MANIFEST:
        raise SystemExit(f"fail: manifest is {len(text)} bytes, over {MAX_MANIFEST}")
    with open(os.path.join(argv[1], "manifest.json"), "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(f"manifest: {len(m['files'])} files, {len(text)} bytes")


if __name__ == "__main__":
    main(sys.argv)
