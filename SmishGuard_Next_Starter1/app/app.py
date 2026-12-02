"""Conversation-aware SmishGuard interface.

Credentials stay in process/session memory. Only the service writes message history.
The demo uses synthetic pages; this interface never fetches target websites.
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st
from dotenv import load_dotenv

from smishguard_next import ROOT
from smishguard_next.service import create_service


load_dotenv(ROOT / ".env", override=False)
st.set_page_config(page_title="SmishGuard Next", page_icon="🛡️", layout="wide")
st.markdown("""
<style>
 .block-container {max-width:1200px;padding-top:2rem;}
 [data-testid="stMetric"] {background:var(--secondary-background-color);padding:1rem;border-radius:.7rem;}
 [data-testid="stCaptionContainer"] {line-height:1.5;}
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def get_service(db_path):
    return create_service(db_path=db_path)


db_path = os.getenv("SMISHGUARD_DB", str(ROOT / "data" / "messages.sqlite3"))
service = get_service(db_path)

MODES = {"Local baseline": "offline", "AI agent": "ai", "Synthetic demo": "demo"}
RISK_LABELS = {
    "high_risk": "High risk",
    "suspicious": "Suspicious",
    "no_strong_indicators": "No strong threat indicators",
    "insufficient_evidence": "Insufficient evidence",
}
CATEGORY_LABELS = {
    "personal": "Personal message",
    "account_notification": "Account notification",
    "promotion": "Promotion",
    "unknown": "Unknown category",
}


def load_kyc_example():
    """Widget callback runs before rerender, so loading always selects demo mode."""
    service.load_demo_history()
    st.session_state["analysis_mode"] = "Synthetic demo"
    st.session_state["sender"] = "DEMO-BANK"
    st.session_state["claimed_brand"] = "DemoBank"
    st.session_state["message"] = (
        "Your KYC is incomplete. Complete verification immediately at "
        "https://bank-verify.example.invalid/login"
    )
    st.session_state["relationship"] = "recognized"
    st.session_state["received_at"] = ""
    st.session_state["demo_ready"] = True
    st.session_state.pop("last_result", None)


def select_sender_relationship():
    sender_value = st.session_state.get("sender", "").strip()
    st.session_state["relationship"] = service.store.get_relationship(sender_value) if sender_value else "unknown"


def show_json(value):
    st.json(value, expanded=False)


def render_result(result):
    assessment = result.get("assessment", {})
    risk = assessment.get("risk", "insufficient_evidence")
    if result.get("synthetic"):
        st.warning("SYNTHETIC DEMO. The history and page evidence are examples, not a live website scan.")
    st.subheader("Assessment")
    st.caption(f"Saved result for {result.get('sender', 'this sender')} · {result.get('received_at', '')}")
    category_col, security_col = st.columns(2)
    category_col.metric("Message category", CATEGORY_LABELS.get(assessment.get("category"), "Unknown category"))
    security_col.metric("Security assessment", RISK_LABELS.get(risk, "Insufficient evidence"))
    if risk == "high_risk":
        st.error(assessment.get("recommended_action") or "Avoid using this link. Confirm the request independently.")
    elif risk in ("suspicious", "insufficient_evidence"):
        st.warning(assessment.get("recommended_action") or "Verify this request independently before acting.")
    else:
        st.info(assessment.get("recommended_action") or "This assessment is not a guarantee of safety.")
    for reason in assessment.get("reasons", []):
        st.markdown(f"- {reason}")

    history_tab, urls_tab, agent_tab = st.tabs(["Conversation context", "Links and page comparison", "Agent activity"])
    with history_tab:
        st.caption("Sender labels and older messages provide context. They do not authenticate the sender.")
        summary = result.get("history_summary", {})
        show_json(summary)
        with st.expander("Current message evidence"):
            show_json(result.get("text_analysis", {}))
        baseline = result.get("baseline") or result.get("text_analysis", {}).get("baseline")
        if baseline:
            with st.expander("Original NLP baseline"):
                st.caption("These are uncalibrated model scores, not probabilities that the message is safe.")
                show_json(baseline)
    with urls_tab:
        urls = result.get("urls", [])
        if not urls:
            st.info("No supported links were detected. A message can still be harmful without a link.")
        for item in urls:
            with st.expander(str(item.get("url") or item.get("normalized") or "Detected link"), expanded=True):
                st.write("Screening status:", item.get("status", "unknown"))
                st.write("URL finding:", item.get("risk", "unknown"))
                for flag in item.get("flags", []):
                    st.write(flag)
                show_json(item)
        comparisons = result.get("page_comparisons", [])
        st.markdown("**Comparison with verified reference pages**")
        st.caption("The included DemoBank reference is synthetic. Other banks need independently verified references; matching appearance does not establish safety.")
        if not comparisons:
            st.info("No page comparison is available for this analysis.")
        for comparison in comparisons:
            show_json(comparison)
    with agent_tab:
        agent = result.get("agent", {})
        status = agent.get("status", "not_requested")
        st.write("Agent status:", status)
        st.write("Final decision source:", result.get("decision_source", "local_baseline"))
        if status == "completed":
            st.caption("The AI assessment is checked against the local evidence policy before display.")
        elif result.get("mode") == "ai":
            st.warning("A completed AI assessment was not available. Any assessment shown is the local baseline and evidence policy.")
        else:
            st.caption("No hosted AI was used in this mode.")
        for limitation in agent.get("limitations", []):
            st.write(limitation)
        for index, step in enumerate(agent.get("trace", []), start=1):
            with st.expander(f"Action {index}"):
                show_json(step)
    limitations = assessment.get("limitations", [])
    if limitations:
        with st.expander("What could not be established", expanded=risk == "insufficient_evidence"):
            for limitation in limitations:
                st.write(limitation)
    st.download_button(
        "Download this assessment",
        json.dumps(result, indent=2, ensure_ascii=False, default=str),
        file_name="smishguard_assessment.json", mime="application/json", key="download_result",
    )


