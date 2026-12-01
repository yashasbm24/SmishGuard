import streamlit as st
import pickle
import math
from collections import Counter
from sandbox.preprocessor import clean_text_for_nlp, extract_meta_features
from sandbox.url_extractor import extract_urls
from sandbox.scanner import inspect_link

# Configure UI page
st.set_page_config(
    page_title="SmishGuard | Phishing SMS & Sandbox Detonator",
    page_icon="🛡️",
    layout="wide"
)

# 1. Load Trained NLP Model Bundle
@st.cache_resource
def load_model():
    with open("models/text_classifier.pkl", "rb") as f:
        return pickle.load(f)

model = load_model()

def extract_ngrams(text):
    words = text.split()
    unigrams = words
    bigrams = [f"{words[i]}_{words[i+1]}" for i in range(len(words)-1)]
    return unigrams + bigrams

def predict_nlp(text):
    cleaned = clean_text_for_nlp(text)
    tokens = [t for t in extract_ngrams(cleaned) if t in model["vocab"]]
    token_counts = Counter(tokens)
    
    scores = {}
    for c in model["class_priors"]:
        log_prob = model["class_priors"][c]
        denom = model["class_totals"][c] + model["alpha"] * model["vocab_size"]
        for tok, count in token_counts.items():
            num = model["class_token_weights"][c].get(tok, 0.0) + model["alpha"]
            log_prob += count * math.log(num / denom)
        scores[c] = log_prob
        
    # Convert log probs to normalized pseudo-probabilities
    max_log = max(scores.values())
    exp_scores = {c: math.exp(v - max_log) for c, v in scores.items()}
    total = sum(exp_scores.values())
    probs = {c: exp_scores[c] / total for c in exp_scores}
    pred_label = max(probs, key=probs.get)
    return pred_label, probs

# --- Header ---
st.title("🛡️ SmishGuard: Phishing SMS Detector & Sandbox")
st.markdown("Combines **NLP text classification** with **automated URL extraction and domain detonation**.")
st.divider()

# --- Preloaded Quick Examples ---
st.subheader("1. Input SMS Message")
col_ex1, col_ex2, col_ex3 = st.columns(3)
sample_input = ""

if col_ex1.button("🚨 USPS Smishing Lure"):
    sample_input = "USPS: Your parcel cannot be delivered due to incomplete address. Confirm details here: http://www.usps.fake-login.xyz/track"
if col_ex2.button("📢 Retail Marketing"):
    sample_input = "FLASH SALE: Get 50% off all apparel this weekend only! Use code SAVE50 at checkout. Stop to opt out."
if col_ex3.button("✅ Legitimate Transaction"):
    sample_input = "Your Uber verification code is 492019. Never share this code with anyone."

sms_text = st.text_area("Paste incoming SMS content here:", value=sample_input, height=110)

remote_scan = st.checkbox("Send full links, including invitation IDs or other tokens, to urlscan.io for an unlisted scan")
if st.button("Analyze message", type="primary"):
    if not sms_text.strip():
        st.warning("Please enter an SMS text message to inspect.")
    else:
        # Step A: NLP Classification & Heuristics
        pred_label, probs = predict_nlp(sms_text)
        meta = extract_meta_features(sms_text)
        detected_urls = extract_urls(sms_text)
        
        st.divider()
        col_nlp, col_meta = st.columns([1.2, 1])
        
        with col_nlp:
            st.subheader("NLP Classification Verdict")
            if pred_label == "smishing":
                st.error(f"⚠️ Flagged as **SMISHING / PHISHING** ({probs['smishing']*100:.1f}% confidence)")
            elif pred_label == "spam":
                st.warning(f"📢 Flagged as **MARKETING / SPAM** ({probs['spam']*100:.1f}% confidence)")
            else:
                st.success(f"✅ Flagged as **LEGITIMATE (HAM)** ({probs['ham']*100:.1f}% confidence)")
                
            st.write("**Model Probabilities:**")
            for c, p in probs.items():
                st.progress(p, text=f"{c.upper()}: {p*100:.2f}%")
                
        with col_meta:
            st.subheader("Lexical & Linguistic Indicators")
            st.metric("Detected Links", len(detected_urls))
            st.metric("Urgency / Pressure Keywords", meta["urgency_keyword_count"])
            st.metric("Uppercase Ratio (Shouting)", f"{meta['caps_ratio']*100:.1f}%")

        # Step B: URL Sandbox & Heuristics Detonation
        st.divider()
        st.subheader("2. URL Detonation & Sandbox Analysis")
        
        if not detected_urls:
            st.info("No URLs found in the message text. No sandbox detonation required.")
        else:
            for url in detected_urls:
                st.code(url, language=None)
                with st.spinner("Inspecting link…"):
                    result = inspect_link(url, allow_submission=remote_scan)
                for flag in result["flags"]:
                    st.warning(flag)
                scan = result["scan"]
                if scan["status"] == "success":
                    st.write("Sandbox verdict", scan["risk"])
                    st.text(f"Final destination: {scan['final_url']}")
                    st.write("Categories", scan["categories"])
                    snapshot = scan["snapshot"]
                    if "markup" in snapshot:
                        st.write("Landing-page evidence")
                        for finding in snapshot["findings"]:
                            st.text(finding)
                        if snapshot["findings"]:
                            st.caption("Sensitive fields can be used by both legitimate and phishing pages.")
                        else:
                            st.caption("No recognized password, one-time code, or payment card fields found.")
                        with st.expander("Captured page markup"):
                            st.code(snapshot["markup"], language="html")
                    else:
                        st.info(snapshot["message"])
                else:
                    st.info(scan["message"])
