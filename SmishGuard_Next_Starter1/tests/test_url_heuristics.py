import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from foundation.url_tools import extract_urls, inspect_url
from smishguard_next.screening import extract_links, screen_urls
from smishguard_next.service import AnalysisService


class BareUrlTests(unittest.TestCase):
    def test_dotted_prose_is_not_a_link(self):
        for sentence in ['I spoke to Mr.Smith yesterday.', 'sure.thanks',
                         'Please call Dr.World tomorrow.', 'Ask J.Brown about dinner.']:
            with self.subTest(sentence=sentence):
                self.assertEqual(extract_links(sentence), [])
                self.assertEqual(extract_urls(sentence), [])

    def test_real_bare_and_www_domains(self):
        for value in ['bit.ly/offer', 'example.io/login', 'www.example.com', 'Example.IO/path']:
            with self.subTest(value=value):
                self.assertEqual(len(extract_links(value)), 1)
        self.assertEqual(extract_links('www.example.notarealtld'), [])

    def test_explicit_unknown_destinations_remain_evidence(self):
        for value in ['https://bank.notarealtld/login', 'hxxps://bank[.]notarealtld/login']:
            with self.subTest(value=value):
                self.assertEqual(len(extract_links(value)), 1)

    def test_obfuscated_bare_domains(self):
        for value in ['bit[.]ly/offer', 'example(.)io/login', 'www[.]example[.]com']:
            with self.subTest(value=value):
                link = extract_links(value)[0]
                self.assertTrue(link['obfuscated'])

    def test_email_subdomains_and_obfuscated_email_excluded(self):
        for value in ['Contact alice@www.example.com', 'alice@sub.bank.com',
                      'alice@sub[.]example[.]com', 'alice@paypal.com']:
            with self.subTest(value=value):
                self.assertEqual(extract_links(value), [])

    @patch('requests.sessions.Session.request', side_effect=AssertionError('no network'))
    def test_harmless_sentences_through_service_have_no_url_warning(self, request):
        with tempfile.TemporaryDirectory() as folder:
            service = AnalysisService(Path(folder) / 'messages.sqlite3')
            for sentence in ['I spoke to Mr.Smith yesterday.', 'sure.thanks']:
                with self.subTest(sentence=sentence):
                    result = service.analyze('FRIEND', sentence)
                    self.assertEqual(result['urls'], [])
                    self.assertEqual(result['history_summary']['current_domains'], [])
                    reasons = ' '.join(result['assessment']['reasons']).lower()
                    self.assertNotIn('unverified destination', reasons)
                    self.assertNotIn('unchecked url', reasons)
            request.assert_not_called()


class BrandBoundaryTests(unittest.TestCase):
    def brand_flags(self, url):
        return [flag for flag in inspect_url(url)['flags'] if 'impersonation' in flag]

    def test_substrings_do_not_imply_brand_impersonation(self):
        for url in ['https://purchase-orders.com', 'https://pineapple.com',
                    'https://snapple.com', 'https://purchased.com/chase/login']:
            with self.subTest(url=url):
                self.assertEqual(self.brand_flags(url), [])

    def test_brand_labels_and_hyphen_tokens_preserved(self):
        for url in ['https://paypal.com.attacker.com/login', 'https://paypal-login.xyz',
                    'https://usps.fake-login.xyz', 'https://secure-chase-login.com',
                    'https://apple.login.attacker.com']:
            with self.subTest(url=url):
                self.assertTrue(self.brand_flags(url))

    def test_real_brand_domains_are_not_impersonation(self):
        for url in ['https://paypal.com/login', 'https://www.chase.com',
                    'https://id.apple.com/', 'https://paypal.com./login']:
            with self.subTest(url=url):
                self.assertEqual(self.brand_flags(url), [])

    def test_path_and_email_text_do_not_influence_hostname_flags(self):
        for url in ['https://example.com/paypal-login', 'https://example.com/?email=chase@apple.com']:
            self.assertEqual(self.brand_flags(url), [])
        self.assertEqual(screen_urls('Contact support@pineapple.com'), [])


if __name__ == '__main__': unittest.main()
