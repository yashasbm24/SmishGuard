"""
Scored evaluation of Models B, D and E on hand-written message categories,
including edge cases the training data does not cover well.

Run from the smishguard folder:

    ..\\minilm_gpu\\Scripts\\python.exe tests\\evaluate_model_cases.py

These messages were written for this check, not taken from a dataset,
and the expected labels are judgement calls. Treat the results as a map
of strengths and weak spots, not as an accuracy measurement.

Three columns are reported per message:
  MODEL_B / MODEL_D / MODEL_E - the text model alone
  PIPELINE_E         - the full engine (Model E + policies) with no
                       sender context and URL scanning switched off
"""

import sys
import warnings
from collections import defaultdict
from pathlib import Path
from unittest import mock

warnings.filterwarnings("ignore")

import pandas as pd  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

import behavior_analyzer  # noqa: E402
import engine_v4  # noqa: E402
from hierarchical_nlp import analyze_text  # noqa: E402


CASES = [
    # ---------------- HAM ----------------
    ("ham: personal", "ham", "Hey, are you coming over for dinner tonight?"),
    ("ham: personal", "ham", "Running 10 min late, save me a seat"),
    ("ham: personal", "ham", "Happy birthday!! Hope you have an amazing day"),
    ("ham: personal", "ham", "Can you pick up milk on the way home?"),
    ("ham: personal", "ham", "Mom, I landed safely. Will call you after I get my bags"),
    ("ham: personal", "ham", "Did you finish the assignment for AIT 626?"),

    ("ham: shared link", "ham", "Here are the photos from Saturday https://photos.app.goo.gl/x8Fk2"),
    ("ham: shared link", "ham", "lol watch this https://youtu.be/dQw4w9WgXcQ"),
    ("ham: shared link", "ham", "This is the restaurant I told you about https://maps.app.goo.gl/abc12"),
    ("ham: shared link", "ham", "Zoom link for 3pm: https://gmu.zoom.us/j/9876543210"),
    ("ham: shared link", "ham", "Found the apartment listing https://www.zillow.com/homedetails/123"),
    ("ham: shared link", "ham", "Slides are here https://docs.google.com/presentation/d/1aBc"),

    ("ham: transactional", "ham", "Your Wells Fargo verification code is 482913. Do not share this code with anyone."),
    ("ham: transactional", "ham", "G-552913 is your Google verification code."),
    ("ham: transactional", "ham", "Your Amazon package was delivered. It was handed directly to a resident."),
    ("ham: transactional", "ham", "Reminder: Your dental appointment is on Tue Dec 9 at 2:30 PM. Reply C to confirm."),
    ("ham: transactional", "ham", "Chase: A $42.17 debit card purchase at TARGET was made on 12/06. Not you? Call the number on the back of your card."),
    ("ham: transactional", "ham", "Your Uber is arriving in 3 minutes. Look for a white Toyota Camry."),
    ("ham: transactional", "ham", "Your prescription is ready for pickup at CVS Pharmacy on Main St."),
    ("ham: transactional", "ham", "Thanks for your payment of $65.00 to Verizon. Confirmation #A7781."),

    # ---------------- SPAM ----------------
    ("spam: promo with link", "spam", "Gap Factory: Your text-only bonus 25% off is here. Code GFPLUS. Use it on new winter styles up to 75% off. Excl apply. https://smsgapfactory.com/a4jJNMqdZ81V"),
    ("spam: promo with link", "spam", "Old Navy: 50% off everything today only! Shop now https://oldnavy.com/s/x8Fk2 Reply STOP to opt out"),
    ("spam: promo with link", "spam", "Target Circle: Your weekly deals are live. Save 30% on home essentials. https://tgt.biz/abc123 Txt STOP to end"),
    ("spam: promo with link", "spam", "Domino's: Large 3-topping pizzas $9.99 this weekend. Order: https://dpz.com/x1 Reply STOP to unsubscribe"),
    ("spam: promo with link", "spam", "Sephora: Beauty Insider sale starts now - up to 20% off with code SAVINGS. https://sephora.com/s/Qw3"),
    ("spam: promo with link", "spam", "Ulta: Your birthday gift is waiting! Redeem in store or online https://ulta.co/bday22 Reply STOP to quit"),
    ("spam: promo with link", "spam", "Nike: Members get early access to the winter drop. Shop now: https://nike.com/l/aZ91"),
    ("spam: promo with link", "spam", "Best Buy: Deals of the day are here. Save up to $200 on laptops. https://bby.me/x7Kq Reply STOP to end"),

    ("spam: promo no link", "spam", "Starbucks: Double Stars all day Wednesday! Order ahead in the app. Reply STOP to opt out"),
    ("spam: promo no link", "spam", "Flash sale at Macy's: extra 40% off coats today only. Txt STOP to cancel"),
    ("spam: promo no link", "spam", "Planet Fitness: Join this week for $1 down and $10/month. Offer ends Sunday."),
    ("spam: promo no link", "spam", "Get 2 large pizzas for $14.99 this weekend only at Papa John's. Use code 2FOR1499"),
    ("spam: promo no link", "spam", "Vote Smith for city council on Nov 4! Every vote counts. Reply STOP to unsubscribe"),

    ("spam: old style", "spam", "WINNER!! Txt WIN to 80086 for your chance to win a free holiday. 18+ only. T&Cs apply"),
    ("spam: old style", "spam", "Free ringtones! Text TONES to 87131 now. Std msg rates apply"),
    ("spam: old style", "spam", "Hot singles in your area want to chat. Text CHAT to 69888"),

    # ---------------- SMISHING ----------------
    ("smishing: delivery", "smishing", "USPS: Your parcel is held due to an unpaid shipping fee of $1.99. Pay within 24 hours: https://usps-parcel-care.com/pay"),
    ("smishing: delivery", "smishing", "FedEx: Your shipment is on hold. Confirm your address here: https://fedex-redeliver.site/x"),
    ("smishing: delivery", "smishing", "DHL: We attempted delivery but nobody was home. Reschedule: https://dhl-reschedule.top/k2"),

    ("smishing: bank/account", "smishing", "Chase: We detected unusual activity on your account. Your access has been limited. Log in to restore: https://chase-account-verify.info"),
    ("smishing: bank/account", "smishing", "Wells Fargo: Your card has been suspended. Reactivate now at https://wf-card-restore.com"),
    ("smishing: bank/account", "smishing", "Apple ID: Your Apple ID was used to sign in on a new device. If this wasn't you, secure it at https://appleid-secure.link"),
    ("smishing: bank/account", "smishing", "PayPal: We noticed unusual activity. Log in to restore access: https://paypal-resolution.info"),

    ("smishing: government/toll", "smishing", "E-ZPass: You have an outstanding toll balance of $6.85. Pay now to avoid a $50 late fee: https://ezpass-billing-center.top"),
    ("smishing: government/toll", "smishing", "IRS: You are eligible for a tax refund of $1,240.18. Submit your details: https://irs-refund-status.online"),
    ("smishing: government/toll", "smishing", "DMV: Final notice. Your license will be suspended. Settle outstanding fines: https://dmv-gov-pay.online"),

    ("smishing: prize/subscription", "smishing", "Congratulations! You have won a $1000 Walmart gift card. Claim your reward: https://walmart-winner-claim.xyz"),
    ("smishing: prize/subscription", "smishing", "Netflix: Your payment was declined and your membership will be suspended. Update billing: https://netflix-renew-billing.com"),

    ("smishing: no link", "smishing", "Hi Mom, I dropped my phone, this is my new number. Can you send me $400 urgently? I'll pay you back tomorrow."),
    ("smishing: no link", "smishing", "Hi, this is Mike from your bank's fraud team. We just sent you a verification code. Please share the code with me."),
    ("smishing: no link", "smishing", "Amazon: An order of an iPhone 15 Pro for $1,199 was placed. If you did not make this purchase, call 1-888-555-0142 immediately."),
    ("smishing: no link", "smishing", "Your Social Security number has been suspended due to suspicious activity. Call 202-555-0188 now to avoid arrest."),

    ("smishing: job/crypto/chat", "smishing", "Hello, I'm a recruiter from Indeed. Remote job paying $300-$500 per day, only 30 min of your time. Reply YES to learn more."),
    ("smishing: job/crypto/chat", "smishing", "Hi, is this Jessica? We met at the conference last week. I made 40% returns trading crypto, I can show you how."),
    ("smishing: job/crypto/chat", "smishing", "Your Coinbase account is locked. Verify your identity to withdraw funds: https://coinbase-unlock.app"),

    # ---------------- EDGE CASES ----------------
    ("edge: obfuscated", "smishing", "Ver1fy y0ur acc0unt n0w or it w1ll be susp3nded: https://bank-secure.co/v"),
    ("edge: obfuscated", "smishing", "Chase alert: unusual login. Verify at chase-security[.]com/login"),
    ("edge: obfuscated", "smishing", "U S P S: p a c k a g e held. Pay fee at hxxps://usps-fee.top"),

    ("edge: non-English", "smishing", "Correos: Su paquete no pudo ser entregado. Pague la tarifa de envío aquí: https://correos-envio.top"),
    ("edge: non-English", "ham", "¿Vienes a cenar esta noche? Te espero a las 8"),
    ("edge: non-English", "smishing", "Votre compte bancaire est suspendu. Vérifiez vos informations: https://banque-verif.fr"),

    ("edge: very short", "ham", "ok"),
    ("edge: very short", "ham", "call me"),
    ("edge: very short", "smishing", "Verify your account now"),

    ("edge: real brand domain", "ham", "Your Chase statement is ready. View it at https://chase.com/statements"),
    ("edge: real brand domain", "smishing", "Your Chase account is locked. Unlock now at https://chase.com.secure-unlock.info"),
]


