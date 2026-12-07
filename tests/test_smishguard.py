"""
SmishGuard tests.

Run from the smishguard folder:

    ..\\minilm_gpu\\Scripts\\python.exe -m unittest discover -s tests -v

Policy tests replace the text model and the urlscan.io investigation
with controlled fakes, so every decision path can be forced exactly.
No network requests are made, and the real sender history file is
never read or written (history is kept in memory during the tests).
"""

import sys
import unittest
import warnings
from collections import defaultdict
from pathlib import Path
from unittest import mock

warnings.filterwarnings("ignore")

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "hierarchical_models"))

import action_analyzer                      # noqa: E402
import behavior_analyzer                    # noqa: E402
import engine_v2                            # noqa: E402
import engine_v4                            # noqa: E402
import hierarchical_nlp                     # noqa: E402
from text_preprocessing import mask_urls    # noqa: E402
from url_investigator import extract_url_candidates  # noqa: E402


# ======================================================
# HELPERS
# ======================================================

def fake_text(prediction, smishing_probability=None):
    """Return what hierarchical_nlp.analyze_text would return."""

    if prediction == "ham":
        return {
            "model_version": "TEST",
            "stage1_prediction": "ham",
            "stage1_scores": {"ham": 0.9, "non_ham": 0.1},
            "stage2_prediction": None,
            "stage2_scores": None,
            "final_prediction": "ham",
        }

    if smishing_probability is None:
        smishing_probability = 0.9 if prediction == "smishing" else 0.1

    return {
        "model_version": "TEST",
        "stage1_prediction": "non_ham",
        "stage1_scores": {"ham": 0.1, "non_ham": 0.9},
        "stage2_prediction": prediction,
        "stage2_scores": {
            "smishing": smishing_probability,
            "spam": 1 - smishing_probability,
        },
        "final_prediction": prediction,
    }


def fake_page(
    http_status="200",
    malicious=False,
    has_verdicts=True,
    title="Store",
    headings=None,
    buttons=None,
    input_fields=None,
    full_text="Welcome to our store",
    status="completed",
):
    """One urlscan.io investigation, as comparison.py returns it."""

    content = None
    if status == "completed":
        content = {
            "title": title,
            "description": "",
            "headings": headings or [],
            "paragraphs": [],
            "buttons": buttons or [],
            "input_fields": input_fields or [],
            "form_count": 1 if input_fields else 0,
            "full_text": full_text,
        }

    return {
        "status": status,
        "page": {"http_status": http_status},
        "security": {
            "malicious": malicious,
            "has_verdicts": has_verdicts,
        },
        "network": {},
        "content": content,
    }


def run_engine(
    message,
    prediction="ham",
    smishing_probability=None,
    pages=None,
    semantic_points=None,
    scan_error=False,
    real_semantics=False,
    **kwargs,
):
    """
    Run engine_v4.analyze_sms with a fixed text prediction.

    pages: list of fake_page() results, one per URL in the message.
           None means URL scanning is switched off.
    semantic_points: number, or list with one value per URL.
    """

    url_report = None
    if pages is not None:
        candidates = extract_url_candidates(message)
        investigations = []
        for candidate, page in zip(candidates, pages):
            item = dict(page)
            item["candidate"] = candidate
            investigations.append(item)
        url_report = {
            "url_candidates": candidates,
            "url_count": len(candidates),
            "investigations": investigations,
        }

    if isinstance(semantic_points, list):
        semantic_results = [
            {"status": "completed", "semantic_points": p, "matches": []}
            for p in semantic_points
        ]
    else:
        semantic_results = None

    def fake_semantics(msg, content):
        if semantic_results is not None:
            return semantic_results.pop(0)
        return {
            "status": "completed",
            "semantic_points": semantic_points or 0,
            "matches": [],
        }

    def fake_scan(msg, api_key=None):
        if scan_error:
            raise RuntimeError("urlscan unavailable")
        return url_report

    semantics_patch = (
        mock.patch.object(engine_v4, "compare_semantics", wraps=engine_v4.compare_semantics)
        if real_semantics
        else mock.patch.object(engine_v4, "compare_semantics", side_effect=fake_semantics)
    )

    with mock.patch.object(
        engine_v2, "analyze_text",
        return_value=fake_text(prediction, smishing_probability),
    ), mock.patch.object(
        engine_v2, "analyze_message_urls", side_effect=fake_scan,
    ), semantics_patch:
        return engine_v4.analyze_sms(
            message,
            scan_urls=pages is not None or scan_error,
            **kwargs,
        )


