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

    def test_family_contact_change_is_cautious_supporting_signal(self):
        for message in ["Hi mom, this is my new number.", "Hey mum, my phone is broken. Text me here.", "Hello dad, I've lost my phone. Can you message me?", "Hi father, I am using a temporary number.", "Hi mom, I have a new number.", "Hello dad, I broke my phone."]:
            with self.subTest(message=message):
                signals = [s for s in analyze_text(message)["signals"] if s["id"] == "family_impersonation_opener"]
                self.assertEqual(len(signals), 1)
                self.assertEqual(signals[0]["severity"], "medium")
                self.assertIn("does not prove a scam", signals[0]["description"])

    def test_neutral_phone_and_family_awareness_are_not_flagged(self):
        for message in ["I bought a new phone.", "Hi mom, I bought a new phone.", "Hi mom, is this your new number?", 'Beware of "hi mom, this is my new number" scams.', 'Scam alert: "Hi mum, my phone is broken" messages are circulating.']:
            with self.subTest(message=message):
                self.assertNotIn("family_impersonation_opener", [s["id"] for s in analyze_text(message)["signals"]])

    def test_toll_demand_with_link_is_not_a_tld_rule(self):
        for message in ["E-ZPass: Your toll balance is due. Pay now at https://toll-review.io/pay", "EZPass: You have an unpaid toll. Visit https://toll-review.com", "Turnpike notice: settle your toll at toll-review.io/pay"]:
            with self.subTest(message=message):
                signals = [s for s in analyze_text(message)["signals"] if s["id"] == "toll_payment_link"]
                self.assertEqual(len(signals), 1)
                self.assertEqual(signals[0]["severity"], "medium")

    def test_toll_receipts_app_reminders_and_protective_text_are_not_flagged(self):
        for message in ["E-ZPass: payment received. Your toll receipt is at https://toll.example.io/receipt", "Your toll balance is due. Open the official app to review it.", "Your toll payment was processed. Thank you.", "Your account statement is ready at https://statements.example.io", "Beware of E-ZPass unpaid toll texts asking you to pay at https://toll-review.io", "Never pay a toll through https://toll-review.io"]:
            with self.subTest(message=message):
                self.assertNotIn("toll_payment_link", [s["id"] for s in analyze_text(message)["signals"]])


if __name__ == "__main__":
    unittest.main()
