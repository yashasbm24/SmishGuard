import unittest
from smishguard_next.local_nlp import analyze_text


class LocalNLPTests(unittest.TestCase):
    def test_otp_request_is_flagged_despite_baseline_ham(self):
        result = analyze_text("Your bank needs help. Call this number and tell the agent your verification code.")
        self.assertTrue(result["sensitive_request"])
        self.assertTrue(any(s["severity"] == "high" for s in result["signals"]))

    def test_do_not_share_is_not_secret_request(self):
        for message in ["Your OTP is 123456. Never share your OTP.", "Do not share your password.", "Don't give anyone your verification code.", "We will not ask you to share your password.", "Never share your password, tell us your name only."]:
            with self.subTest(message=message):
                self.assertFalse(analyze_text(message)["sensitive_request"])

    def test_negative_phrase_elsewhere_does_not_hide_request(self):
        self.assertTrue(analyze_text("Don't delay; tell us your OTP now.")["sensitive_request"])
        self.assertTrue(analyze_text("Do not worry, send your password to our agent.")["sensitive_request"])

    def test_disguised_link_is_evidence(self):
        self.assertTrue(analyze_text("Your parcel is held. Visit hxxps://parcel-check[.]com to pay.")["obfuscated_text"])

    def test_category_separate_from_risk(self):
        self.assertEqual(analyze_text("Bank offer: 10% cashback. Opt out any time.")["category"], "promotion")
        self.assertEqual(analyze_text("Your KYC is incomplete. Complete it through the website.")["category"], "account_notification")

    def test_urgency_alone_is_informational(self):
        result = analyze_text("Your account is suspended. Open the bank app for details.")
        self.assertTrue(result["urgency"])
        self.assertFalse(result["sensitive_request"])
        self.assertTrue(all(s["severity"] == "info" for s in result["signals"]))

    def test_punctuation_is_insufficient(self):
        self.assertFalse(analyze_text("!!!")["meaningful_text"])
        for text in ["", " ", "x" * 20001, None]:
            with self.assertRaises(ValueError):
                analyze_text(text)


if __name__ == "__main__":
    unittest.main()