def result_of(report):
    analysis = report["classification_analysis"]
    return analysis["final_classification"], analysis["decision_policy"]


class InMemoryHistory(unittest.TestCase):
    """Keep sender history in memory so tests never touch the real file."""

    def setUp(self):
        self._history = mock.patch.object(
            behavior_analyzer, "sender_history", defaultdict(list)
        )
        self._save = mock.patch.object(behavior_analyzer, "save_history")
        self._history.start()
        self._save.start()

    def tearDown(self):
        self._history.stop()
        self._save.stop()


# ======================================================
# 1. LINK MASKING (Model E input)
# ======================================================

class TestLinkMasking(unittest.TestCase):

    def test_masks_https_link(self):
        self.assertEqual(
            mask_urls("Shop https://Gap.com/a4jJN now").split(),
            ["shop", "urltoken", "now"],
        )

    def test_masks_www_and_bare_domains(self):
        for text in ["go to www.site.org/x", "go to bit.ly/3abc", "go to tgt.biz"]:
            with self.subTest(text=text):
                self.assertIn("urltoken", mask_urls(text))

    def test_masks_email_before_domain(self):
        masked = mask_urls("write to help@shop.com today")
        self.assertIn("emailtoken", masked)
        self.assertNotIn("urltoken", masked)

    def test_leaves_ordinary_text_alone(self):
        for text in ["save 3.5% today", "made in the U.S.", "e.g. tomorrow", "ok"]:
            with self.subTest(text=text):
                self.assertNotIn("urltoken", mask_urls(text))

    def test_lowercases(self):
        self.assertEqual(mask_urls("WIN NOW"), "win now")


# ======================================================
# 2. URL EXTRACTION
# ======================================================

class TestUrlExtraction(unittest.TestCase):

    def test_finds_links_in_common_forms(self):
        cases = {
            "Pay at https://pay-now.com/x": "https://pay-now.com/x",
            "Pay at HTTP://PAY-NOW.COM/X": "HTTP://PAY-NOW.COM/X",
            "Visit www.pay-now.com today": "www.pay-now.com",
            "Visit bit.ly/3xYz now": "bit.ly/3xYz",
            "Login at http://192.168.10.5/login": "http://192.168.10.5/login",
        }
        for message, expected in cases.items():
            with self.subTest(message=message):
                self.assertIn(expected, extract_url_candidates(message))

    def test_strips_trailing_punctuation(self):
        self.assertEqual(
            extract_url_candidates("Go to https://a-shop.com/x."),
            ["https://a-shop.com/x"],
        )

    def test_deduplicates(self):
        message = "https://a-shop.com/x and again https://a-shop.com/x"
        self.assertEqual(len(extract_url_candidates(message)), 1)

    def test_no_links_in_plain_text(self):
        for message in [
            "See you at 5.30 tomorrow",
            "Hey, are you coming to dinner?",
            "Price is $3.99 only",
        ]:
            with self.subTest(message=message):
                self.assertEqual(extract_url_candidates(message), [])


# ======================================================
# 3. REQUESTED ACTIONS AND SIGNALS
# ======================================================

