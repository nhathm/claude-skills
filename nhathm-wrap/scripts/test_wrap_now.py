"""Tests for wrap_now.py. Run: python3 -I -m unittest discover -s nhathm-wrap/scripts -p 'test_*.py'"""
import json, os, subprocess, sys, tempfile, unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wrap_now.py")


def run(vault, *args):
    p = subprocess.run([sys.executable, "-I", SCRIPT, vault, *args], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout) if p.stdout.strip() else None


class WrapNow(unittest.TestCase):
    def setUp(self):
        self.vault = tempfile.mkdtemp()
        self.path = os.path.join(self.vault, "hub", "now.md")

    def text(self):
        with open(self.path, encoding="utf-8") as f:
            return f.read()

    def put(self, text):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(text)

    def set(self, project, where="w", nxt="n", *extra, now="2026-12-09T10:30:00+07:00"):
        return run(self.vault, "set", project, "--where", where, "--next", nxt, "--now", now, *extra)

    def test_creates_file(self):
        code, out = self.set("claude-hub", "Bước D xong", "Viết /wrap")
        self.assertEqual((code, out["created"]), (0, True))
        self.assertEqual(
            self.text(),
            "---\nupdated: 2026-12-09T10:30:00+07:00\n---\n# Now\n\n## claude-hub\n- Where: Bước D xong\n"
            "- Next: Viết /wrap\n- Blocked: none\n- Updated: 2026-12-09 10:30\n",
        )

    def test_replaces_only_its_section(self):
        self.set("a", "a1", "a2")
        self.set("b", "b1", "b2", "--blocked", "chờ X", now="2026-12-09T11:00:00+07:00")
        self.set("c", "c1", "c2")
        before = self.text()
        code, out = self.set("B", "new where", "new next", now="2026-12-10T08:05:00+07:00")
        self.assertEqual((code, out["created"], out["project"]), (0, False, "b"))
        after = self.text()
        a_sec = before[before.index("## a"):before.index("## b")]
        c_sec = before[before.index("## c"):]
        self.assertIn(a_sec, after)
        self.assertTrue(after.endswith(c_sec))
        self.assertIn("## b\n- Where: new where\n- Next: new next\n- Blocked: none\n- Updated: 2026-12-10 08:05\n\n## c", after)

    def test_keeps_other_front_matter_and_preamble(self):
        self.put("---\nfocus: [a]\nupdated: 2026-01-01T00:00:00+07:00\n---\n# Now\nGhi chú tay.\n\n## a\n- Where: x\n- Next: y\n- Blocked: none\n- Updated: 2026-01-01 00:00\n")
        self.set("a", "x2", "y2")
        self.assertTrue(self.text().startswith("---\nfocus: [a]\nupdated: 2026-12-09T10:30:00+07:00\n---\n# Now\nGhi chú tay.\n\n## a\n"))

    def test_one_line_values_and_utc_input(self):
        self.set("a", "line1\nline2", "n", now="2026-12-09T03:30:00+00:00")
        self.assertIn("- Where: line1 line2\n", self.text())
        self.assertIn("- Updated: 2026-12-09 10:30\n", self.text())

    def test_rejects_bad_input(self):
        self.assertEqual(self.set("a", "", "n")[0], 2)
        self.assertEqual(self.set("## x")[0], 2)
        self.assertFalse(os.path.exists(self.path))


if __name__ == "__main__":
    unittest.main()
