#!/usr/bin/env python3
"""Build the wiki: pull each listed project's Markdown docs (public repositories, GET only) and write static pages plus a search index.

Usage: python3 tools/pull_docs.py projects.json OUTDIR [--from-dir DIR]
  projects.json  {"projects": [{"id", "title", "repo", "branch", "docs", "summary", "files": [{"file", "title", "tags", "order"}]}]}
  OUTDIR         receives wiki/index.html, wiki/<project>/<page>.html and wiki/search-index.json
  --from-dir DIR read the Markdown from DIR/<project id>/<file> instead of GitHub (tests, offline builds)

Standard library only. Every piece of text is escaped; raw HTML in the source is shown as text, never passed on. Links go only to https://github.com/
or to other wiki pages; anything else becomes plain text. Images are not fetched (an image becomes its alt text). A project whose fetch fails is
not published: the run fails (exit 1), so the workflow keeps the previous deployment instead of publishing a wiki with a project missing.
Text that looks like a secret, a private path or an e-mail address (see SCAN) also fails the project; the message names the file and the pattern.
"""
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ID = re.compile(r"[a-z0-9][a-z0-9-]{0,40}")
REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
FILE = re.compile(r"[A-Za-z0-9_.-]{1,80}\.md")
SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCAN = {"private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "token": re.compile(r"\b(ghp_|gho_|ghs_|github_pat_|sk-)[A-Za-z0-9_]{16,}"),
        "home path": re.compile(r"/(?:home|Users)/[A-Za-z][A-Za-z0-9_.-]*/|[A-Za-z]:\\Users\\"), "e-mail address": re.compile(r"\b[\w.+-]+@(?![\w-]+\.(?:png|webp|jpe?g|gif|svg|avif)\b)[A-Za-z0-9][\w-]*\.[A-Za-z][\w.-]*\b")}
ALLOWED_MAIL = ("@users.noreply.github.com",)


def fetch(project, name):
    """The Markdown text of one docs file."""
    if FROM_DIR:
        with open(os.path.join(FROM_DIR, project["id"], name), encoding="utf-8") as f:
            return f.read()
    path = f"/repos/{project['repo']}/contents/{project['docs']}/{name}?ref={urllib.parse.quote(project['branch'])}"
    req = urllib.request.Request(API + path, headers={"Accept": "application/vnd.github.raw+json", "User-Agent": "wiki-pull",
                                                      "X-GitHub-Api-Version": "2022-11-28"})
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "section"


def strip_md(text):
    """Plain text of an inline Markdown string (for the index and headings)."""
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"[`*]", "", text)


class Ctx:
    def __init__(self, project, pages):
        self.project, self.pages = project, pages  # pages: file name -> page slug

    def link(self, url):
        """The href for a link, or None when the link is not allowed."""
        url = url.strip()
        if url.startswith("#"):
            return "#" + slug(url[1:])
        if url.startswith("https://github.com/"):
            return url
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", url) or url.startswith("//"):
            return None
        path, _, frag = url.partition("#")
        base = os.path.basename(path)
        if base in self.pages and "/" not in path.replace("./", "", 1):
            return self.pages[base] + ".html" + ("#" + slug(frag) if frag else "")
        norm = os.path.normpath(os.path.join(self.project["docs"], path))
        norm = "" if norm == "." else norm.lstrip("/")
        if norm.startswith(".."):
            return None
        return f"https://github.com/{self.project['repo']}/blob/{self.project['branch']}/{urllib.parse.quote(norm)}"


def with_code(text):
    """Escape text and turn `code` spans inside it into <code> (used inside bold and italic)."""
    parts = re.split(r"`([^`]+)`", text)
    return "".join(("<code>" + html.escape(x, quote=False) + "</code>") if n % 2 else html.escape(x, quote=False) for n, x in enumerate(parts))


