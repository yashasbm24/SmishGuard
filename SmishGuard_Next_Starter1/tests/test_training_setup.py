"""The bundled foundation experiment is usable without the parent workspace."""
import contextlib
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from foundation import ROOT
from foundation.train import main, read_unique


class TrainingSetupTests(unittest.TestCase):
    def test_curated_data_matches_shipped_model_provenance(self):
        source = ROOT / "data/processed/sms_cleaned.csv"
        if not source.exists():
            self.skipTest("curated training data is not included in this shared folder")
        model = json.loads((ROOT / "models/text_classifier.json").read_text(encoding="utf-8"))
        expected = model["training_metadata"]["dataset_sha256"]
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), expected)
        pairs, audit = read_unique(source)
        self.assertEqual(audit["input_rows"], 7376)
        self.assertEqual(len(pairs), 7283)
        self.assertEqual(audit["collapsed_same_label_duplicates"], 93)
        self.assertEqual(audit["conflicting_groups"], 0)

    def test_help_does_not_require_site_packages(self):
        # -S disables site-package imports, including scikit-learn, while keeping
        # the normal current-directory package resolution available.
        result = subprocess.run(
            [sys.executable, "-S", "-B", "-m", "foundation.train", "--help"],
            cwd=ROOT, capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--data", result.stdout)
        self.assertIn("preserves the shipped", result.stdout)

    def test_missing_training_dependencies_have_actionable_error(self):
        with tempfile.TemporaryDirectory() as temporary:
            data = Path(temporary) / "curated.csv"
            data.write_text("LABEL,TEXT\nham,hello\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-S", "-B", "-m", "foundation.train", "--data", str(data)],
                cwd=ROOT, capture_output=True, text=True, timeout=20,
            )
        self.assertEqual(result.returncode, 2)
        self.assertIn("requirements-train.txt", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_missing_data_error_does_not_create_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "no_output"
            stream = io.StringIO()
            with contextlib.redirect_stderr(stream):
                status = main(["--data", str(Path(temporary) / "missing.csv"), "--output", str(output)])
            self.assertEqual(status, 2)
            self.assertIn("python -m foundation.train --data", stream.getvalue())
            self.assertFalse(output.exists())

    def test_malformed_training_csv_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bad.csv"
            path.write_text("sender,message\nDemoBank,hello\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "LABEL and TEXT"):
                read_unique(path)


if __name__ == "__main__":
    unittest.main()
