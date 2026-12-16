# SmishGuard

SMS threat detection that sorts a text message into **ham** (legitimate), **spam** (unwanted promotion) or **smishing** (SMS phishing), and explains why.

Developed for AIT 626: Natural Language Processing at George Mason University, Team 5.

This is the V4 version: a two-stage text classifier combined with sender context, sender history, requested-action detection, optional live URL investigation and website comparison, all scored by explainable decision policies.

> Earlier versions (the original app, SmishGuard Next and the Next starter) are in this repository's history, at commit `3a8c6eb`.
>
> The V1–V3 development files, notebooks, datasets and the consolidated project report are in [`development/`](development/README.md) and [`docs/`](docs/SmishGuard_Consolidated_Report.md).

## Quick start

Python 3.14 was used during development.

```powershell
git clone https://github.com/yashasbm24/SmishGuard.git
cd SmishGuard
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app_v4.py
```

Open the address Streamlit prints (usually http://localhost:8501).

The first run downloads the `all-MiniLM-L6-v2` sentence model (about 90 MB) from Hugging Face. `requirements.txt` installs the CPU build of PyTorch; install a CUDA build of the same version if you want the GPU.

## How a message is analyzed

1. **Text model.** A two-stage classifier: stage 1 decides ham or not-ham, stage 2 decides spam or smishing. Features are word (1–2) and character (3–5) n-gram TF-IDF with balanced logistic regression.
2. **Requested actions and signals.** Pattern rules detect requests to share a one-time code, pay, log in, claim a prize or reply, plus urgency, a "new number" and family references. Safety notices such as "do not share this code" are not treated as requests.
3. **Sender context.** Whether you recognize the sender, expected the message, receive it repeatedly or often, and want such messages.
4. **Sender history.** Messages you verify for a sender are stored locally; a new message is compared with them, and an unfamiliar sensitive request adds risk.
5. **URL investigation (optional).** Links are submitted to urlscan.io; the verdict, HTTP status and rendered page content are retrieved. Pages that block automated browsers are detected and not compared.
6. **Website comparison.** The message is compared with the landing page using `all-MiniLM-L6-v2` embeddings, and the page is checked for login, payment or code requests the message did not mention.
7. **Decision policies.** Evidence is added up into three scores: legitimacy, spam and smishing. The first policy that applies decides:

| Policy | Condition | Result |
|---|---|---|
| P1 | urlscan.io reports a malicious link | Likely smishing |
| P2 | Asks for a one-time code, family "new number" money request, or the landing page asks for login, payment or codes the message never mentioned | Likely smishing |
| P3 | Smishing score ≥ 4 and above both the legitimacy and spam scores | Possible smishing (likely at ≥ 6) |
| P4 | Spam score ≥ 3, above the smishing score, and no login, payment or code request | Likely spam |
| P5 | Legitimacy score ≥ 4 and smishing score ≤ 2 | Likely ham (likely spam if the spam score is high) |
| P6 | A link could not be checked | Follows the text model (possible spam or smishing); inconclusive for ham |
| P7 | Nothing else applies | Follows the text model |

An independent security assessment (high risk / inconclusive / low risk) is reported separately from the message classification.

## Models

All three are trained on the same template-grouped split of the SMS dataset (4,638 training and 1,159 test messages, with no message template shared between them).

| Model | Description | Accuracy | Macro F1 | Spam recall | Smishing recall | Ham false alarms |
|---|---|---|---|---|---|---|
| **E (default)** | Two-stage SMS, links and email addresses replaced by placeholder words | 0.9827 | **0.9426** | 0.943 | 0.895 | 4 / 967 |
| B | Two-stage SMS | 0.9810 | 0.9351 | 0.920 | 0.886 | 3 / 967 |
| D | Two-stage SMS + 19 reviewed emails (experimental) | 0.9827 | 0.9419 | 0.920 | 0.905 | 3 / 967 |

Model E exists because Model B learned to treat how a link is written (`https`, `:`, `/`) as a sign of smishing, so modern brand promotions with links were labelled smishing. Full metrics, including two three-class models, are in [`hierarchical_models/model_comparison.csv`](hierarchical_models/model_comparison.csv).

Model B's feature extractor is also used for sender-history similarity, so its files are required even when Model E is selected.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe tests\evaluate_model_cases.py
```

- `tests/test_smishguard.py`: 63 automated tests covering link masking, URL extraction, action detection, every decision policy (with the text model and urlscan.io replaced by controlled fakes), sender history, real website matching against a saved page, Models D and E, bad and unusual inputs, and the Streamlit screens. No network requests are made, and the real sender history file is never touched.
- `tests/evaluate_model_cases.py`: scores Models B, D and E and the full pipeline on 66 hand-written messages by category (personal, shared links, transactional, promotions, several scam types and edge cases), and writes `tests/model_case_results.csv`.

## Known limitations

- Legitimate messages that contain links are frequently flagged: the training data has only 13 legitimate messages with links.
- Modern automated texts (sign-in codes, receipts, appointment reminders) and newer scam types (job offers, "wrong number" crypto scams) are under-represented in the training data.
- The text model cannot tell a real brand domain from a look-alike, because links are masked; only a live URL investigation can.
- Website comparison is a weak signal for promotions, whose landing pages rarely repeat the text message.
- The 66 evaluation messages were written by the developers and are not an independent benchmark.

## Privacy and security

- URLs are sent to urlscan.io only when live URL investigation is switched on; do not submit private or personalized links.
- Sender history is stored locally in `~/SmishGuard_private/sender_history.json`, outside the project folder.
- Only load model files you trust: `.joblib` files can execute code when loaded.

SmishGuard is an experimental academic prototype. A low-risk result does not guarantee that a message is safe.

## Dataset

SMS Phishing Dataset for Machine Learning and Pattern Recognition (Mishra and Soni), https://data.mendeley.com/datasets/f45bkkt8pr/1, cleaned to 5,797 messages (4,834 ham, 435 spam, 528 smishing).
