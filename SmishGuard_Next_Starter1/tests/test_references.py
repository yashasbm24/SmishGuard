import json
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path

from smishguard_next.references import ReferenceStore, compare_page, compare_available_pages, reference_status, ROOT
from smishguard_next.screening import screen_urls


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.store = ReferenceStore()
        self.reference = self.store.lookup('DemoBank')
        self.html = (ROOT / 'fixtures/reference_bank.html').read_text(encoding='utf-8')

    def test_identical_copy_not_safety(self):
        result = compare_page(self.html, 'https://clone.example.invalid/login', self.reference)
        self.assertEqual(result['content_similarity'], 1.0)
        self.assertEqual(result['risk'], 'high_risk')
        self.assertFalse(result['domain_match'])

    def test_original_page_not_guaranteed_safe(self):
        result = compare_page(self.html, 'https://demo-bank.example.invalid/login', self.reference)
        self.assertTrue(result['domain_match'])
        self.assertEqual(result['risk'], 'unknown')

    def test_scripts_and_forms(self):
        html = (ROOT / 'fixtures/suspicious_bank.html').read_text(encoding='utf-8')
        result = compare_page(html, 'https://bank-verify.example.invalid/login', self.reference)
        self.assertIn('https://collector.example.invalid/collect', result['form_destinations'])
        self.assertIn('https://collector.example.invalid/collect', result['script_destinations'])
        self.assertIn('https://bank-verify.example.invalid/assets/login.js', result['script_comparison']['added_sources'])
        self.assertEqual(len(result['script_comparison']['current_inline_hashes']), 1)
        self.assertEqual(result['script_comparison']['inline_hash_overlap'], 0.0)

    def test_unverified_and_stale_cannot_approve(self):
        ref = dict(self.reference, synthetic=False, verified=False)
        self.assertIsNone(compare_page(self.html, 'https://demo-bank.example.invalid', ref)['domain_match'])
        ref.update(verified=True, verified_at=(datetime.now(timezone.utc) - timedelta(days=100)).isoformat())
        self.assertEqual(reference_status(ref), 'stale')
        self.assertIsNone(compare_page(self.html, 'https://demo-bank.example.invalid', ref)['domain_match'])

    def test_registry_traversal_blocked(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'refs.json'
            path.write_text(json.dumps([{'brand': 'bad', 'domains': [], 'reference_html_path': '../escape.html'}]))
            with self.assertRaises(ValueError): ReferenceStore(path)

    def test_demo_comparison_and_missing_reference(self):
        urls = screen_urls('https://bank-verify.example.invalid', mode='demo', claimed_brand='DemoBank')
        result = compare_available_pages(urls, 'DemoBank', self.store)
        self.assertTrue(result[0]['synthetic'])
        self.assertEqual(result[0]['risk'], 'high_risk')
        self.assertEqual(compare_page(self.html, 'https://example.com', None)['reference_status'], 'missing')


if __name__ == '__main__': unittest.main()
