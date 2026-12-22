"""Offline tests for tools/pull_docs.py (standard library only). Run: python3 -m unittest discover -s tests"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
SCRIPT = os.path.join(ROOT, "tools", "pull_docs.py")
MD = """# Guide

Intro with <script>alert(1)</script> and `code <b>` and **bold**.

## Links

[ok](https://github.com/undecuple/loom) [bad](javascript:alert(1)) [ext](https://example.com/x) [page](other.md#More) [up](../README.md)
![pic](https://example.com/p.png)

| a | b |
|---|---|
| 1 | 2 |

```mermaid
flowchart TD
```
"""


def build(files, extra=None):
    d = tempfile.mkdtemp()
    src, out = os.path.join(d, "src"), os.path.join(d, "out")
    os.makedirs(os.path.join(src, "p")); os.makedirs(out)
    for name, text in files.items():
        with open(os.path.join(src, "p", name), "w", encoding="utf-8") as f:
            f.write(text)
    cfg = {"projects": [{"id": "p", "title": "P", "repo": "u/p", "branch": "main", "docs": "docs", "summary": "",
                         "files": [{"file": n, "title": n, "tags": ["guide"], "order": i} for i, n in enumerate(sorted(files))]}]}
    with open(os.path.join(d, "projects.json"), "w") as f:
        json.dump(cfg, f)
    r = subprocess.run([sys.executable, "-I", SCRIPT, os.path.join(d, "projects.json"), out, "--from-dir", src], capture_output=True, text=True)
    return r, out


class PullDocs(unittest.TestCase):
    def test_render_escapes_and_filters_links(self):
        r, out = build({"guide.md": MD, "other.md": "# Other\n\ntext\n"})
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(out, "wiki", "p", "guide.html"), encoding="utf-8") as f:
            html = f.read()
        self.assertNotIn("<script>alert", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("javascript:", html)
        article = html.split('<article class="wiki">')[1]
        self.assertNotIn('href="https://example.com', article)
        self.assertIn('href="https://github.com/undecuple/loom"', article)
        self.assertIn('href="other.html#more"', article)
        self.assertIn("https://github.com/u/p/blob/main/README.md", article)
        self.assertNotIn("<img", article)

    def test_index_has_sections_and_skips_mermaid(self):
        r, out = build({"guide.md": MD})
        with open(os.path.join(out, "wiki", "search-index.json"), encoding="utf-8") as f:
            idx = json.load(f)
        self.assertEqual([e["t"] for e in idx["entries"]], ["Guide", "Links"])
        self.assertTrue(all(e["tags"] == ["guide"] for e in idx["entries"]))
        self.assertNotIn("flowchart", json.dumps(idx))

    def test_secret_or_private_path_fails_the_run(self):
        for bad in ("token ghp_" + "a" * 20, "see /home/someone/x", "mail me@example.org"):
            r, out = build({"guide.md": "# T\n\n" + bad + "\n"})
            self.assertEqual(r.returncode, 1, bad)
            self.assertFalse(os.path.exists(os.path.join(out, "wiki", "index.html")), bad)

    def test_noreply_address_is_fine(self):
        r, out = build({"guide.md": "# T\n\n1+u@users.noreply.github.com\n"})
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_missing_file_fails_the_run(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "src", "p"))
        cfg = {"projects": [{"id": "p", "title": "P", "repo": "u/p", "branch": "main", "docs": "docs", "files": [{"file": "gone.md", "title": "G", "tags": []}]}]}
        with open(os.path.join(d, "c.json"), "w") as f:
            json.dump(cfg, f)
        r = subprocess.run([sys.executable, "-I", SCRIPT, os.path.join(d, "c.json"), os.path.join(d, "out"), "--from-dir", os.path.join(d, "src")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)


def render_one(md):
    r, out = build({"guide.md": md})
    assert r.returncode == 0, r.stderr
    with open(os.path.join(out, "wiki", "p", "guide.html"), encoding="utf-8") as f:
        return f.read().split('<article class="wiki">')[1], out


class Rendering(unittest.TestCase):
    def test_heading_ids_match_links_and_stay_unique(self):
        a, _ = render_one("# T\n\n## pull_docs.py\n\n[x](#pull_docs.py)\n\n## A\n\n## A\n\n## A 1\n")
        self.assertIn('id="pull-docs-py"', a)
        self.assertIn('href="#pull-docs-py"', a)
        ids = re.findall(r'<h[2-4] id="([^"]+)"', a)
        self.assertEqual(len(ids), len(set(ids)), ids)

    def test_relative_links_up_the_tree_keep_their_dots(self):
        a, _ = render_one("# T\n\n[w](../.github/workflows/pages.yml)\n")
        self.assertIn("/blob/main/.github/workflows/pages.yml", a)

    def test_badge_link_becomes_text_without_markup(self):
        a, _ = render_one("# T\n\n[![ci](b.svg)](https://github.com/u/p/actions)\n")
        self.assertNotIn("![", a)
        self.assertIn('<a href="https://github.com/u/p/actions">ci</a>', a)

    def test_horizontal_rule_beats_list(self):
        a, _ = render_one("# T\n\ntext\n\n* * *\n\n- - -\n")
        self.assertEqual(a.count("<hr>"), 2)
        self.assertNotIn("<li>", a)

    def test_heading_keeps_trailing_hash_without_space(self):
        a, _ = render_one("# T\n\n## C#\n\n## D ##\n")
        self.assertIn("</a> C#</h3>", a)
        self.assertIn("</a> D</h3>", a)

    def test_unsafe_links_are_refused(self):
        a, _ = render_one("# T\n\n[a](//evil) [b](data:text/html,x) [c](/\\evil.com) [d](https://github.com/u/p\"onmouseover=x)\n")
        self.assertNotIn('href="//evil', a)
        self.assertNotIn("data:", a)
        self.assertIn("&quot;onmouseover=x", a)
        self.assertNotIn('"onmouseover', a)

    def test_title_quotes_are_escaped(self):
        r, out = build({"guide.md": '# Say "hi"\n\ntext\n'})
        with open(os.path.join(out, "wiki", "p", "guide.html"), encoding="utf-8") as f:
            head = f.read().split("</head>")[0]
        self.assertIn("&quot;hi&quot;", head)

    def test_case_clash_in_page_names_fails_the_run(self):
        r, _ = build({"A.md": "# A\n", "a.md": "# a\n"})
        self.assertEqual(r.returncode, 1)

    def test_lookalike_noreply_address_is_refused(self):
        r, _ = build({"guide.md": "# T\n\nx@evilusers.noreply.github.com\n"})
        self.assertEqual(r.returncode, 1)
        r, _ = build({"guide.md": "# T\n\nsee C:\\Users\\someone\\x and /Users/someone/x\n"})
        self.assertEqual(r.returncode, 1)


    def test_package_versions_and_image_names_are_not_addresses(self):
        r, _ = build({"guide.md": "# T\n\ncom.unity.pkg@6.0 python@3.12 banner@2x.png\n"})
        self.assertEqual(r.returncode, 0, r.stderr)
        r, _ = build({"guide.md": "# T\n\nwrite to someone@example.org\n"})
        self.assertEqual(r.returncode, 1)
        r, _ = build({"guide.md": "# T\n\nwrite to someone@163.com\n"})
        self.assertEqual(r.returncode, 1)


    def test_pages_have_no_inline_handlers_scripts_or_styles(self):
        r, out = build({"guide.md": "# T\n\ntext\n"})
        self.assertEqual(r.returncode, 0, r.stderr)
        for rel in ("index.html", os.path.join("p", "guide.html")):
            with open(os.path.join(out, "wiki", rel), encoding="utf-8") as f:
                page = f.read()
            self.assertIsNone(re.search(r"\son[a-z]+=", page), rel)
            self.assertIsNone(re.search(r"<script(?![^>]*\ssrc=)", page), rel)
            self.assertNotIn("<style", page)
            self.assertNotIn(' style="', page)


    def test_code_inside_bold_is_rendered_and_still_escaped(self):
        a, _ = render_one("# T\n\n**open `a<b>.md` now** and *see `c.json`*\n")
        self.assertIn("<strong>open <code>a&lt;b&gt;.md</code> now</strong>", a)
        self.assertIn("<em>see <code>c.json</code></em>", a)


if __name__ == "__main__":
    unittest.main()
