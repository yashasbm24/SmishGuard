
import streamlit as st

from engine_v3 import analyze_sms

from behavior_analyzer import (
    add_to_history,
    get_sender_history,
    clear_sender_history
)


st.set_page_config(
    page_title="SmishGuard V3",
    page_icon="🛡️",
    layout="wide"
)

st.title("🛡️ SmishGuard")
st.caption(
    "Context-aware SMS threat detection and URL investigation"
)


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.header("Configuration")

    model_version = st.selectbox(
        "Classification model",
        ["B", "D"],
        format_func=lambda x: {
            "B": "Model B: Hierarchical SMS",
            "D": "Model D: SMS + Email (Experimental)"
        }[x]
    )

    st.divider()

    scan_urls = st.checkbox(
        "Enable live URL investigation",
        value=False
    )

    api_key = st.text_input(
        "urlscan.io API key",
        type="password",
        disabled=not scan_urls
    )

    if scan_urls:
        st.warning(
            "URLs will be sent to an external sandbox. "
            "Do not submit confidential or personalized links."
        )

    st.divider()

    st.subheader("System components")

    st.markdown("""
    - Hierarchical NLP
    - Requested-action detection
    - Contextual assessment
    - Sender behavioral analysis
    - URL investigation
    - Website action comparison
    """)


# ==========================================
# MESSAGE INPUT
# ==========================================

st.header("Message analysis")

message = st.text_area(
    "Enter the SMS message",
    height=150
)

col1, col2, col3 = st.columns(3)

with col1:

    sender_id = st.text_input(
        "Sender identifier",
        placeholder="e.g. MyBank"
    )

with col2:

    sender = st.selectbox(
        "Do you recognize the sender?",
        ["unsure", "known", "unknown"]
    )

with col3:

    expected = st.selectbox(
        "Were you expecting this message?",
        ["unsure", "yes", "no"]
    )


# ==========================================
# ANALYZE MESSAGE
# ==========================================


st.subheader("Communication preferences")

c1, c2 = st.columns(2)

with c1:

    repeating_message = st.checkbox(
        "I receive similar or repeating messages"
    )

with c2:

    frequent_sender = st.checkbox(
        "I frequently receive messages from this sender"
    )

wanted_message = st.radio(
    "Do you want to receive these messages?",
    ["unsure", "yes", "no"],
    horizontal=True
)

if st.button(
    "Analyze message",
    type="primary",
    use_container_width=True
):

    st.session_state.pop("report", None)
    st.session_state.pop("analyzed_sender", None)

    if not message.strip():

        st.error("Please enter a message.")

    elif scan_urls and not api_key.strip():

        st.error("Please enter your urlscan.io API key.")

    else:

        try:

            with st.spinner("Analyzing message..."):

                report = analyze_sms(
                    message=message,
                    sender_id=sender_id,
                    sender=sender,
                    expected=expected,
                    model_version=model_version,
                    api_key=api_key or None,
                    scan_urls=scan_urls,
                    repeating_message=repeating_message,
                    frequent_sender=frequent_sender,
                    wanted_message=wanted_message
                )

                st.session_state["report"] = report
                st.session_state["analyzed_sender"] = (
                    sender_id.strip()
                )

        except Exception as error:

            st.error(
                f"Analysis failed: {type(error).__name__}"
            )


# ==========================================
# DISPLAY REPORT
# ==========================================

