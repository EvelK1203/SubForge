"""Run in a clean checkout or an extracted SubForge distribution."""
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class DistributionTests(unittest.TestCase):
    def test_application_terms(self):
        license_text = (ROOT / "LICENSE").read_text(encoding="utf8")
        self.assertIn("PolyForm Noncommercial License 1.0.0", license_text)
        self.assertIn("## No Liability", license_text)
        notice = (ROOT / "NOTICE").read_text(encoding="utf8")
        self.assertIn("Required Notice: Copyright © 2026 EvelK", notice)

    def test_vendor_terms(self):
        for name in ("THIRD_PARTY_NOTICES.md",
                     "vendor/Janome-0.5.0.dist-info/LICENSE.txt",
                     "vendor/Janome-0.5.0.dist-info/NOTICE.txt"):
            with self.subTest(name=name):
                self.assertTrue((ROOT / name).read_text(encoding="utf8").strip())
