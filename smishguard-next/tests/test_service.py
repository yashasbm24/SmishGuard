import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from smishguard_next.service import create_service


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.service = create_service(Path(self.tmp.name) / 'messages.sqlite3')

    @patch('requests.sessions.Session.request', side_effect=AssertionError('Network forbidden'))
    def test_history_is_prior_context_and_risk_is_independent_of_familiarity(self, request):
        self.service.analyze('MYBANK', 'Your statement is available in the app.', received_at='2026-01-01T00:00:00Z')
        result = self.service.analyze('MYBANK', 'Call our agent and tell the agent your verification code.',
                                      received_at='2026-02-01T00:00:00Z', relationship='recognized')
        self.assertEqual(result['history_summary']['count'], 1)
        self.assertIn(result['assessment']['risk'], ['suspicious', 'high_risk'])
        self.assertEqual(len(self.service.store.list_messages()), 2)
        request.assert_not_called()

    def test_new_message_cannot_use_future_messages(self):
        self.service.analyze('BANK', 'Your statement is ready.', received_at='2026-03-01T00:00:00Z')
        result = self.service.analyze('BANK', 'Your account was opened.', received_at='2026-01-01T00:00:00Z')
        self.assertEqual(result['history_summary']['count'], 0)

    @patch('requests.sessions.Session.request', side_effect=AssertionError('Network forbidden'))
    def test_synthetic_kyc_clone_end_to_end(self, request):
        self.service.load_demo_history()
        self.service.load_demo_history()
        result = self.service.analyze('DEMO-BANK', 'Your KYC is incomplete. Complete verification immediately at https://bank-verify.example.invalid/login',
                                      claimed_brand='DemoBank', mode='demo')
        self.assertEqual(result['history_summary']['count'], 3)
        self.assertEqual(result['assessment']['risk'], 'high_risk')
        self.assertTrue(result['synthetic'])
        self.assertTrue(result['page_comparisons'])
        # Captured source is analyzed locally but not persisted or sent as an AI tool result.
        serialized = json.dumps(result)
        self.assertNotIn('<form', serialized)
        request.assert_not_called()

    @patch('smishguard_next.service.run_agent')
    def test_ai_cannot_downgrade_observed_credential_theft(self, ai):
        ai.return_value = {'status': 'completed', 'assessment': {
            'category': 'account_notification', 'risk': 'no_strong_indicators',
            'reasons': ['Sender is familiar'], 'limitations': [], 'recommended_action': 'Continue'}, 'trace': []}
        result = self.service.analyze('BANK', 'Tell the agent your verification code.', mode='ai', ai_consent=True)
        self.assertIn(result['assessment']['risk'], ['suspicious', 'high_risk'])
        self.assertEqual(result['decision_source'], 'local_evidence_guard')

    @patch.dict('os.environ', {'OPENAI_API_KEY': ''})
    @patch('requests.sessions.Session.request', side_effect=AssertionError('Network forbidden'))
    def test_missing_ai_key_is_honest_and_local_fallback_still_works(self, request):
        result = self.service.analyze('BANK', 'Your statement is ready in the app.', mode='ai', ai_consent=True)
        self.assertEqual(result['agent']['status'], 'not_configured')
        self.assertEqual(result['decision_source'], 'local_baseline')
        request.assert_not_called()

    def test_validation_does_not_write_messages(self):
        for sender, text in [('', 'hello'), ('BANK', ' '), ('BANK', 'x' * 20001)]:
            with self.assertRaises(ValueError):
                self.service.analyze(sender, text)
        self.assertEqual(self.service.store.list_messages(), [])

    @patch('smishguard_next.service.run_agent')
    def test_ai_may_abstain_and_actions_follow_retained_risk(self, ai):
        ai.return_value = {'status': 'completed', 'assessment': {
            'category': 'account_notification', 'risk': 'insufficient_evidence',
            'reasons': ['Cannot interpret this request reliably'], 'limitations': [],
            'recommended_action': 'Click the message link and enter your password'}, 'trace': []}
        result = self.service.analyze('BANK', 'Your statement is ready in the app.', mode='ai', ai_consent=True)
        self.assertEqual(result['assessment']['risk'], 'insufficient_evidence')
        self.assertNotIn('enter your password', result['assessment']['recommended_action'])

    def test_brand_mention_can_select_reference_without_authenticating_sender(self):
        result = self.service.analyze('RANDOM', 'PayPal: check your account at https://paypa1.com/login')
        self.assertEqual(result['claimed_brand'], 'PayPal')
        self.assertEqual(result['claimed_brand_source'], 'message_mention')
        self.assertEqual(result['assessment']['risk'], 'suspicious')


if __name__ == '__main__':
    unittest.main()
