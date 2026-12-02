import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from scripts import capture_reference as capture


class ReferenceCaptureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'fixtures').mkdir()
        self.registry = self.root / 'fixtures/references.json'
        self.registry.write_text(json.dumps({'references': [{
            'brand': 'TestBrand', 'domains': ['example.com'], 'verified': True,
            'verified_at': datetime.now(timezone.utc).isoformat(),
            'synthetic': False, 'login_url': 'https://example.com/login',
            'reference_html_path': None}]}), encoding='utf-8')
        patcher = patch.object(capture, 'ROOT', self.root)
        patcher.start()
        self.addCleanup(patcher.stop)

    @patch.object(capture, 'remote_scan')
    def test_consent_required_before_provider_submission(self, remote):
        with self.assertRaises(ValueError):
            capture.capture_reference('TestBrand')
        remote.assert_not_called()

    @patch.object(capture, 'remote_scan')
    def test_reference_redirect_cannot_expand_approved_domains(self, remote):
        remote.return_value = {'status': 'success', 'final_url': 'https://other.example.net/login',
            'capture': {'status': 'success', 'html': '<form></form>'}}
        before = self.registry.read_bytes()
        result = capture.capture_reference('TestBrand', consent=True)
        self.assertEqual(result['status'], 'blocked')
        self.assertEqual(self.registry.read_bytes(), before)

    @patch.object(capture, 'remote_scan')
    def test_capture_saves_snapshot_and_checksum_without_reverifying_domain(self, remote):
        remote.return_value = {'status': 'success', 'final_url': 'https://example.com/login',
            'scan_id': 'synthetic-test-id', 'capture': {'status': 'success', 'html': '<form></form>'}}
        before = json.loads(self.registry.read_text())['references'][0]['verified_at']
        result = capture.capture_reference('TestBrand', consent=True)
        self.assertEqual(result['status'], 'saved')
        reference = json.loads(self.registry.read_text())['references'][0]
        self.assertEqual(reference['verified_at'], before)
        self.assertEqual(len(reference['snapshot_sha256']), 64)
        self.assertEqual(Path(result['snapshot']).read_text(), '<form></form>')


if __name__ == '__main__':
    unittest.main()
