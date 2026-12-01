
import unittest

from sandbox.report_analyzer import analyze_scan_report


class TestReportAnalyzer(unittest.TestCase):

    def test_malicious_landing_page(self):
        report = {
            "task": {
                "url": "https://example.com/start"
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

        result = analyze_scan_report(report)

        self.assertEqual(result["risk"], "malicious")
        self.assertEqual(
            result["final_url"],
            "https://example.net/login"
        )
        self.assertIn("phishing", result["categories"])

    def test_missing_verdict(self):
        result = analyze_scan_report({
            "page": {
                "url": "https://example.org"
            }
        })

        self.assertEqual(result["risk"], "unknown")


if __name__ == "__main__":
    unittest.main()
