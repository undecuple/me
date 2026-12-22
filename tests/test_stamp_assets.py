import hashlib
import os
import subprocess
import sys
import tempfile
import unittest

TOOL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "stamp_assets.py")


def site(files):
    d = tempfile.mkdtemp()
    for rel, data in files.items():
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(data)
    return d


class Stamp(unittest.TestCase):
    def test_links_get_the_hash_of_their_file_at_any_depth(self):
        d = site({"style.css": "a{}", "app.js": "x", "favicon.svg": "<svg/>",
                  "index.html": '<link rel="stylesheet" href="style.css"><script src="app.js"></script><link href="favicon.svg">',
                  "wiki/p/x.html": '<link href="../../style.css"><script src="../../app.js"></script>',
                  "404.html": '<link href="/style.css">'})
        r = subprocess.run([sys.executable, "-I", TOOL, d], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        h = hashlib.sha256(b"a{}").hexdigest()[:10]
        self.assertIn(f'href="style.css?v={h}"', open(os.path.join(d, "index.html")).read())
        self.assertIn(f'href="../../style.css?v={h}"', open(os.path.join(d, "wiki/p/x.html")).read())
        self.assertIn(f'href="/style.css?v={h}"', open(os.path.join(d, "404.html")).read())

    def test_links_to_other_files_stay_and_missing_asset_fails(self):
        d = site({"index.html": '<a href="docs.html">d</a><link href="style.css">'})
        r = subprocess.run([sys.executable, "-I", TOOL, d], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        d = site({"style.css": "a", "index.html": '<a href="docs.html">d</a><link href="style.css">'})
        subprocess.run([sys.executable, "-I", TOOL, d], check=True, capture_output=True)
        self.assertIn('<a href="docs.html">', open(os.path.join(d, "index.html")).read())


    def test_only_real_tags_are_stamped_and_a_second_run_changes_nothing(self):
        page = ('<link rel="stylesheet" href="style.css"><div data-src="app.js"></div>'
                '<p>&lt;link href="style.css"&gt; and <code>&lt;script src="app.js"&gt;</code></p><script src="app.js"></script>')
        d = site({"style.css": "a", "app.js": "b", "index.html": page})
        subprocess.run([sys.executable, "-I", TOOL, d], check=True, capture_output=True)
        once = open(os.path.join(d, "index.html")).read()
        self.assertIn('data-src="app.js"', once)
        self.assertIn('&lt;link href="style.css"&gt;', once)
        self.assertIn('&lt;script src="app.js"&gt;', once)
        self.assertEqual(once.count("?v="), 2)
        subprocess.run([sys.executable, "-I", TOOL, d], check=True, capture_output=True)
        self.assertEqual(open(os.path.join(d, "index.html")).read(), once)


if __name__ == "__main__":
    unittest.main()