class TestActionDetection(unittest.TestCase):

    def actions(self, text):
        return set(action_analyzer.detect_actions(text))

    def test_code_requests_are_detected(self):
        for text in [
            "Send me the OTP you just received",
            "We just sent you a verification code. Please share the code with me.",
            "I sent my code to your number by mistake, can you forward it to me?",
            "We texted you a 6-digit code. Reply with the code to confirm.",
            "What is the verification code you just received?",
            "Your security code was sent to this phone. Please read it back to our agent.",
            "Your code 482913 was sent by mistake, please share it with me",
        ]:
            with self.subTest(text=text):
                self.assertIn("share_code", self.actions(text))

    def test_code_warnings_and_promos_are_not_requests(self):
        for text in [
            "Your verification code is 482913. Do not share this code with anyone.",
            "Your OTP is 4471. Never share your OTP with anyone.",
            "123456 is your Amazon OTP. Don't share it.",
            "Your Uber code: 8812. No one will ever ask you to share this code.",
            "G-552913 is your Google verification code.",
            "Use code SAVE20 and share it with friends!",
            "Use promo code GFPLUS. Share it with your friends!",
            "Can you send me the wifi code? I forgot it",
        ]:
            with self.subTest(text=text):
                self.assertNotIn("share_code", self.actions(text))

    def test_payment_and_login_requests(self):
        self.assertIn("make_payment", self.actions("Pay the $1.99 fee now"))
        self.assertIn("make_payment", self.actions("please send me some money"))
        self.assertIn("verify_credentials", self.actions("Verify your account today"))
        self.assertIn("verify_credentials", self.actions("Log in to restore access"))
        self.assertNotIn("make_payment", self.actions("Thanks for using PayPal"))

    def test_no_action(self):
        self.assertEqual(
            action_analyzer.detect_actions("See you at dinner"),
            ["no_action_detected"],
        )

    def test_signals(self):
        signals = action_analyzer.detect_context_signals(
            "Hi Mom, this is my new number. Act now, it's urgent!"
        )
        for expected in ["urgency", "new_number", "family_reference"]:
            with self.subTest(signal=expected):
                self.assertIn(expected, signals)


# ======================================================
# 4. DECISION POLICIES (text model and urlscan are faked)
# ======================================================

