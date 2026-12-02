import unittest
from smishguard_next.local_nlp import analyze_text
from smishguard_next.policy import assess, guard_ai_assessment


def evidence(message="Hello, see you at dinner.", **kwargs):
    return {"text_analysis": analyze_text(message), "history": [], "relationship": "unknown", "urls": [], **kwargs}


class PolicyTests(unittest.TestCase):
    def test_familiar_sender_does_not_override_secret_request(self):
        result = assess(evidence("Tell the agent your verification code.", relationship="subscribed", history=[{"text": "old message"}] * 30))
        self.assertEqual(result["risk"], "high_risk")

    def test_failed_or_unscanned_url_is_never_safe(self):
        for status in ["skipped", "timeout", "error", "blocked", "success"]:
            result = assess(evidence(urls=[{"scan": {"status": status, "risk": "unknown"}}]))
            self.assertEqual(result["risk"], "insufficient_evidence")

    def test_provider_red_flag_overrides_normal_text(self):
        for risk in ["malicious", "high_risk"]:
            result = assess(evidence(urls=[{"scan": {"status": "success", "risk": risk}}]))
            self.assertEqual(result["risk"], "high_risk")

    def test_punctuation_and_disguised_link(self):
        self.assertEqual(assess(evidence("!!!"))["risk"], "insufficient_evidence")
        self.assertEqual(assess(evidence("Visit hxxps://pay[.]com"))["risk"], "suspicious")

    def test_promotion_is_not_automatically_malicious(self):
        result = assess(evidence("Weekend sale: 20% off. Opt out any time.", relationship="subscribed"))
        self.assertEqual(result["category"], "promotion")
        self.assertEqual(result["risk"], "no_strong_indicators")

    def test_ai_cannot_downgrade_or_remove_local_evidence(self):
        local = assess(evidence("Share your password with us."))
        result = guard_ai_assessment(local, {"category": "account_notification", "risk": "no_strong_indicators", "reasons": ["Familiar sender"], "limitations": [], "recommended_action": "Click the link"})
        self.assertEqual(result["risk"], "high_risk")
        self.assertEqual(result["recommended_action"], local["recommended_action"])
        self.assertIn(local["reasons"][0], result["reasons"])

    def test_ai_cannot_clear_unverified_url(self):
        local = assess(evidence(urls=[{"scan": {"status": "skipped", "risk": "unknown"}}]))
        result = guard_ai_assessment(local, {"category": "account_notification", "risk": "no_strong_indicators", "reasons": [], "limitations": []})
        self.assertEqual(result["risk"], "insufficient_evidence")

    def test_reference_impersonation_is_high_risk(self):
        result = assess(evidence(page_comparisons=[{"likely_impersonation": True}]))
        self.assertEqual(result["risk"], "high_risk")

    def test_new_account_domain_is_contextual_warning_not_proof(self):
        result = assess(evidence("Your account statement is ready.", history_summary={"previous_message_count": 5, "new_domains": ["new.example.com"]}))
        self.assertEqual(result["risk"], "suspicious")

    def test_unrecognized_language_remains_uncertain(self):
        result = assess(evidence("测试消息"))
        self.assertEqual(result["risk"], "insufficient_evidence")

    def test_trained_baseline_is_supporting_evidence(self):
        ev = evidence()
        ev["text_analysis"]["baseline"] = {"label": "smishing", "recognized_token_count": 5}
        result = assess(ev)
        self.assertEqual(result["risk"], "no_strong_indicators")
        self.assertFalse(any("NLP baseline" in reason for reason in result["reasons"]))
        ev["text_analysis"]["signals"] = [{"id": "obfuscated_content", "severity": "medium", "description": "Disguised link"}]
        result = assess(ev)
        self.assertEqual(result["risk"], "suspicious")
        self.assertTrue(any("NLP baseline" in reason for reason in result["reasons"]))

    def test_baseline_does_not_override_explicit_nonharmful_context(self):
        for message in ["Never share your PIN with anyone.", "Your account statement is available in the app.", "Your account is suspended. Open the bank app for details."]:
            with self.subTest(message=message):
                ev = evidence(message)
                ev["text_analysis"]["baseline"] = {"label": "smishing", "recognized_token_count": 12}
                self.assertEqual(assess(ev)["risk"], "no_strong_indicators")

    def test_baseline_alone_cannot_replace_scan_uncertainty(self):
        ev = evidence(urls=[{"scan": {"status": "offline", "risk": "unknown"}}])
        ev["text_analysis"]["baseline"] = {"label": "smishing", "recognized_token_count": 12}
        self.assertEqual(assess(ev)["risk"], "insufficient_evidence")

    def test_family_opener_warns_without_claiming_a_confirmed_scam(self):
        result = assess(evidence("Hi mom, this is my new number.", relationship="recognized"))
        self.assertEqual(result["risk"], "suspicious")
        self.assertTrue(any("known contact" in reason for reason in result["reasons"]))

    def test_toll_link_demand_is_suspicious_independent_of_domain_suffix(self):
        for suffix in ["io", "com"]:
            message = f"E-ZPass: unpaid toll balance due. Pay at https://toll-review.{suffix}/pay"
            self.assertEqual(assess(evidence(message))["risk"], "suspicious")

    def test_legitimate_toll_receipt_and_bank_app_notice_are_not_scam_verdicts(self):
        for message in ["E-ZPass: payment received. Thank you.", "Your bank account statement is ready. Open the official app to view it."]:
            self.assertEqual(assess(evidence(message))["risk"], "no_strong_indicators")


if __name__ == "__main__":
    unittest.main()
