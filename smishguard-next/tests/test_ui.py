"""Exercise UI interactions against an isolated local message database."""
import asyncio
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


class InterfaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = patch.dict(os.environ, {"SMISHGUARD_DB": str(Path(self.tmp.name) / "history.sqlite3"),
                                          "OPENAI_API_KEY": "", "URLSCAN_API_KEY": ""})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.loop = patch("streamlit.testing.v1.local_script_runner.asyncio.new_event_loop",
                          side_effect=asyncio.BaseEventLoop)
        self.loop.start()
        self.addCleanup(self.loop.stop)

    def start(self):
        app = AppTest.from_file(str(ROOT / "app/app.py"), default_timeout=30).run()
        self.assertEqual(len(app.exception), 0)
        return app

    @patch("requests.sessions.Session.request", side_effect=AssertionError("UI test must not use network"))
    def test_offline_message_has_separate_category_and_security(self, request):
        app = self.start()
        app.text_input(key="sender").set_value("MY-BANK")
        app.text_area(key="message").set_value("Your verification code is 492019. Never share it.")
        app.button(key="analyze").click().run()
        self.assertEqual(len(app.exception), 0)
        labels = [item.label for item in app.metric]
        self.assertIn("Message category", labels)
        self.assertIn("Security assessment", labels)
        self.assertTrue(app.session_state["last_result"]["id"])
        request.assert_not_called()

    @patch("requests.sessions.Session.request", side_effect=AssertionError("Demo must not use network"))
    def test_synthetic_kyc_example_has_history_and_warning(self, request):
        app = self.start()
        app.radio(key="analysis_mode").set_value("Synthetic demo").run()
        app.button(key="load_demo").click().run()
        self.assertEqual(app.text_input(key="sender").value, "DEMO-BANK")
        app.button(key="analyze").click().run()
        self.assertEqual(len(app.exception), 0)
        result = app.session_state["last_result"]
        self.assertTrue(result["synthetic"])
        self.assertEqual(result["assessment"]["risk"], "high_risk")
        self.assertTrue(result["page_comparisons"])
        request.assert_not_called()

    @patch("requests.sessions.Session.request", side_effect=AssertionError("Missing key must not use network"))
    def test_missing_ai_key_is_explicit(self, request):
        app = self.start()
        app.radio(key="analysis_mode").set_value("AI agent").run()
        self.assertTrue(any("API key not configured" in item.value for item in app.info))
        app.text_input(key="sender").set_value("MY-BANK")
        app.text_area(key="message").set_value("Your monthly account statement is available.")
        app.checkbox(key="ai_consent").check()
        app.button(key="analyze").click().run()
        self.assertEqual(len(app.exception), 0)
        result = app.session_state["last_result"]
        self.assertEqual(result["agent"]["status"], "not_configured")
        self.assertTrue(any("completed AI assessment was not available" in item.value for item in app.warning))
        request.assert_not_called()

    def test_delete_requires_explicit_confirmation(self):
        app = self.start()
        self.assertTrue(app.button(key="delete_history").disabled)
        app.button(key="load_demo").click().run()
        app.checkbox(key="confirm_delete").check().run()
        app.button(key="delete_history").click().run()
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(any("Saved history deleted" in item.value for item in app.success))
        self.assertTrue(any("No saved messages yet" in item.value for item in app.info))


if __name__ == "__main__":
    unittest.main()
