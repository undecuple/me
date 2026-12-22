import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(os.path.dirname(HERE), "tools", "make_manifest.py")


def run(files, links=()):
    d = tempfile.mkdtemp()
    for rel, data in files.items():
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)
    for name, target in links:
        os.symlink(target, os.path.join(d, name))
    r = subprocess.run([sys.executable, "-I", TOOL, d], capture_output=True, text=True)
    return r, d


class Manifest(unittest.TestCase):
    def test_lists_files_with_hash_and_size_and_skips_itself(self):
        r, d = run({"index.html": b"<p>x</p>", "wiki/a/b.html": b"hello", "style.css": b""})
        self.assertEqual(r.returncode, 0, r.stderr)
        m = json.load(open(os.path.join(d, "manifest.json")))
        self.assertEqual(m["version"], 1)
        paths = [f["path"] for f in m["files"]]
        self.assertEqual(paths, ["index.html", "style.css", "wiki/a/b.html"])
        f = {x["path"]: x for x in m["files"]}["wiki/a/b.html"]
        self.assertEqual(f["sha256"], hashlib.sha256(b"hello").hexdigest())
        self.assertEqual(f["size"], 5)
        r2 = subprocess.run([sys.executable, "-I", TOOL, d], capture_output=True, text=True)
        self.assertEqual(r2.returncode, 0)
        paths2 = [x["path"] for x in json.load(open(os.path.join(d, "manifest.json")))["files"]]
        self.assertEqual(paths, paths2)

    def test_refuses_odd_paths_types_and_links(self):
        for files in ({"a b.html": b"x"}, {"é.html": b"x"}, {".hidden.html": b"x"}, {"run.sh": b"x"}, {"x.exe": b"x"},
                      {"wiki/.x.html": b"x"}, {"wiki/.d/x.html": b"x"}, {"A.HTML": b"x"}, {"a.html": b"x", "A.html": b"y"},
                      {"x.html\n": b"x"}):
            r, _ = run(files)
            self.assertEqual(r.returncode, 1, files)
        r, _ = run({"index.html": b"x"}, links=[("l.html", "index.html")])
        self.assertEqual(r.returncode, 1)
        r, _ = run({"sub/a.html": b"x"}, links=[("linked", "sub")])
        self.assertEqual(r.returncode, 1)

    def test_same_input_gives_same_file_list(self):
        r, d = run({"b.html": b"1", "a/c.json": b"2"})
        m1 = json.load(open(os.path.join(d, "manifest.json")))["files"]
        subprocess.run([sys.executable, "-I", TOOL, d], check=True, capture_output=True)
        m2 = json.load(open(os.path.join(d, "manifest.json")))["files"]
        self.assertEqual(m1, m2)


if __name__ == "__main__":
    unittest.main()
