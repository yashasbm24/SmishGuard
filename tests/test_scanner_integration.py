
import unittest
from unittest.mock import patch, Mock, MagicMock

from sandbox.scanner import scan_url_cloud


class TestScannerIntegration(unittest.TestCase):

    @patch("sandbox.scanner.URLSCAN_API_KEY", "test-key")
    @patch("sandbox.scanner.requests.post")
    @patch("sandbox.scanner.requests.get")
    @patch("sandbox.scanner.time.sleep")
    def test_successful_scan(
        self, mock_sleep, mock_get, mock_post
    ):
        # Simulated submission response
        mock_post.return_value = Mock(
            status_code=200
        )
        mock_post.return_value.json.return_value = {
            "uuid": "test-scan-123"
        }

        # Simulated completed scan report
        mock_get.return_value = Mock(
            status_code=200
        )
        mock_get.return_value.json.return_value = {
            "task": {
                "url": "https://example.com/start?id=sample#invite"
            },
            "page": {
                "url": "https://example.net/login",
                "domain": "example.net",
                "title": "Account Verification"
            },
            "verdicts": {
                "overall": {
                    "malicious": True,
                    "score": 90,
                    "categories": ["phishing"]
                }
            }
        }

        capture = MagicMock()
        capture.__enter__.return_value = capture
        capture.status_code = 200
        capture.iter_content.return_value = [b'<form><input type="password"></form>']
        mock_get.side_effect = [mock_get.return_value, capture]

        result = scan_url_cloud(
            "https://example.com/start?id=sample#invite",
            allow_submission=True
        )

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["risk"], "malicious")
        self.assertEqual(
            result["final_url"],
            "https://example.net/login"
        )

        mock_post.assert_called_once()
        self.assertEqual(mock_post.call_args.kwargs["json"]["url"], "https://example.com/start?id=sample#invite")
        self.assertEqual(mock_get.call_args.args[0], "https://urlscan.io/dom/test-scan-123/")
        self.assertIn("The page contains a password field.", result["snapshot"]["findings"])

    def test_submission_disabled(self):
        result = scan_url_cloud(
            "https://example.com"
        )

        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["risk"], "unknown")

    @patch("sandbox.scanner.URLSCAN_API_KEY", "")
    def test_missing_api_key(self):
        result = scan_url_cloud(
            "https://example.com",
            allow_submission=True
        )

        self.assertEqual(result["status"], "skipped")


if __name__ == "__main__":
    unittest.main()