def inline(text, ctx):
    out, i = [], 0
    pat = re.compile(r"\[!\[([^\]]*)\]\([^)\s]*\)\]\(([^)\s]+)\)|`([^`]+)`|\*\*([^*]+)\*\*|(?<![\w*])\*([^*\s][^*]*)\*(?![\w*])|!?\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
    for m in pat.finditer(text):
        out.append(html.escape(text[i:m.start()], quote=False))
        badge_alt, badge_url, code, bold, em, label, url = m.groups()
        if badge_url is not None:
            href = ctx.link(badge_url)
            lab = html.escape(badge_alt, quote=False)
            out.append(f'<a href="{html.escape(href, quote=True)}">{lab}</a>' if href else lab)
        elif code is not None:
            out.append("<code>" + html.escape(code, quote=False) + "</code>")
        elif bold is not None:
            out.append("<strong>" + with_code(bold) + "</strong>")
        elif em is not None:
            out.append("<em>" + with_code(em) + "</em>")
        elif m.group(0).startswith("!"):
            out.append(html.escape(label, quote=False))
        else:
            href = ctx.link(url)
            lab = html.escape(label, quote=False)
            out.append(f'<a href="{html.escape(href, quote=True)}">{lab}</a>' if href else lab)
        i = m.end()
    out.append(html.escape(text[i:], quote=False))
    return "".join(out)


def render(md, ctx):
    """(html, sections, title). sections: [{"id", "title", "text"}] for the index."""
    lines = md.replace("\r", "").split("\n")
    body, sections, title = [], [{"id": "", "title": "", "text": []}], ""
    ids, used, i = {}, set(), 0

    def add_text(t):
        sections[-1]["text"].append(strip_md(t))

    def uid(t):
        s = slug(t); n = ids.get(s, 0)
        cand = s if n == 0 else f"{s}-{n}"
        while cand in used:
            n += 1
            cand = f"{s}-{n}"
        ids[s] = n + 1
        used.add(cand)
        return cand

    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            lang = ln[3:].strip().split(" ")[0] or "text"
            j, buf = i + 1, []
            while j < len(lines) and not lines[j].startswith("```"):
                buf.append(lines[j]); j += 1
            note = '<p class="cap">diagram source (not drawn here)</p>' if lang == "mermaid" else ""
            body.append(note + "<pre><code>" + html.escape("\n".join(buf), quote=False) + "</code></pre>")
            if lang != "mermaid":
                add_text("\n".join(buf))
            i = j + 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*?)(?:\s+#+)?\s*$", ln)
        if m:
            lvl, t = len(m.group(1)), m.group(2)
            if lvl == 1 and not title:
                title = strip_md(t)
            else:
                hid = uid(strip_md(t))
                h = min(lvl + 1, 4) if lvl > 1 else 2
                body.append(f'<h{h} id="{hid}"><a class="anchor" href="#{hid}">#</a> {inline(t, ctx)}</h{h}>')
                sections.append({"id": hid, "title": strip_md(t), "text": []})
            i += 1
            continue
        if re.match(r"^\s*\|.*\|\s*$", ln) and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            rows, j = [], i
            while j < len(lines) and re.match(r"^\s*\|.*\|\s*$", lines[j]):
                rows.append([c.strip() for c in lines[j].strip().strip("|").split("|")]); j += 1
            head, data = rows[0], rows[2:]
            t = "<div class=\"tablewrap\"><table><thead><tr>" + "".join(f"<th>{inline(c, ctx)}</th>" for c in head) + "</tr></thead><tbody>"
            for r in data:
                t += "<tr>" + "".join(f"<td>{inline(c, ctx)}</td>" for c in r) + "</tr>"
                add_text(" ".join(r))
            body.append(t + "</tbody></table></div>")
            i = j
            continue
        if re.match(r"^\s*([-*])(\s*\1){2,}\s*$", ln):
            body.append("<hr>"); i += 1; continue
        m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", ln)
        if m:
            ordered = m.group(2)[0].isdigit()
            items, j = [], i
            while j < len(lines):
                mm = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", lines[j])
                if mm:
                    items.append(mm.group(3)); j += 1
                elif lines[j].startswith("  ") and lines[j].strip() and items:
                    items[-1] += " " + lines[j].strip(); j += 1
                else:
                    break
            tag = "ol" if ordered else "ul"
            body.append(f"<{tag}>" + "".join(f"<li>{inline(x, ctx)}</li>" for x in items) + f"</{tag}>")
            for x in items:
                add_text(x)
            i = j
            continue
        if ln.startswith(">"):
            j, buf = i, []
            while j < len(lines) and lines[j].startswith(">"):
                buf.append(lines[j].lstrip("> ").rstrip()); j += 1
            body.append("<blockquote><p>" + inline(" ".join(buf), ctx) + "</p></blockquote>")
            add_text(" ".join(buf))
            i = j
            continue
        if re.match(r"^\s*(-{3,}|\*{3,})\s*$", ln):
            body.append("<hr>"); i += 1; continue
        if not ln.strip():
            i += 1; continue
        j, buf = i, []
        while j < len(lines) and lines[j].strip() and not re.match(r"^(#{1,4}\s|```|>|\s*([-*]|\d+\.)\s|\s*\|)", lines[j]):
            buf.append(lines[j].strip()); j += 1
        if not buf:
            buf, j = [ln.strip()], i + 1
        para = " ".join(buf)
        body.append("<p>" + inline(para, ctx) + "</p>")
        add_text(para)
        i = j
    out = []
    for s in sections:
        t = re.sub(r"\s+", " ", " ".join(s["text"])).strip()
        if s["title"] or t:
            out.append({"id": s["id"], "title": s["title"], "text": t[:4000]})
    return "\n".join(body), out, title


def shell():
    """Header and footer of the site pages, taken from docs.html so the wiki always matches them. Relative links are fixed per depth."""
    with open(os.path.join(SITE, "docs.html"), encoding="utf-8") as f:
        t = f.read()
    a, b = t.index('<p class="back">'), t.index("<footer>")
    head = re.sub(r"<title>[^<]*</title>\n<meta name=\"description\" content=\"[^\"]*\">", "<title>@@TITLE@@</title>\n<meta name=\"description\" content=\"@@DESC@@\">", t[:a], count=1)
    if "@@TITLE@@" not in head:
        raise ValueError("docs.html head has changed shape")
    quick = '<ul>\n    <li><a href="./">home</a></li>\n    <li><a href="docs.html">project docs</a></li>\n    <li><a href="wiki/index.html">wiki: install guides and docs</a></li>\n  </ul>'
    head, n = re.subn(r"<ul>\s*<li><a href=\"\./\">home</a></li>.*?</ul>", lambda m: quick, head, count=1, flags=re.S)
    if n != 1:
        raise ValueError("docs.html quick links have changed shape")
    return head, t[b:]


def depth_fix(text, depth):
    """Prefix the shell's relative links so they work from wiki/ (depth 1) or wiki/<project>/ (depth 2)."""
    pre = "../" * depth
    return re.sub(r'(href|src)="(?!https?:|#|data:|mailto:)([^"]*)"', lambda m: f'{m.group(1)}="{pre}{m.group(2)}"', text)


def with_scripts(foot, depth):
    s = depth_fix(foot, depth)
    app = f'<script src="{"../" * depth}app.js"></script>'
    if app not in s:
        raise ValueError("docs.html script tag has changed shape")
    return s.replace(app, app + f'\n<script src="{"../" * depth}wiki.js"></script>')


def main():
    global FROM_DIR
    args = [a for a in sys.argv[1:] if a != "--from-dir"]
    FROM_DIR = None
    if "--from-dir" in sys.argv:
        FROM_DIR = sys.argv[sys.argv.index("--from-dir") + 1]
        args = [a for a in args if a != FROM_DIR]
    cfg_path, out = args[0], args[1]
    with open(cfg_path, encoding="utf-8") as f:
        cfg = json.load(f)
    head0, foot0 = shell()
    written, failed, index, projects_out = 0, 0, [], []
    seen_ids = set()
    for p in cfg["projects"]:
        if not (ID.fullmatch(p["id"]) and REPO.fullmatch(p["repo"]) and all(FILE.fullmatch(x["file"]) for x in p["files"])):
            print(f"fail {p.get('id')}: bad manifest entry", file=sys.stderr)
            failed += 1
            continue
        files = sorted(p["files"], key=lambda x: x.get("order", 99))
        pages = {x["file"]: slug(x["file"][:-3]) for x in files}
        if len(set(pages.values())) != len(pages) or p["id"] in seen_ids:
            print(f"fail {p['id']}: duplicate project id or page name", file=sys.stderr)
            failed += 1
            continue
        seen_ids.add(p["id"])
        ctx, built = Ctx(p, pages), []
        try:
            for x in files:
                md = fetch(p, x["file"])
                for name, pat in SCAN.items():
                    hit = next((m for m in pat.finditer(md) if not (name == "e-mail address" and m.group(0).endswith(ALLOWED_MAIL))), None)
                    if hit:
                        raise ValueError(f"{x['file']}: looks like a {name}")
                body, secs, title = render(md, ctx)
                built.append((x, body, secs, title or x["title"]))
        except (OSError, urllib.error.URLError, ValueError, TimeoutError) as e:
            print(f"fail {p['id']}: {e}", file=sys.stderr)
            failed += 1
            continue
        os.makedirs(os.path.join(out, "wiki", p["id"]), exist_ok=True)
        nav = "".join(f'<li><a href="{pages[x["file"]]}.html">{html.escape(x["title"], quote=False)}</a></li>' for x in files)
        for x, body, secs, title in built:
            pslug = pages[x["file"]]
            toc = "".join(f'<li><a href="#{s["id"]}">{html.escape(s["title"], quote=False)}</a></li>' for s in secs if s["id"])
            tags = "".join(f'<span class="tag">{html.escape(t, quote=False)}</span> ' for t in x.get("tags", []))
            src = f"https://github.com/{p['repo']}/blob/{p['branch']}/{p['docs']}/{x['file']}"
            content = (
                f'<p class="back"><a href="../index.html">&larr; wiki</a> &nbsp; <a href="../../">main page</a> &nbsp; '
                f'<a href="https://github.com/{p["repo"]}">{html.escape(p["title"], quote=False)} on GitHub</a></p>\n'
                f'<div class="wikipage"><nav class="wikinav" aria-label="{html.escape(p["title"], quote=True)} pages"><h2 class="qh">{html.escape(p["title"], quote=False).upper()}</h2><ul>{nav}</ul>'
                f'<h2 class="qh">ON THIS PAGE</h2><ul>{toc}</ul></nav>\n'
                f'<article class="wiki"><h1>{html.escape(title, quote=False)}</h1><p class="meta">{tags}'
                f'<a href="{html.escape(src, quote=True)}">source in the repository</a></p>\n{body}\n</article></div>\n')
            h = head0.replace("@@TITLE@@", html.escape(f"{title} | {p['title']} wiki", quote=True)).replace("@@DESC@@", html.escape(f"{title}: {p['title']} documentation.", quote=True))
            doc = depth_fix(h, 2).replace("<body>", '<body data-wiki="page" data-root="../../">') + content + with_scripts(foot0, 2)
            with open(os.path.join(out, "wiki", p["id"], pslug + ".html"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(doc)
            for s in secs:
                index.append({"p": p["id"], "page": title, "url": f"{p['id']}/{pslug}.html" + ("#" + s["id"] if s["id"] else ""),
                              "t": s["title"] or title, "tags": x.get("tags", []), "x": s["text"]})
        projects_out.append({"id": p["id"], "title": p["title"], "summary": p.get("summary", ""), "repo": p["repo"],
                             "pages": [{"title": x["title"], "url": f"{p['id']}/{pages[x['file']]}.html", "tags": x.get("tags", [])} for x in files]})
        written += 1
    if failed or not written:
        print(f"{failed} project(s) failed, nothing published", file=sys.stderr)
        return 1
    os.makedirs(os.path.join(out, "wiki"), exist_ok=True)
    with open(os.path.join(out, "wiki", "search-index.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"projects": projects_out, "entries": index}, f, ensure_ascii=False, separators=(",", ":"))
    home = ('<p class="back"><a href="../">&larr; main page</a></p>\n'
            '<section id="wiki" aria-labelledby="h-wiki"><h2 id="h-wiki"><i></i>WIKI <small>search and filter the docs of every project</small></h2>\n'
            '<form id="wikiform" class="wikibar" role="search"><label for="wq" class="sr">Search the wiki</label>'
            '<input id="wq" type="search" placeholder="search the wiki (press / to focus)" autocomplete="off" maxlength="100">\n'
            '<div id="wikifilters"></div></form>\n<p id="wikicount" role="status" aria-live="polite"></p>\n'
            '<ul id="wikiresults" class="events wikiresults"><li class="none">Search needs JavaScript. Pages: '
            + " ".join(f'<a href="{q["pages"][0]["url"]}">{html.escape(q["title"], quote=False)}</a>' for q in projects_out if q["pages"]) + '</li></ul></section>\n')
    h = head0.replace("@@TITLE@@", "Wiki: undecuple projects").replace("@@DESC@@", "Search and filter the documentation of every undecuple project.")
    with open(os.path.join(out, "wiki", "index.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(depth_fix(h, 1).replace("<body>", '<body data-wiki="index" data-root="../">') + home + with_scripts(foot0, 1))
    print(f"{written} projects, {len(index)} sections indexed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