class TestPolicies(InMemoryHistory):

    def assertScoresAddUp(self, report):
        analysis = report["classification_analysis"]
        totals = defaultdict(int)
        for row in analysis["point_distribution"]:
            totals[row["category"]] += row["points"]
        self.assertEqual(totals["legitimacy"], analysis["legitimacy_score"])
        self.assertEqual(totals["spam"], analysis["spam_score"])
        self.assertEqual(totals["smishing"], analysis["smishing_score"])

    # ---------- P1: malicious URL ----------

    def test_p1_malicious_url_overrides_everything(self):
        report = run_engine(
            "Gap Factory: 25% off. Code GFPLUS. https://gap-sale.com/x Reply STOP to opt out",
            prediction="spam",
            pages=[fake_page(malicious=True)],
            semantic_points=3,
            sender="known", expected="yes",
            repeating_message=True, frequent_sender=True,
        )
        self.assertEqual(result_of(report), ("likely_smishing", "P1_malicious_url"))
        self.assertEqual(report["threat_assessment"]["final_risk"], "high_risk")
        self.assertScoresAddUp(report)

    # ---------- P2: hard indicators ----------

    def test_p2_code_request_even_from_known_sender(self):
        report = run_engine(
            "Hi, this is your bank. We sent you a verification code. Please share the code with me.",
            prediction="ham",
            sender="known", expected="yes",
        )
        self.assertEqual(result_of(report), ("likely_smishing", "P2_hard_indicator"))

    def test_p2_family_impersonation(self):
        report = run_engine(
            "Hi Mom, this is my new number. Please send me money for rent, I'll pay you back.",
            prediction="ham",
        )
        self.assertEqual(result_of(report), ("likely_smishing", "P2_hard_indicator"))

    def test_p2_page_asks_for_unmentioned_login(self):
        report = run_engine(
            "Your order has shipped! See details https://shop-orders.com/x",
            prediction="spam",
            pages=[fake_page(
                title="Sign in to continue",
                buttons=["Sign in"],
                input_fields=["username", "password"],
            )],
            semantic_points=2,
        )
        self.assertEqual(result_of(report), ("likely_smishing", "P2_hard_indicator"))

    def test_legit_otp_is_not_a_hard_indicator(self):
        report = run_engine(
            "Your verification code is 482913. Do not share this code with anyone.",
            prediction="ham",
            sender="known", expected="yes",
        )
        self.assertEqual(result_of(report), ("likely_ham", "P5_legitimate_context"))

    # ---------- P3: accumulated smishing evidence ----------

    def test_p3_possible_smishing(self):
        report = run_engine(
            "Verify your account information today",
            prediction="smishing", smishing_probability=0.9,
        )
        # NLP 2 + login request 2 = 4
        self.assertEqual(result_of(report), ("possible_smishing", "P3_smishing_evidence"))
        self.assertEqual(report["classification_analysis"]["smishing_score"], 4)

    def test_p3_likely_smishing_at_six_points(self):
        report = run_engine(
            "Verify your account immediately",
            prediction="smishing", smishing_probability=0.9,
            sender="unknown",
        )
        # NLP 2 + login 2 + urgency 1 + unknown sender 1 = 6
        self.assertEqual(result_of(report), ("likely_smishing", "P3_smishing_evidence"))
        self.assertScoresAddUp(report)

    def test_p3_needs_more_than_legitimacy(self):
        report = run_engine(
            "Verify your account information today",
            prediction="smishing", smishing_probability=0.9,
            sender="known", expected="yes",
        )
        # smishing 4 vs legitimacy 4: a tie is not enough for P3
        self.assertNotEqual(result_of(report)[1], "P3_smishing_evidence")

    def test_nlp_confidence_boundary(self):
        def nlp_points(probability):
            report = run_engine(
                "hello there", prediction="smishing",
                smishing_probability=probability,
            )
            rows = report["classification_analysis"]["point_distribution"]
            return next(r["points"] for r in rows if r["policy"] == "NLP predicts smishing")

        self.assertEqual(nlp_points(0.69), 1)
        self.assertEqual(nlp_points(0.70), 2)

    # ---------- P4: spam ----------

    def test_p4_spam_from_user_context(self):
        report = run_engine(
            "New winter styles are here", prediction="spam",
            repeating_message=True, frequent_sender=True,
        )
        self.assertEqual(result_of(report), ("likely_spam", "P4_spam_evidence"))

    def test_p4_spam_from_opt_out_and_promo_text(self):
        report = run_engine(
            "Old Navy: 50% off everything! Reply STOP to opt out",
            prediction="spam",
        )
        self.assertEqual(result_of(report), ("likely_spam", "P4_spam_evidence"))

    def test_spam_with_payment_request_is_not_likely_spam(self):
        report = run_engine(
            "Pay your balance now. Reply STOP to opt out",
            prediction="spam",
            repeating_message=True, frequent_sender=True,
        )
        self.assertNotEqual(result_of(report)[0], "likely_spam")

    def test_wanted_messages_are_not_spam(self):
        report = run_engine(
            "New winter styles are here", prediction="spam",
            repeating_message=True, frequent_sender=True,
            wanted_message="yes",
        )
        self.assertNotEqual(result_of(report)[0], "likely_spam")

    def test_screenshot_case_known_sender_with_mismatched_page(self):
        report = run_engine(
            "Gap Factory: Your text-only bonus 25% off is here. Code GFPLUS. "
            "Use it on new winter styles up to 75% off. Excl apply. "
            "https://smsgapfactory.com/a4jJNMqdZ81V",
            prediction="smishing", smishing_probability=0.55,
            pages=[fake_page()],
            semantic_points=0,
            sender="known", expected="yes",
            repeating_message=True, frequent_sender=True,
        )
        self.assertEqual(result_of(report), ("likely_spam", "P4_spam_evidence"))

    # ---------- P5: legitimate context ----------

    def test_p5_known_and_expected(self):
        report = run_engine(
            "See you at the meeting tomorrow", prediction="ham",
            sender="known", expected="yes",
        )
        self.assertEqual(result_of(report), ("likely_ham", "P5_legitimate_context"))

    # ---------- P6: unchecked link ----------

    def test_p6_unchecked_link_follows_text_model(self):
        message = "Details here https://some-site.com/x"
        for prediction, expected in [
            ("smishing", "possible_smishing"),
            ("spam", "possible_spam"),
            ("ham", "inconclusive"),
        ]:
            with self.subTest(prediction=prediction):
                report = run_engine(message, prediction=prediction, smishing_probability=0.6)
                self.assertEqual(result_of(report), (expected, "P6_unverified_link"))

    def test_scan_failure_is_treated_as_unchecked(self):
        report = run_engine(
            "Details here https://some-site.com/x",
            prediction="smishing", smishing_probability=0.6,
            scan_error=True,
        )
        self.assertEqual(result_of(report)[1], "P6_unverified_link")
        self.assertIn(
            "URL investigation could not be completed",
            report["threat_assessment"]["evidence"],
        )

    def test_scan_off_is_explained(self):
        report = run_engine(
            "Details here https://some-site.com/x", prediction="spam",
        )
        self.assertIn(
            "Link not checked: live URL investigation is switched off",
            report["threat_assessment"]["evidence"],
        )

    # ---------- P7: text model fallback ----------

    def test_p7_no_link_no_context(self):
        for prediction in ["ham", "spam", "smishing"]:
            with self.subTest(prediction=prediction):
                report = run_engine(
                    "hello there", prediction=prediction, smishing_probability=0.6
                )
                self.assertEqual(
                    result_of(report), (f"possible_{prediction}", "P7_nlp_fallback")
                )

    # ---------- website evidence ----------

    def test_404_adds_one_point(self):
        report = run_engine(
            "Details here https://some-site.com/x", prediction="ham",
            pages=[fake_page(http_status="404", status="page_unavailable")],
        )
        analysis = report["classification_analysis"]
        self.assertEqual(analysis["content_verification"], "destination_unavailable")
        self.assertEqual(analysis["smishing_score"], 1)

    def test_blocked_page_is_not_compared(self):
        report = run_engine(
            "Shop our sale https://big-store.com/x", prediction="spam",
            pages=[fake_page(title="Access Denied", full_text="Access Denied")],
            semantic_points=0,
        )
        self.assertEqual(report["semantic_comparison"][0]["status"], "blocked")
        self.assertEqual(report["classification_analysis"]["content_verification"], "blocked")
        self.assertEqual(report["classification_analysis"]["smishing_score"], 0)

    def test_multiple_links_use_weakest_agreement(self):
        report = run_engine(
            "Track https://store-one.com/a or https://store-two.com/b",
            prediction="spam",
            pages=[fake_page(), fake_page()],
            semantic_points=[3, 0],
        )
        analysis = report["classification_analysis"]
        self.assertEqual(analysis["semantic_points"], 0)
        self.assertEqual(analysis["content_verification"], "content_mismatch")

    def test_strong_agreement_adds_legitimacy(self):
        report = run_engine(
            "Your Gap order has shipped https://gap.com/orders",
            prediction="ham",
            pages=[fake_page()],
            semantic_points=3,
            sender="known", expected="yes",
        )
        self.assertEqual(report["classification_analysis"]["legitimacy_score"], 7)
        self.assertEqual(result_of(report), ("likely_ham", "P5_legitimate_context"))


