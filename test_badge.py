import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree

from badge import svg

ROOT = Path(__file__).resolve().parent


class BadgeTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.directory = Path(d.name)
        self.badge = self.directory / "memory-league.svg"

    def check_cli(self, path, status, *args):
        process = subprocess.run(
            [sys.executable, "-B", ROOT / "compare.py", path, *args],
            cwd=self.directory, capture_output=True, text=True)
        self.assertEqual(process.returncode, status, process.stderr)
        return process

    def test_replace_old_green(self):
        for path, code, name in [("passing.jsonl",0,"Passing"), ("examples.jsonl",1,"Failing"),
                                 ("missing.jsonl",2,"Invalid")]:
            result = self.check_cli(ROOT / path, code, "--badge", "--json")
            data = self.badge.read_text(encoding="utf-8")
            self.assertEqual(data, svg(name))
            self.assertEqual(ElementTree.fromstring(data).attrib["aria-label"],
                             f"Memory League Checker: {name}")
            if code != 2:
                self.assertEqual(len(json.loads(result.stdout)), 5)

    def test_empty_duplicate_and_corrupt(self):
        fixture = self.directory / "local.jsonl"
        clean = (ROOT / "passing.jsonl").read_text()
        for value in ("", "[]", "{}", "{", clean + clean, clean + "broken"):
            fixture.write_text(value)
            self.check_cli(fixture, 2, "--badge")
            self.assertEqual(self.badge.read_text(), svg("Invalid"))

    def test_no_private_content(self):
        fixture = self.directory / "secret.jsonl"
        fixture.write_text((ROOT / "passing.jsonl").read_text().replace("pro-v3","secret-id"))
        self.check_cli(fixture, 0, "--badge")
        self.assertNotIn("secret", self.badge.read_text())

    def test_default_and_ci_do_not_write(self):
        self.check_cli(ROOT / "examples.jsonl", 0)
        self.check_cli(ROOT / "examples.jsonl", 1, "--ci")
        self.assertFalse(self.badge.exists())

    def test_do_not_clobber(self):
        self.badge.write_text("unrelated")
        self.check_cli(ROOT / "passing.jsonl", 2, "--badge")
        self.check_cli(self.badge, 2, "--badge")
        self.assertEqual(self.badge.read_text(), "unrelated")

    def test_positive_control(self):
        self.check_cli(ROOT / "passing.jsonl", 0, "--badge")
        self.assertEqual(self.badge.read_text(), svg("Passing"))

    def test_strict_options_take_precedence_over_regressions(self):
        row = json.loads((ROOT / "examples.jsonl").read_text().splitlines()[1])
        row["before"] = row["after"]
        path = self.directory / "unchanged.jsonl"
        path.write_text(json.dumps(row) + "\n", encoding="utf-8")
        self.check_cli(path, 0, "--regressions")
        self.check_cli(path, 1, "--ci", "--regressions")
        self.check_cli(path, 1, "--regressions", "--badge")
        self.assertEqual(self.badge.read_text(), svg("Failing"))
