"""Compare complete CLI responses with the three supplied scenarios."""

import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def records(text):
    return [json.loads(line) for line in text.splitlines() if line.strip()]


class ExampleTests(unittest.TestCase):
    def check_scenario(self, name):
        commands = EXAMPLES / f"{name}_komutlar.jsonl"
        expected = EXAMPLES / f"{name}_beklenen.jsonl"
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "kampus.cli",
             EXAMPLES / "test_baslangic.json", commands],
            cwd=ROOT, capture_output=True, encoding="utf-8", timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        actual = records(result.stdout)
        self.assertEqual(len(actual), len(records(commands.read_text(encoding="utf-8-sig"))))
        self.assertEqual(actual, records(expected.read_text(encoding="utf-8-sig")))

    def test_waitlist(self):
        self.check_scenario("bekleme")

    def test_status(self):
        self.check_scenario("durum")

    def test_pricing_and_bundles(self):
        self.check_scenario("fiyat_paket")