st.title("SmishGuard Next")
st.write("Understand the message, its conversation history, and the destination behind its links.")
st.caption("An unwanted promotion and a malicious request are different. We assess message category and security separately.")

with st.sidebar:
    st.header("Analysis settings")
    mode_label = st.radio("Analysis mode", list(MODES), key="analysis_mode")
    mode = MODES[mode_label]
    openai_key = None
    urlscan_key = None
    model = None
    ai_consent = False
    live_scan = False
    scan_consent = False
    if mode == "ai":
        st.caption("A hosted model directs the screening tools. It requires your own API access.")
        openai_key = st.text_input("OpenAI API key", type="password", key="openai_key",
                                   help="Optional if OPENAI_API_KEY is configured. This field is not saved to the message database.") or None
        model = st.text_input("AI model", value=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"), key="model")
        ai_consent = st.checkbox(
            "Share this message, up to 10 prior messages, and screening evidence with OpenAI for this analysis.", key="ai_consent"
        )
        st.caption("Messages may contain personal information. Review them before sharing. API usage may incur charges.")
        if not (openai_key or os.getenv("OPENAI_API_KEY")):
            st.info("OpenAI API key not configured. The hosted agent cannot run yet.")
    if mode != "demo":
        live_scan = st.checkbox("Request a live URL scan", key="live_scan")
        if live_scan:
            urlscan_key = st.text_input("urlscan.io API key", type="password", key="urlscan_key",
                                        help="Optional if URLSCAN_API_KEY is configured.") or None
            st.caption("Private visibility is required here. A private scan still shares the full URL with urlscan.io, including query tokens.")
            scan_consent = st.checkbox("Share the complete detected URLs with urlscan.io.", key="scan_consent")
    else:
        st.info("The demo makes no AI or website requests.")
    st.divider()
    st.markdown("**Your history**")
    st.caption("Messages are stored locally for conversation context. API keys are not stored in that history.")
    confirm_delete = st.checkbox("Delete all saved messages and relationships", key="confirm_delete")
    if st.button("Delete saved history", disabled=not confirm_delete, key="delete_history"):
        service.store.delete_all()
        st.session_state.pop("last_result", None)
        st.success("Saved history deleted.")

compose, history_panel = st.columns([1.45, 1], gap="large")
with compose:
    st.subheader("Screen a message")
    st.button("Load the KYC example", key="load_demo", on_click=load_kyc_example)
    if st.session_state.get("demo_ready"):
        st.caption("Synthetic example loaded. Analyze it to compare the supplied pages without external requests.")
    sender = st.text_input("Sender number, email, or sender code", key="sender", placeholder="For example: DEMO-BANK",
                           max_chars=200, on_change=select_sender_relationship)
    relationship = st.selectbox("Your relationship with this sender", ["unknown", "recognized", "subscribed"], key="relationship",
                                help="Your own context, not proof that this message came from that organization.")
    claimed_brand = st.text_input("Claimed organization (optional)", key="claimed_brand", placeholder="For example: DemoBank", max_chars=100)
    text = st.text_area("Message", height=165, max_chars=20000, key="message")
    with st.expander("Message timing"):
        received_at = st.text_input("Received at (optional ISO 8601 timestamp)", key="received_at",
                                    placeholder="2026-12-02T15:00:00Z")
        st.caption("Leave blank for now. Only earlier messages should contribute to this message's context.")
    if st.button("Analyze message", type="primary", key="analyze"):
        if not sender.strip():
            st.warning("Enter a sender so this message can be placed in its conversation.")
        elif not text.strip():
            st.warning("Enter a message first.")
        else:
            try:
                if mode == "demo":
                    service.load_demo_history()
                with st.spinner("Reviewing the message and available evidence..."):
                    result = service.analyze(
                        sender=sender.strip(), text=text, received_at=received_at.strip() or None,
                        claimed_brand=claimed_brand.strip() or None, mode=mode, relationship=relationship,
                        ai_consent=ai_consent, scan_consent=scan_consent, live_scan=live_scan,
                        visibility="private", openai_api_key=openai_key, urlscan_api_key=urlscan_key, model=model,
                    )
                st.session_state["last_result"] = result
            except ValueError as exc:
                st.error(str(exc))
            except Exception:
                st.error("The analysis could not finish. Check the application terminal for setup issues and retry.")

with history_panel:
    st.subheader("Message trail")
    messages = service.store.list_messages(limit=100)
    st.metric("Saved messages shown", len(messages))
    st.caption("Latest 100 messages. History is contextual evidence, not a trusted-sender list.")
    if not messages:
        st.info("No saved messages yet. Analyze a message or load the synthetic KYC example.")
    else:
        rows = []
        for message in messages:
            analysis = message.get("analysis") or {}
            if isinstance(analysis, str):
                try:
                    analysis = json.loads(analysis)
                except (ValueError, TypeError):
                    analysis = {}
            assessment = analysis.get("assessment", {}) if isinstance(analysis, dict) else {}
            rows.append({
                "Received": message.get("received_at", ""), "Sender": message.get("sender", ""),
                "Message": message.get("text", ""),
                "Category": assessment.get("category", message.get("category") or ""),
                "Assessment": assessment.get("risk", message.get("assessment") or ""),
            })
        st.dataframe(rows, hide_index=True, width="stretch")

if st.session_state.get("last_result"):
    st.divider()
    render_result(st.session_state["last_result"])
