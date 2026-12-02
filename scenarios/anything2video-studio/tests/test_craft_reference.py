import csv
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import unittest
from zipfile import ZipFile

SKILL = Path(__file__).resolve().parents[1] / "skills/film-production"
LIBRARY = SKILL / "references/library"
READER = SKILL / "scripts/craft_reference.py"


class CraftReferenceTests(unittest.TestCase):
    def test_offline_entries_are_complete_and_match_the_index(self):
        with (LIBRARY / "skills.csv").open(newline="") as stream, ZipFile(LIBRARY / "originals.zip") as originals:
            rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 84)
            for row in rows:
                self.assertEqual(row["reading"], "offline")
                key = row["repository"] + "/" + row["path"]
                content = subprocess.check_output([sys.executable, READER, "read", key])
                self.assertEqual(content, originals.read(key))
                self.assertEqual(sha256(content).hexdigest(), row["sha256"], key)

    def test_find_then_read_exact_version(self):
        result = subprocess.check_output([sys.executable, READER, "find", "--repo", "witcharon/claude-reel-skills",
                                          "--offline", "reel-taste", "--limit", "1"], text=True)
        key, _, _, commit = result.strip().split("\t")
        content = subprocess.check_output([sys.executable, READER, "read", key, "--commit", commit])
        with ZipFile(LIBRARY / "originals.zip") as originals:
            self.assertEqual(content, originals.read(key))

    def test_research_only_entry_cannot_be_found_or_read(self):
        repo = "elithril/blender-kiln"
        self.assertEqual(subprocess.check_output([sys.executable, READER, "find", "--repo", repo]), b"")
        result = subprocess.run([sys.executable, READER, "read", repo + "/SKILL.md"], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"outside the bundled library", result.stderr)
