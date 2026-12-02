import json
import unittest
from unittest.mock import patch

from smishguard_next.screening import extract_links, screen_urls, remote_scan, _redirect_evidence


class Response:
    def __init__(self, status=200, payload=None, body=None):
        self.status_code = status
        self.body = body if body is not None else json.dumps(payload).encode()

    def __enter__(self): return self
    def __exit__(self, *args): pass
    def iter_content(self, size):
        for i in range(0, len(self.body), size):
            yield self.body[i:i + size]


class ScreeningTests(unittest.TestCase):
    def test_obfuscation_preserved(self):
        value = 'hxxps://pay\u200bpal[.]com/login'
        link = extract_links(value)[0]
        self.assertEqual(link['original'], value)
        self.assertEqual(link['normalized'], 'https://paypal.com/login')
        self.assertTrue(link['obfuscated'])

    def test_email_excluded_query_preserved(self):
        links = extract_links('a@bank.com https://example.com/reset?t=abc#part')
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0]['normalized'], 'https://example.com/reset?t=abc#part')

    def test_excess_links_explicit(self):
        result = screen_urls(' '.join('https://x%d.com' % n for n in range(8)))
        self.assertEqual(len(result), 5)
        self.assertTrue(result[0]['extraction_truncated'])
        self.assertEqual(result[0]['detected_link_count'], 8)
        self.assertTrue(any('uninspected' in f for f in result[0]['flags']))

    @patch('requests.sessions.Session.request', side_effect=AssertionError('no network'))
    def test_offline_and_demo(self, request):
        result = screen_urls('https://paypa1.com/login')
        self.assertTrue(any('lookalike' in f for f in result[0]['flags']))
        demo = screen_urls('https://bank-verify.example.invalid/login', mode='demo', claimed_brand='DemoBank')
        self.assertEqual(demo[0]['risk'], 'high_risk')
        self.assertTrue(demo[0]['scan']['synthetic'])
        request.assert_not_called()

    @patch('requests.post')
    def test_no_consent_or_private_target(self, post):
        self.assertEqual(remote_scan('https://example.com')['status'], 'skipped')
        self.assertEqual(remote_scan('http://169.254.169.254', consent=True, api_key='fake')['status'], 'blocked')
        post.assert_not_called()

    @patch('requests.post', return_value=Response(status=429))
    def test_quota_explicit(self, post):
        result = remote_scan('https://example.com', consent=True, api_key='fake')
        self.assertEqual(result['status'], 'quota_exceeded')
        self.assertEqual(result['risk'], 'unknown')

    @patch('requests.get')
    @patch('requests.post')
    def test_provider_only_and_malformed_redirects(self, post, get):
        sid = '12345678-1234-5678-1234-567812345678'
        post.return_value = Response(payload={'uuid': sid, 'api': 'https://evil.invalid'})
        get.side_effect = [Response(payload={'page': {'url': 'https://example.com'}, 'data': {'requests': [None, 4]}, 'verdicts': {'overall': {'malicious': True}}}), Response(body=b'<html></html>')]
        result = remote_scan('https://example.com?t=token', consent=True, api_key='fake', poll_interval=0)
        self.assertEqual(result['risk'], 'high_risk')
        for call in [post.call_args, *get.call_args_list]:
            self.assertTrue(call.args[0].startswith('https://urlscan.io/'))
            self.assertFalse(call.kwargs['allow_redirects'])
        self.assertEqual(_redirect_evidence({'data': {'requests': [None, 'bad']}}), [])

    @patch('smishguard_next.screening.remote_scan', return_value={'status': 'pending', 'risk': 'unknown'})
    def test_shared_budget_and_cap(self, scan):
        result = screen_urls(' '.join('https://x%d.com' % n for n in range(5)), mode='remote', consent=True)
        self.assertEqual(scan.call_count, 3)
        budgets = [c.kwargs['budget_seconds'] for c in scan.call_args_list]
        self.assertLessEqual(budgets[0], 45)
        self.assertLessEqual(budgets[-1], budgets[0])
        self.assertEqual(result[-1]['status'], 'limit_reached')


if __name__ == '__main__': unittest.main()