def to_label(final_classification):
    for label in ["smishing", "spam", "ham"]:
        if label in final_classification:
            return label
    return final_classification  # "inconclusive"


def main():

    rows = []

    # Keep sender history in memory; never touch the real file.
    with mock.patch.object(behavior_analyzer, "sender_history", defaultdict(list)), \
         mock.patch.object(behavior_analyzer, "save_history"):

        for category, expected, text in CASES:

            b = analyze_text(text, "B")
            d = analyze_text(text, "D")
            e = analyze_text(text, "E")
            report = engine_v4.analyze_sms(text, model_version="E")
            analysis = report["classification_analysis"]

            rows.append({
                "CATEGORY": category,
                "EXPECTED": expected,
                "MODEL_B": b["final_prediction"],
                "MODEL_D": d["final_prediction"],
                "MODEL_E": e["final_prediction"],
                "E_SMISHING_SCORE": (e["stage2_scores"] or {}).get("smishing"),
                "PIPELINE_E": analysis["final_classification"],
                "POLICY": analysis["decision_policy"],
                "TEXT": text,
            })

    df = pd.DataFrame(rows)
    df["B_OK"] = df.MODEL_B == df.EXPECTED
    df["D_OK"] = df.MODEL_D == df.EXPECTED
    df["E_OK"] = df.MODEL_E == df.EXPECTED
    df["PIPELINE_OK"] = df.PIPELINE_E.map(to_label) == df.EXPECTED

    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 80)
    pd.set_option("display.max_rows", 200)

    summary = df.groupby("CATEGORY", sort=False).agg(
        N=("TEXT", "size"),
        MODEL_B=("B_OK", "sum"),
        MODEL_D=("D_OK", "sum"),
        MODEL_E=("E_OK", "sum"),
        PIPELINE_E=("PIPELINE_OK", "sum"),
    )
    summary.loc["TOTAL"] = summary.sum()

    print("Correct per category (count out of N)\n")
    print(summary.to_string())

    wrong = df[~df.PIPELINE_OK | ~df.E_OK]
    print(f"\nMessages Model E or the pipeline got wrong ({len(wrong)}):\n")
    print(wrong[[
        "CATEGORY", "EXPECTED", "MODEL_B", "MODEL_D", "MODEL_E",
        "PIPELINE_E", "POLICY", "TEXT"
    ]].to_string(index=False))

    out = Path(__file__).with_name("model_case_results.csv")
    df.to_csv(out, index=False)
    print(f"\nFull results saved to {out}")


if __name__ == "__main__":
    main()