# ======================================================
# 5. SENDER HISTORY
# ======================================================

class TestSenderHistory(InMemoryHistory):

    def remember(self, sender, texts):
        for text in texts:
            behavior_analyzer.add_to_history(sender, text, "ham", verified=True)

    def test_needs_three_reviewed_messages(self):
        self.remember("Amazon", ["Your order has shipped.", "Your order was delivered."])
        result = behavior_analyzer.analyze_sender_behavior("Amazon", "Your order has shipped.")
        self.assertEqual(result["behavior_status"], "insufficient_history")

    def test_new_sensitive_request_adds_smishing_points(self):
        self.remember("Amazon", [
            "Your Amazon order has shipped and arrives Tuesday.",
            "Your Amazon order was delivered to your front door.",
            "Your Amazon package is out for delivery today.",
        ])
        report = run_engine(
            "Amazon: verify your account and pay the $2 fee to release your package",
            prediction="smishing", smishing_probability=0.9,
            sender_id="Amazon",
        )
        rows = report["classification_analysis"]["point_distribution"]
        points = next(r["points"] for r in rows if r["policy"] == "New sensitive request from sender")
        self.assertEqual(points, 2)
        self.assertEqual(report["behavior_analysis"]["behavior_status"], "new_behavior")

    def test_consistent_message_adds_legitimacy(self):
        self.remember("Amazon", [
            "Your Amazon order has shipped and arrives Tuesday.",
            "Your Amazon order has shipped and arrives Friday.",
            "Your Amazon order has shipped and arrives Monday.",
        ])
        report = run_engine(
            "Your Amazon order has shipped and arrives Thursday.",
            prediction="ham", sender_id="Amazon",
        )
        self.assertEqual(report["behavior_analysis"]["behavior_status"], "consistent")
        rows = report["classification_analysis"]["point_distribution"]
        points = next(r["points"] for r in rows if r["policy"] == "Consistent with sender history")
        self.assertEqual(points, 1)