if "report" in st.session_state:

    report = st.session_state["report"]

    threat = report["threat_assessment"]
    nlp = report["text_analysis"]
    context = report["context_analysis"]
    behavior = report["behavior_analysis"]

    risk = threat["final_risk"]

    st.divider()
    st.header("Analysis results")

    st.text(report["message"])

    risk_labels = {
        "high_risk": "HIGH RISK",
        "low_risk": "LOW RISK",
        "likely_spam": "LIKELY SPAM",
        "inconclusive": "INCONCLUSIVE"
    }

    risk_label = risk_labels.get(risk, risk)

    if risk == "high_risk":

        st.error(risk_label)

    elif risk == "low_risk":

        st.success(risk_label)

    elif risk == "likely_spam":

        st.warning(risk_label)

    else:

        st.warning(
            "INCONCLUSIVE: Unable to establish safety"
        )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "NLP prediction",
        nlp["final_prediction"].upper()
    )

    c2.metric(
        "URL verdict",
        threat["url_verdict"].replace("_", " ").title()
    )

    c3.metric(
        "Reviewed sender messages",
        behavior["verified_count"]
    )

    st.caption(
        "Low risk and no threat detected do not guarantee safety."
    )


    classification = report["classification_analysis"]

    st.subheader("Final message classification")

    final_label = classification[
        "final_classification"
    ].replace("_", " ").title()

    if final_label == "Likely Ham":

        st.success(final_label)

    elif final_label == "Likely Spam":

        st.warning(final_label)

    else:

        st.info(final_label)

    a, b = st.columns(2)

    a.metric(
        "Legitimacy score",
        classification["legitimacy_score"]
    )

    b.metric(
        "Spam score",
        classification["spam_score"]
    )

    st.caption(
        "Experimental evidence scores, not probabilities."
    )

    st.subheader("Supporting evidence")

    for evidence in threat["evidence"]:

        st.text("• " + str(evidence))


    # ======================================
    # DETAILED RESULTS
    # ======================================

    tabs = st.tabs([
        "NLP",
        "Context",
        "Behavior",
        "URL investigation",
        "Website comparison",
        "Full report"
    ])


    with tabs[0]:

        st.subheader("Hierarchical classification")

        st.write(
            "Model:", nlp["model_version"]
        )

        st.write(
            "Stage 1:", nlp["stage1_prediction"]
        )

        st.bar_chart(nlp["stage1_scores"])

        if nlp["stage2_prediction"] is not None:

            st.write(
                "Stage 2:", nlp["stage2_prediction"]
            )

            st.bar_chart(nlp["stage2_scores"])

        else:

            st.info(
                "Stage 2 skipped because Stage 1 predicted Ham."
            )

        st.caption(
            "Model scores are not calibrated threat probabilities."
        )


    with tabs[1]:

        st.subheader("Contextual analysis")

        st.json(context)


    with tabs[2]:

        st.subheader("Sender behavioral analysis")

        st.json(behavior)

        st.caption(
            "Similarity is based on TF-IDF cosine similarity. "
            "Sender familiarity does not authenticate a sender."
        )


    with tabs[3]:

        st.subheader("Independent URL investigation")

        investigations = report["url_analysis"]["investigations"]

        if not investigations:

            st.info("No completed URL investigations available.")

            st.json(
                report["url_analysis"]["url_candidates"]
            )

        for i, investigation in enumerate(investigations):

            with st.expander(
                f"URL {i + 1}: Investigation details"
            ):

                st.text(str(investigation.get("candidate")))

                st.write(
                    "Status:", investigation.get("status")
                )

                st.json(investigation.get("page"))
                st.json(investigation.get("security"))
                st.json(investigation.get("network"))

                if investigation.get("error"):

                    st.json(investigation["error"])

                st.subheader("Extracted website content")

                st.json(investigation.get("content"))


    with tabs[4]:

        st.subheader("Message and website comparison")

        st.json(report["website_comparison"])

        for investigation in report["url_analysis"]["investigations"]:

            st.text(str(investigation.get("candidate")))

            st.json(investigation.get("comparison"))



    with st.expander(
        "Transformer semantic comparison",
        expanded=True
    ):

        semantic_reports = report.get(
            "semantic_comparison", []
        )

        if not semantic_reports:

            st.info(
                "No website content available for comparison."
            )

        for semantic in semantic_reports:

            st.text(
                str(semantic.get("candidate", ""))
            )

            if semantic["status"] == "completed":

                a, b, c = st.columns(3)

                a.metric(
                    "Mean similarity",
                    round(
                        semantic["mean_similarity"], 4
                    )
                )

                b.metric(
                    "Maximum similarity",
                    semantic["maximum_similarity"]
                )

                c.metric(
                    "Strong matches",
                    semantic["strong_matches"]
                )

                st.dataframe(
                    semantic["matches"],
                    use_container_width=True
                )

            else:

                st.warning(
                    "Semantic comparison unavailable."
                )

    with tabs[5]:

        st.json(report)


    # ======================================
    # SAVE REVIEWED HISTORY
    # ======================================

    st.divider()
    st.subheader("Sender history")

    analyzed_sender = st.session_state.get(
        "analyzed_sender", ""
    )

    if analyzed_sender:

        st.text("Sender: " + analyzed_sender)

        history = get_sender_history(analyzed_sender)

        st.write(
            "Stored messages:", len(history)
        )

        st.caption(
            "Only save messages you have independently "
            "verified as legitimate. Remove private details first."
        )

        reviewed_text = st.text_area(
            "Redacted message to store",
            value=report["message"],
            key="reviewed_text"
        )

        verified = st.checkbox(
            "I independently verified this message as legitimate "
            "and removed confidential information."
        )

        if st.button(
            "Save reviewed message",
            disabled=(
                not verified
                or not reviewed_text.strip()
                or risk == "high_risk"
                or threat["url_verdict"] == "malicious"
            )
        ):

            existing_texts = {
                record["text"]
                for record in get_sender_history(analyzed_sender)
            }

            if reviewed_text.strip() in existing_texts:

                st.warning("This message is already stored.")

            else:

                add_to_history(
                    analyzed_sender,
                    reviewed_text.strip(),
                    nlp["final_prediction"],
                    verified=True
                )

                st.success("Reviewed message saved.")

        with st.expander("View stored history"):

            st.json(
                get_sender_history(analyzed_sender)
            )

        confirm_delete = st.checkbox(
            "Confirm deletion of this sender's history"
        )

        if st.button(
            "Clear sender history",
            disabled=not confirm_delete
        ):

            clear_sender_history(analyzed_sender)

            st.success("Sender history cleared.")

    else:

        st.info(
            "Provide a sender identifier to use persistent history."
        )
