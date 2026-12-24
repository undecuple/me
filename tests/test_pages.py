import glob
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ["index.html", "docs.html", "re-psn.html", "ps3recomp.html", "loom.html"]


def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


class PageTextTests(unittest.TestCase):
    def test_footer_line_on_every_page(self):
        for p in PAGES:
            self.assertIn("not affiliated with Sony or other rights holders", read(p), p)
            self.assertIn("no disc files or game assets are distributed", read(p), p)
            self.assertNotIn("no game code or data is distributed", read(p), p)

    def test_discord_row_has_no_fan_work_note(self):
        for p in PAGES:
            self.assertNotIn("</a> (unofficial fan work)", read(p), p)

    def test_no_old_project_name_in_prose(self):
        s = read("re-psn.html")
        self.assertNotIn("A re:psn server", s)
        self.assertNotIn("github.com/undecuple/re-psn", s)

    def test_start_links_are_github_or_local(self):
        s = read("index.html")
        block = s[s.index('class="starts"'):s.index("</ul>", s.index('class="starts"'))]
        for part in block.split('href="')[1:]:
            url = part.split('"')[0]
            self.assertTrue(url.startswith("https://github.com/") or url.startswith("wiki/index.html#p="), url)


if __name__ == "__main__":
    unittest.main()