# ======================================================
# 6. REAL MODEL E AND FULL PIPELINE (no network)
# ======================================================

class TestModelE(InMemoryHistory):

    def smishing_score(self, text):
        result = hierarchical_nlp.analyze_text(text, "E")
        return result["final_prediction"], (result["stage2_scores"] or {}).get("smishing")

    def test_model_loads(self):
        stage1, stage2 = hierarchical_nlp.load_models("E")
        self.assertEqual(set(stage1.classes_), {"ham", "non_ham"})
        self.assertEqual(set(stage2.classes_), {"spam", "smishing"})

    def test_link_spelling_does_not_matter(self):
        base = "Your parcel is waiting, update your address: {}"
        a = self.smishing_score(base.format("https://usps-help.com/a1"))
        b = self.smishing_score(base.format("https://qq-zz-9.top/X9fj2KLmPq"))
        self.assertEqual(a, b)

    def test_letter_case_does_not_matter(self):
        self.assertEqual(
            self.smishing_score("YOU HAVE WON A PRIZE, CLAIM NOW"),
            self.smishing_score("you have won a prize, claim now"),
        )

    def test_same_input_same_output(self):
        text = "Chase: unusual sign-in. Verify at https://chase-verify.info"
        self.assertEqual(self.smishing_score(text), self.smishing_score(text))

    def test_clear_cases(self):
        cases = [
            ("Hey, are you coming over for dinner tonight?", "ham"),
            ("Chase Alert: unusual sign-in detected. Verify your account "
             "immediately at https://chase-secure-login.info", "smishing"),
            ("Gap Factory: Your text-only bonus 25% off is here. Code GFPLUS. "
             "Use it on new winter styles up to 75% off. Excl apply. "
             "https://smsgapfactory.com/a4jJNMqdZ81V", "spam"),
        ]
        for text, expected in cases:
            with self.subTest(text=text[:40]):
                self.assertEqual(self.smishing_score(text)[0], expected)

    def test_bad_inputs_are_rejected(self):
        for bad in ["", "   ", "\n\t", None, 12345]:
            with self.subTest(value=repr(bad)):
                with self.assertRaises(ValueError):
                    engine_v4.analyze_sms(bad, model_version="E")

    def test_unusual_inputs_do_not_crash(self):
        for text in [
            "😀😀😀",
            "https://only-a-link.com/x",
            "ok",
            "Su paquete no pudo ser entregado. Actualice su dirección: https://correos-envio.top",
            "आपका खाता बंद कर दिया जाएगा, अभी सत्यापित करें",
            "Fwd: &amp; &lt;b&gt;Free&lt;/b&gt; gift!!!",
            "line one\nline two\n\nline three",
            "word " * 4000,
        ]:
            with self.subTest(text=text[:30]):
                report = engine_v4.analyze_sms(text, model_version="E")
                self.assertIn(
                    report["classification_analysis"]["final_classification"],
                    {
                        "likely_smishing", "possible_smishing",
                        "likely_spam", "possible_spam",
                        "likely_ham", "possible_ham", "inconclusive",
                    },
                )


