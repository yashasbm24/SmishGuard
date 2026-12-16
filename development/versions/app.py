
import os
import json
import pandas as pd
import streamlit as st

from engine import analyze_sms


st.set_page_config(
    page_title="SmishGuard",
    page_icon="🛡️",
    layout="wide"
)

st.title("🛡️ SmishGuard")
st.caption("Intelligent SMS Threat Detection System")


# Sidebar configuration

with st.sidebar:

    st.header("Configuration")

    api_key = st.text_input(
        "urlscan.io API Key",
        type="password",
        value=os.getenv("URLSCAN_API_KEY", "")
    )

    st.info(
        "The API key is required for investigating URLs."
    )

    st.warning(
        "URLs are submitted to an external scanning service. "
        "Do not submit private or sensitive links."
    )

    st.divider()

    st.subheader("Detection Components")

    st.write("✅ NLP Message Analyzer")
    st.write("✅ URL Investigator")
    st.write("✅ Content Comparison")
    st.write("✅ Threat Assessment")


# Message input

message = st.text_area(
    "Enter SMS message",
    height=150,
    placeholder="Paste a message here..."
)

analyze_button = st.button(
    "Analyze Message",
    type="primary",
    use_container_width=True
)


# Execute backend

if analyze_button:

    if not message.strip():

        st.warning("Please enter a message.")

    else:

        try:

            with st.spinner("Investigating message..."):

                st.session_state["report"] = analyze_sms(
                    message,
                    api_key=api_key or None
                )

        except Exception as error:

            st.session_state.pop("report", None)

            st.error(f"Analysis failed: {error}")


# Display results

if "report" in st.session_state:

    report = st.session_state["report"]

    text = report["text_analysis"]
    urls = report["url_analysis"]
    threat = report["threat_assessment"]

    assessment = threat["assessment"]

    st.divider()

    st.subheader("Analyzed Message")
    st.text(report["message"])

    st.subheader("Final Threat Assessment")

    labels = {
        "high_risk": "HIGH RISK",
        "low_risk": "LOW RISK",
        "likely_spam": "LIKELY SPAM",
        "inconclusive": "INCONCLUSIVE"
    }

    label = labels.get(assessment, assessment)

    if assessment == "high_risk":
        st.error(label)

    elif assessment == "low_risk":
        st.success(label)

    else:
        st.warning(label)

    st.write(threat["reason"])

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "NLP Prediction",
        text["prediction"].upper()
    )

    c2.metric(
        "URLs Detected",
        urls["url_count"]
    )

    c3.metric(
        "Applied Policy",
        threat["policy"]
    )


    # NLP classification

    st.divider()

    st.subheader("1. Message Analysis")

    for label, probability in text["probabilities"].items():

        st.write(
            f"{label.upper()}: {probability:.2%}"
        )

        st.progress(float(probability))

    st.caption(
        "Model-estimated class probabilities, "
        "not verified threat probabilities."
    )


    # URL investigation

    st.divider()

    st.subheader("2. URL Investigation")

    if not urls["investigations"]:

        st.info("No URL candidates detected.")

    for item in urls["investigations"]:

        with st.expander(
            item["candidate"],
            expanded=True
        ):

            st.write("Status:", item["status"])

            st.markdown("**Website Information**")
            st.json(item.get("page", {}))

            st.markdown("**Network Information**")
            st.json(item.get("network", {}))

            st.markdown("**Security Evidence**")
            st.json(item.get("security", {}))

            if item.get("error"):

                st.markdown("**Investigation Error**")
                st.json(item["error"])


    # Website content comparison

    st.divider()

    st.subheader("3. Content Comparison")

    for item in urls["investigations"]:

        comparison = item.get("comparison", {})

        st.text(item["candidate"])

        if comparison.get("status") != "completed":

            st.warning("Content comparison unavailable.")
            continue

        st.metric(
            "Highest Similarity",
            f"{comparison['highest_similarity']:.4f}"
        )

        st.write(
            "Best matching content:",
            comparison.get("best_match", {}).get("text")
        )

        matches = comparison.get("top_matches", [])

        if matches:

            st.dataframe(
                pd.DataFrame(matches),
                use_container_width=True,
                hide_index=True
            )

    if not urls["investigations"]:

        st.info("No website content to compare.")


    # Full investigation report

    st.divider()

    with st.expander("4. Complete Investigation Report"):

        st.json(report)

    st.download_button(
        "Download JSON Report",
        data=json.dumps(
            report,
            indent=2,
            ensure_ascii=False
        ),
        file_name="smishguard_report.json",
        mime="application/json"
    )

    st.caption(
        "SmishGuard is an experimental academic prototype. "
        "Low risk does not guarantee that a message is safe."
    )