# ======================================================
# 7. REAL WEBSITE MATCHING (MiniLM, saved page, no network)
# ======================================================

FIXTURES = Path(__file__).resolve().parent / "fixtures"

GAP_MESSAGE = (
    "Gap Factory: Your text-only bonus 25% off is here. Code GFPLUS. "
    "Use it on new winter styles up to 75% off. Excl apply. "
    "https://smsgapfactory.com/a4jJNMqdZ81V"
)


def gap_page():
    import json
    with open(FIXTURES / "gap_factory_page.json", encoding="utf-8") as f:
        page = json.load(f)
    page.pop("_note", None)
    return page


class TestRealWebsiteMatching(InMemoryHistory):

    def compare(self, message, content):
        from semantic_comparison_v4 import compare_semantics
        return compare_semantics(message, content)

    def test_result_shape(self):
        result = self.compare(GAP_MESSAGE, gap_page())
        self.assertEqual(result["status"], "completed")
        self.assertIn(result["semantic_points"], {0, 1, 2, 3})
        self.assertTrue(result["matches"])
        for match in result["matches"]:
            self.assertGreaterEqual(match["similarity"], -1.0)
            self.assertLessEqual(match["similarity"], 1.0)
            self.assertNotIn("http", match["message_section"])

    def test_matching_message_scores_higher_than_unrelated(self):
        related = self.compare(
            "Gap Factory sale: up to 75% off women's clothes. Extra 20% off "
            "with code ALLYOURS. Free shipping on orders over $50.",
            gap_page(),
        )
        unrelated = self.compare(
            "Chase: Your account has been locked. Verify your identity to restore access.",
            gap_page(),
        )
        self.assertGreaterEqual(related["semantic_points"], 2)
        self.assertEqual(unrelated["semantic_points"], 0)
        self.assertGreater(related["coverage"], unrelated["coverage"])

    def test_nothing_to_compare(self):
        self.assertEqual(
            self.compare("https://smsgapfactory.com/a4jJNMqdZ81V", gap_page())["status"],
            "unavailable",
        )
        self.assertEqual(
            self.compare("hello there", {"title": "", "full_text": ""})["status"],
            "unavailable",
        )

    def test_full_engine_with_real_matching(self):
        page = gap_page()
        report = run_engine(
            GAP_MESSAGE,
            prediction="spam", smishing_probability=0.46,
            pages=[fake_page(
                title=page["title"],
                headings=page["headings"],
                full_text=page["full_text"],
            )],
            real_semantics=True,
            sender="known", expected="yes",
            repeating_message=True, frequent_sender=True,
        )
        self.assertEqual(report["semantic_comparison"][0]["status"], "completed")
        self.assertEqual(result_of(report), ("likely_spam", "P4_spam_evidence"))


# ======================================================
# 8. MODEL D
# ======================================================

class TestModelD(InMemoryHistory):

    def test_model_loads(self):
        stage1, stage2 = hierarchical_nlp.load_models("D")
        self.assertEqual(set(stage1.classes_), {"ham", "non_ham"})
        self.assertEqual(set(stage2.classes_), {"spam", "smishing"})

    def test_clear_cases(self):
        for text, expected in [
            ("Hey, are you coming over for dinner tonight?", "ham"),
            ("Chase Alert: unusual sign-in detected. Verify your account "
             "immediately at https://chase-secure-login.info", "smishing"),
        ]:
            with self.subTest(text=text[:40]):
                self.assertEqual(
                    hierarchical_nlp.analyze_text(text, "D")["final_prediction"],
                    expected,
                )

    def test_full_engine_runs(self):
        report = engine_v4.analyze_sms(GAP_MESSAGE, model_version="D")
        self.assertEqual(report["text_analysis"]["model_version"], "D")

    def test_unknown_model_is_rejected(self):
        with self.assertRaises(ValueError):
            hierarchical_nlp.analyze_text("hello", "Z")


# ======================================================
# 9. APP SCREENS (Streamlit's own test runner, no browser)
# ======================================================

class TestAppScreens(InMemoryHistory):

    APP = str(PROJECT / "app_v4.py")

    def start(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(self.APP, default_timeout=300)
        app.run()
        self.assertFalse(app.exception, [e.value for e in app.exception])
        return app

    def button(self, app, label):
        return next(b for b in app.button if b.label == label)

    def model_picker(self, app):
        return next(s for s in app.selectbox if s.label == "Classification model")

    def checkbox(self, app, label):
        return next(c for c in app.checkbox if c.label == label)

    def analyze(self, app, message, sender_id=""):
        app.text_area[0].input(message)
        if sender_id:
            next(t for t in app.text_input if t.label == "Sender identifier").input(sender_id)
        self.button(app, "Analyze message").click()
        app.run()
        self.assertFalse(app.exception, [e.value for e in app.exception])
        return app

    def shown(self, elements):
        return [e.value for e in elements]

    def test_starts_with_model_e_and_scanning_off(self):
        app = self.start()
        self.assertEqual(self.model_picker(app).value, "E")
        self.assertFalse(self.checkbox(app, "Enable live URL investigation").value)

    def test_empty_message_shows_error(self):
        app = self.analyze(self.start(), "   ")
        self.assertIn("Please enter a message.", self.shown(app.error))

    def test_scanning_without_key_shows_error(self):
        app = self.start()
        self.checkbox(app, "Enable live URL investigation").check()
        app.run()
        app = self.analyze(app, GAP_MESSAGE)
        self.assertIn("Please enter your urlscan.io API key.", self.shown(app.error))

    def test_promo_shows_likely_spam(self):
        app = self.analyze(self.start(), GAP_MESSAGE)
        self.assertIn("Likely Spam", self.shown(app.warning))
        self.assertIn("SPAM", [m.value for m in app.metric])
        self.assertIn("Link not checked: live URL investigation is switched off",
                      " ".join(self.shown(app.text)))

    def test_code_request_shows_likely_smishing(self):
        app = self.analyze(
            self.start(),
            "Hi, this is your bank. We sent you a verification code. "
            "Please share the code with me.",
        )
        self.assertIn("Likely Smishing", self.shown(app.error))

    def test_each_model_can_be_selected(self):
        for model in ["E", "B", "D"]:
            with self.subTest(model=model):
                app = self.start()
                self.model_picker(app).select(model)
                app.run()
                app = self.analyze(app, GAP_MESSAGE)
                self.assertIn(f"Model: {model}", " ".join(self.shown(app.text) + self.shown(app.markdown)))

    def test_save_and_clear_sender_history(self):
        app = self.analyze(
            self.start(),
            "Your Amazon order has shipped and arrives Tuesday.",
            sender_id="TestSender",
        )
        save = self.button(app, "Save reviewed message")
        self.assertTrue(save.disabled, "saving must need the verification tick")

        self.checkbox(
            app,
            "I independently verified this message as legitimate "
            "and removed confidential information.",
        ).check()
        app.run()
        self.button(app, "Save reviewed message").click()
        app.run()
        self.assertIn("Reviewed message saved.", self.shown(app.success))
        self.assertEqual(len(behavior_analyzer.get_sender_history("TestSender")), 1)

        # Saving the same text again is refused
        self.button(app, "Save reviewed message").click()
        app.run()
        self.assertIn("This message is already stored.", self.shown(app.warning))
        self.assertEqual(len(behavior_analyzer.get_sender_history("TestSender")), 1)

        clear = self.button(app, "Clear sender history")
        self.assertTrue(clear.disabled, "clearing must need the confirmation tick")
        self.checkbox(app, "Confirm deletion of this sender's history").check()
        app.run()
        self.button(app, "Clear sender history").click()
        app.run()
        self.assertIn("Sender history cleared.", self.shown(app.success))
        self.assertEqual(behavior_analyzer.get_sender_history("TestSender"), [])

    def test_history_writes_never_reach_disk(self):
        # save_history is replaced for every test in this file
        self.assertIsInstance(behavior_analyzer.save_history, mock.MagicMock)


if __name__ == "__main__":
    unittest.main(verbosity=2)
