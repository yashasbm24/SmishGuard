# SmishGuard: complete project README and agent handoff

**Snapshot date:** December 2, 2026  
**Current application:** SmishGuard Next 0.3.0  
**Course:** GMU AIT 626, Natural Language Processing  
**Team:** Team 5, Yashas Belimogga Manjunath and Dwight  
**Repository:** https://github.com/yashasbm24/SmishGuard

This document explains the project, how to run it, what each component actually does, the evidence collected so far, and the work still required. It is intended for a new AI coding/review agent as well as a human reviewer. Read the limitations before interpreting any result.

## 1. Start here if you are another agent

The user's central concern is that impressive aggregate classification accuracy can hide weak scam detection, particularly when classes are unequal and related templates cross a random train/test split. Extra interface features do not resolve this concern.

The user wants locally trained models that belong to this project. Current learned text inference uses the existing custom weighted Naive Bayes JSON model. Hosted LLM inference is disabled in version 0.3.0. Preserve that preference unless the user explicitly changes it.

The original product goal is to distinguish legitimate messages and unwanted promotions from malicious requests by combining message content with available conversation history and URL/page evidence. A familiar sender, repeated messages, a recognizable brand, or a clean URL reputation result cannot independently establish safety.

Important boundaries for your review:

- The application is a functional single-user development prototype. Production readiness has not been established.
- The current contextual workflow is programmed orchestration, not a trained autonomous language agent.
- The foundation model's weights did not change when we added local explanations or prepared the latest presentation.
- AI helped generate implementation code and synthetic test cases. AI assistance does not mean hosted AI performs runtime classification.
- A synthetic scenario passing its programmed expectations is a software behavior check, not real-world detection accuracy.
- Neither a new training strategy that resolves class imbalance nor a verified campaign-grouped benchmark has been completed.
- Class prediction, rule-based purpose category, and final security assessment are different outputs. Do not merge their scores or denominators.
- Do not silently turn uncertainty into a safe verdict.
- Explain substantial changes and their evidence. Do not invent individual team contribution assignments.

If you only receive this README, you can understand and review the design, but you still need the actual source, model, data and fixtures to execute or modify it. Prefer the current local project folder or verified current bundle over assuming GitHub has the latest code.

## 2. Why the project exists

A message about a bank can be a routine notification, a marketing offer, or an impersonation attempt. Spam describes unwanted messaging, while smishing concerns deceptive or malicious intent. These categories are related but are not interchangeable.

The user proposed two additional evidence sources:

1. **Message trails:** earlier messages from the same claimed source can reveal changes in language, requested action, or linked domains. A trail does not authenticate the sender or prove the user subscribed.
2. **Destination inspection:** a message about KYC or account access can point to a phishing page, an unrelated legitimate service, or an unavailable destination. Inspect the URL and, where evidence exists, compare the captured page against an independently curated reference.

The user also wanted comparison of an official login page's scripts with the linked page. The current implementation addresses a limited static part of this idea. It does not execute JavaScript or establish complete credential data flow.

The project therefore reports the classifier's prediction separately from the final risk assessment and the evidence that produced it.

## 3. Versions, folders and source of truth

On the current Windows computer, the workspace is:

`C:\Users\yasha\Documents\NLP-626`

| Location relative to workspace | Purpose |
| --- | --- |
| `smishguard-next/` | Current canonical application, version 0.3.0, local model inference |
| `smishguard-previous/smishguard-next/` | Previous version 0.2.1 for comparison; has Local baseline, AI agent and Synthetic demo UI modes |
| `app/`, `src/`, `sandbox/`, `models/`, `data/` | Older project foundation and workspace assets; do not assume these are the current app |
| `submission/SmishGuard_Team5/` | Earlier working-system submission, preserved separately |
| `submission/AIT626_Team5_sys.zip` | Earlier submission ZIP, not automatically updated by newer work |
| `SmishGuard_Next_Starter/smishguard-next/` | Older extracted starter copy; do not mistake it for the canonical app |
| `SmishGuard_Next_Starter.zip` | Locally prepared current starter bundle at the last packaging step; inspect contents before submission |
| `outputs/feedback_review/checkout/` | Actual Git checkout prepared for publishing the changes |
| `outputs/presentation_refresh/` | Fresh 30-case diagnostic evidence, comparison scripts and revised presentation |

The workspace root itself is not the Git checkout. The current canonical app is a working copy outside the publishing checkout. Before publishing changes, compare it with `outputs/feedback_review/checkout/smishguard-next/`.

### Git publication status

At the time this handoff was written, the publishing checkout's HEAD was:

`0e80c8df9adcd0f80fe1efe1f2d2e7c48adca888`  
`Use only locally trained NLP with transparent feature explanations`

Its preceding local commit was:

`419ee20915326b4e63fc1a2c08b2ec35553bbaae`  
`Fix message screening regressions and portable training setup`

No successful push of these commits was observed. The GitHub integration rejected a write with `Resource not accessible by integration`; local Git credential handling also failed in the managed environment. A browser sign-in handoff was requested, but completion was not confirmed. Do not claim publication succeeded.

To inspect the real checkout:

```powershell
git -C C:\Users\yasha\Documents\NLP-626\outputs\feedback_review\checkout status --short
git -C C:\Users\yasha\Documents\NLP-626\outputs\feedback_review\checkout log -2 --oneline
git -C C:\Users\yasha\Documents\NLP-626\outputs\feedback_review\checkout remote -v
```

Publication is a separate action. Review the working tree, user authorization and authentication before pushing. Never force-push to resolve an authentication problem.

This handoff document is a new documentation addition. Existing ZIPs and `SHA256SUMS.json` do not automatically incorporate it.

## 4. Run the current application on this computer

Use the existing working parent `venv`. The similarly named parent `.venv` is a different environment and may lack the required packages.

```powershell
cd C:\Users\yasha\Documents\NLP-626\smishguard-next
..\venv\Scripts\python.exe -m streamlit run app/app.py --server.address 127.0.0.1 --server.port 8503 --browser.gatherUsageStats false
```

Open http://127.0.0.1:8503 . Stop the server with Ctrl+C in its terminal.

Choose **Local NLP model**. Leave **Request a live URL scan** unchecked for offline operation. No hosted model key or model download is required.

Port 8502 was already occupied during earlier testing. If your selected port is occupied, use another free port and open the matching address. Do not terminate an unrelated process just to free a port. The included `run.ps1` still defaults to 8502, so the explicit 8503 command is preferable on this machine.

### Run the previous version for comparison

```powershell
cd C:\Users\yasha\Documents\NLP-626\smishguard-previous\smishguard-next
..\..\venv\Scripts\python.exe -m streamlit run app/app.py --server.address 127.0.0.1 --server.port 8504 --browser.gatherUsageStats false
```

Open http://127.0.0.1:8504 . In that UI, choose **Local baseline** to compare local processing. Its **AI agent** option belongs to the old version, not the current local-only architecture. Live hosted-agent behavior was not independently verified. Both versions use the same preserved trained foundation model.

## 5. Standalone installation on another computer

The current `smishguard-next` folder includes source, runtime JSON model, curated training CSV, demo fixtures and tests. It does not need the parent workspace to run. Use Python 3.11 or newer. The recorded working Windows environment used Python 3.14.7; this is an observed environment, not a promise that every fresh platform install was tested.

### Windows PowerShell

```powershell
cd C:\path\to\smishguard-next
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app/app.py --server.address 127.0.0.1 --server.port 8503 --browser.gatherUsageStats false
```

### macOS or Linux

```bash
cd /path/to/smishguard-next
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app/app.py --server.address 127.0.0.1 --server.port 8503 --browser.gatherUsageStats false
```

These commands avoid shell activation. Installing packages normally needs internet access. macOS/Linux instructions are portable setup guidance, not evidence of a fresh-machine verification in this session.

### Runtime packages recorded in this snapshot

| Package | Pinned version | Use |
| --- | --- | --- |
| Streamlit | 1.66.1 | Local browser interface |
| requests | 2.34.2 | Optional provider HTTP requests |
| beautifulsoup4 | 4.15.0 | Static HTML parsing |
| tldextract | 5.4.0 | Registered-domain/public-suffix handling |
| python-dotenv | 1.2.4 | Local environment configuration |
| scikit-learn | 1.9.1 | Optional retraining and comparator experiments |

Runtime inference does not require scikit-learn. Install runtime requirements first, then `requirements-train.txt` when training is needed. The optional training file currently lists scikit-learn rather than including all runtime dependencies.

## 6. Project file map

All paths in this section are relative to the current `smishguard-next` folder.

| File or directory | Responsibility |
| --- | --- |
| `app/app.py` | Streamlit inputs, modes, results, walkthrough, history controls and download |
| `smishguard_next/service.py` | Main orchestration, previous-history snapshot, evidence assembly and saving results |
| `smishguard_next/local_nlp.py` | Local model loading/cache, programmed message signals and purpose category |
| `smishguard_next/policy.py` | Final evidence-based risk decision and recommended action |
| `smishguard_next/history.py` | SQLite storage, sender normalization, timestamps and relationships |
| `smishguard_next/screening.py` | URL extraction, static screening, bounded urlscan requests and synthetic scans |
| `smishguard_next/references.py` | Curated brand registry, domain validation and available page comparisons |
| `smishguard_next/cli.py` | Command-line interface for the current workflow |
| `smishguard_next/ai_agent.py` | Disabled compatibility adapter in 0.3.0 |
| `foundation/preprocessing.py` | Shared training/inference normalization and n-gram extraction |
| `foundation/classifier.py` | Custom model fitting, scoring and exact feature explanation |
| `foundation/train.py` | Data audit, original split reproduction, training and comparator evaluation |
| `foundation/url_tools.py` | Static hostname/brand heuristics inherited from the project foundation |
| `foundation/landing.py` | Static HTML/page features |
| `foundation/scanner.py`, `foundation/service.py`, `foundation/cli.py` | Inherited foundation components; trace current callers before assuming they define the new runtime |
| `models/text_classifier.json` | Current trained runtime model |
| `data/processed/sms_cleaned.csv` | Bundled curated training input |
| `data/messages.sqlite3` | Default local message history; private runtime data |
| `fixtures/references.json` | Independently curated domain metadata and synthetic DemoBank reference |
| `fixtures/reference_bank.html`, `fixtures/suspicious_bank.html` | Synthetic paired login-page fixtures |
| `fixtures/demo_landing.html`, `fixtures/demo_report.json` | Additional synthetic captured-page/provider fixtures |
| `fixtures/scenarios.json` | Existing hand-authored development scenarios |
| `scripts/evaluate_scenarios.py` | Offline scenario evaluator with network access forbidden |
| `scripts/capture_reference.py` | Optional consented capture of a configured public reference URL |
| `tests/` | Unit, policy, extraction, storage, model, reference and UI checks |
| `reports/` | Saved verification, synthetic results, feedback regressions and demonstration evidence |
| `PROVENANCE.md` | Model/data origin, reproduction details and limits |
| `LOCAL_MODEL_GUIDE.md` | Short local launch and model selection guide |
| `README.md`, `README.txt` | Original current-version operating documentation |
| `.env.example` | Configuration template without credentials |
| `SHA256SUMS.json` | Previously generated package manifest, not an automatically maintained index |

Some inherited comments/docstrings still mention a hosted agent or replaceable AI reasoning. They are historical wording. Read the active service, mode validation and tests before inferring that hosted inference runs.

## 7. End-to-end execution

For a current-version analysis, the caller supplies a sender, text, optional received timestamp, optional claimed brand, mode and optional relationship/scan settings.

1. Validate sender/text bounds and mode. Only `offline` and `demo` are accepted by the current service. Normalize the received time to UTC. Inputs require 1–200 sender characters and 1–20,000 message characters.
2. Infer a claimed organization only when one recognized registry brand appears unambiguously, unless the caller explicitly supplies a claimed brand. This is a claim, not authenticated identity.
3. Read up to 30 messages from that sender strictly earlier than the current received time. Snapshot context before saving the current message.
4. Apply the explicit relationship preference if supplied. Summarize earlier domains, current domains and new domains.
5. Run the local classifier and programmed message analysis. Keep their outputs separate.
6. Extract and inspect URLs. Use local-only static checks, synthetic fixtures, or optional remote URL evidence according to mode/settings.
7. Compare captured destination HTML against an available curated reference, where configured. Report missing evidence rather than pretending a comparison occurred.
8. Run the final local risk policy over assembled evidence.
9. Attach provenance/limitations, save the message and analysis locally, and return the result.

The service caches URL screening within a single analysis so comparison does not cause duplicate provider submissions. The controller trace contains programmed steps such as `inspect_message`, `review_history`, `screen_urls`, and `compare_reference_page`.

### The three different decisions

| Output | Values | Who produces it |
| --- | --- | --- |
| Learned text label | `ham`, `spam`, `smishing`; `unavailable` on model loading failure | Trained JSON classifier |
| Message purpose category | `personal`, `account_notification`, `promotion`, `unknown` | Programmed lexical rules |
| Security assessment | `high_risk`, `suspicious`, `no_strong_indicators`, `insufficient_evidence` | Programmed evidence policy |

A category such as `account_notification` says what the message appears to concern. It does not say the message is legitimate. A model prediction of ham also does not authenticate its URL.

## 8. What the local model actually learns

The model is a project-specific hybrid weighted Naive Bayes implementation, not a hosted LLM, downloaded transformer, or standard scikit-learn TF-IDF pipeline.

### Shared preprocessing

- Replace explicit HTTP(S) and `www` links with a URL placeholder.
- Replace 10–12 digit phone-number patterns with a phone placeholder.
- Remove punctuation outside the retained word/placeholder characters.
- Lowercase and normalize whitespace.
- Extract unigrams and adjacent bigrams. Bigrams are represented internally with an underscore.

The separate evidence analyzer also uses Unicode normalization and regex signals. Do not confuse that analysis with the exact normalization contract of the trained classifier.

### Fitting

Fit vocabulary and IDF on the training partition only. Keep features with document frequency at least two. For each feature occurrence, accumulate `(1 + log(count)) * IDF` into its class weight. Learn class priors from observed training class frequencies. Additive smoothing uses `alpha = 1.0`.

This is feature weighting. It is not evidence that class balancing, class weighting, or minority-class oversampling has been implemented.

### Inference

For class `c`, score the message using:

```text
log prior(c)
+ sum over recognized features of:
  feature_count * log((class_feature_weight + alpha)
                      / (class_total_weight + alpha * vocabulary_size))
```

Select the class with the largest score. The displayed normalized model scores use exponentiation and normalization of class scores. They are uncalibrated and must not be presented as safety probabilities.

Inference uses raw feature counts against the learned smoothed likelihoods. It does not apply a standard TF-IDF transform to the message at inference time.

### Feature explanations

The walkthrough compares the predicted class with its runner-up. Each feature contribution is:

```text
count(feature) * [log P(feature | winner) - log P(feature | runner-up)]
```

The class-prior margin plus the sum of all feature contributions reconstructs the score gap. The UI shows a bounded selection of tokens/features and the strongest contributions. This explains scoring arithmetic rather than causation or calibrated confidence.

### Preserved model identity

The runtime model SHA-256 is:

`80973013f1c6d35aa447564925ba2944a363ed2402e87409444b84fad6a22db6`

The bundled curated CSV SHA-256 is:

`d524f52f3d2b9db021dcca29163f620af9b4302eab8ec48ca1a0ccd9d17e912b`

The current reproduction experiment rebuilt a byte-identical model after the explanation refactor. Do not describe the new UI/controller as a newly trained stronger model.

## 9. Dataset audit and the unresolved evaluation problem

The attributed source is Munoz and Islam (2025), *A Balanced Dataset for Spam and Smishing Detection using Large Language Models (LLMs)*, Mendeley Data v1, DOI `10.17632/vmg875v4xs.1`, CC BY 4.0. Its published source describes 10,191 messages, equal class sizes, and generated content.

The bundled curated input is a different project artifact with the following observed counts:

| Class | Curated input rows | After exact normalization deduplication |
| --- | ---: | ---: |
| Ham | 3,393 | 3,389 |
| Spam | 1,652 | 1,652 |
| Smishing | 2,331 | 2,242 |
| Total | 7,376 | 7,283 |

The current audit collapses 93 same-label duplicates and finds no conflicting normalized groups at this stage. This does not prove earlier source labels were correct or that historical curation preserved all classes appropriately. The full earlier raw-to-curated transformation history is not established.

The inherited experiment uses one random stratified split, seed 42, with 5,826 training and 1,457 held-out messages. It controls exact normalized duplicates but may allow near-duplicate campaign templates across the split. The original high random-split aggregate results are historical text-only measurements. They do not measure the new history/URL workflow or establish generalization to unfamiliar scam campaigns.

Read `PROVENANCE.md`, and reproduce the original evaluation if needed. Do not promote its aggregate accuracy as the project's primary reliability claim.

A teammate informally reported lower results after grouping similar messages. The exact grouping method, split manifest and evaluation artifact were not supplied and independently reproduced here. Do not present that informal range as a verified result.

The fresh balanced diagnostic set described below is a test fixture. Its equal class counts do not balance the original training data.

## 10. Message history and relationships

SQLite stores `messages` and `relationships`. The message table includes text, original and normalized sender keys, received time, claimed brand, purpose category, risk, saved analysis JSON and creation time. An index supports sender/time retrieval.

Sender normalization preserves distinctions conservatively. Phone-like sender strings retain their country-prefix marker while formatting characters are removed. For email-like keys, the domain is lowercased while the local part is retained. A grouping key is not identity verification.

History uses only messages strictly before the current message's received time, avoiding future-context leakage. The service uses the most recent 30 prior messages. Dates supplied by users must include a timezone.

Relationships are explicit preferences: `unknown`, `recognized`, or `subscribed`. The system does not infer subscription from repetition. A recognized/subscribed sender can still produce a suspicious message.

An account-related message that introduces a domain absent from available prior messages produces a warning signal. Sparse or absent history limits what this branch can establish.

The local SQLite database stores plaintext private messages. This version has no authentication, user/tenant separation, or production retention policy. API keys are excluded from saved assessment evidence. Do not include local message databases or credential files in uploads, test bundles or commits.

## 11. URL extraction, provider evidence and page comparison

### Extraction and static screening

Supported forms include explicit HTTP(S), `www`, some bare domains, and supported obfuscations such as `hxxps` and `[.]`. The extractor handles zero-width/directional markers and retains extraction limitations. Bare-domain detection uses an offline public-suffix check rather than treating arbitrary dotted prose as a URL.

The earlier teammate feedback identified false links such as `Mr.Smith` and `sure.thanks`. Regression fixes exclude these examples. Email text is not meant to become a website URL.

Static brand checks operate on hostname labels or hyphen-separated tokens rather than arbitrary substrings. For example, `purchase-orders.com` should not imply Chase, and `pineapple.com` should not imply Apple. Brand tokens in attacker-controlled subdomains remain potential impersonation evidence.

Static checks do not visit the destination. A suspicious TLD or lexical resemblance is a hint rather than proof of fraud. In particular, `.io` is not categorically malicious.

The extractor screens at most five links and explicitly flags overflow. At most three remote scans run per analysis, sharing a bounded scan budget of approximately 45 seconds. Provider responses/DOM captures have a two-MiB limit. Errors, pending scans, rejected visibility and quota failures preserve unknown status.

### Optional urlscan integration

Current service requests go to the configured urlscan.io API, not directly to the suspicious target. The provider may navigate the destination as part of its scan. The app locally retrieves report and available DOM evidence, validates scan identifiers and does not follow HTTP redirects from provider endpoints.

The UI requests private visibility and explicit consent to share complete URLs. Private scan availability depends on the user's provider account. It does not silently downgrade to public/unlisted visibility. The CLI separately supports an explicit `unlisted` option; that is not the UI default.

A live scan can still run while the text model remains local. Fully offline operation requires leaving the scan setting off.

**No known URL threat detected does not mean the message is legitimate.** It also does not establish that a banking request belongs on that destination. Provider reputation and message context are different evidence sources.

### Where to find a report

Under **Links and page comparison**, expand the URL item and its JSON details. Once a submission has been accepted, look for `scan.report_url`. A pending scan can already have a report URL. A no-link message creates no URL submission, regardless of whether the scan checkbox is selected.

If no report is available, inspect status for missing consent/key, private-scan access, quota, pending or network failure. Do not manufacture a report URL or label a skipped scan safe.

### Curated references

The registry currently includes synthetic DemoBank and independently checked domain metadata for PayPal, Chase and Bank of America. The real references are not exhaustive lists of authorized third-party authentication providers. Their recorded check date is December 2, 2026, and the implementation expires domain verification after its configured age, currently 90 days.

Only DemoBank initially has paired HTML snapshots. Domain metadata for a real bank is not equivalent to possessing an official-page snapshot.

### Static page comparison

When both HTML inputs are available, the current comparator examines:

- Text-token overlap and HTML tag-count similarity.
- Sensitive fields, including password, OTP or card-related inputs.
- Form actions and whether destinations are outside curated domains.
- Literal JavaScript fetch, sendBeacon or XHR destinations detectable statically.
- Added or removed external script URLs.
- Whitespace-normalized inline-script fingerprints.

It does not execute scripts, fetch and compare external script bodies, run a screenshot recognition model, prove complete credential flow, or guarantee that either capture is complete. Similar appearance does not establish legitimacy. Legitimate page releases, devices and regions can produce different markup.

## 12. Risk policy: how evidence changes the result

High-severity evidence produces `high_risk`. Medium-severity evidence produces `suspicious`. Without those signals, unavailable/insufficient evidence can produce `insufficient_evidence`; otherwise the result is `no_strong_indicators`.

Examples of current programmed signals include:

- Explicit requests to disclose a password, PIN, verification code or card information.
- Supported family-member/new-number impersonation openers.
- Toll payment demands accompanied by a link, including the previously missed `.io` example.
- Gift-card, cryptocurrency or wire-payment requests.
- Certain guaranteed-return claims.
- Obfuscated links and impersonation/domain findings.
- Provider malicious verdicts or available page-comparison evidence.

Protective wording such as “Never share your verification code” is handled separately from a request to disclose it. Urgency by itself is informational rather than sufficient proof of a scam.

The inherited classifier overflags some legitimate account notices. In the current policy, a smishing prediction can corroborate independent warning evidence but does not create a warning on its own. This choice avoids some false alarms but also contributes to misses and uncertain outcomes. A future agent should assess this tradeoff using a predefined evaluation protocol rather than simply turning every model prediction into a confirmed scam.

`no_strong_indicators` is not a promise of safety. `insufficient_evidence` is an unresolved result. The labels and explanations should retain those meanings.

## 13. Modes and synthetic demonstration

| Current UI mode | Text model | History / URL evidence | Network behavior |
| --- | --- | --- | --- |
| Local NLP model | Project's local JSON classifier | Real entered/saved messages, static checks and available reference evidence | Offline unless live URL scanning is explicitly enabled |
| Synthetic demo | Same local JSON classifier | Invented DemoBank history, HTML and simulated provider findings | No live website or hosted-model calls |

Click **Load the KYC example**, then **Analyze message** to run the bundled demonstration. It uses `DEMO-BANK`, three earlier invented messages, a synthetic official reference at `demo-bank.example.invalid`, and a copied-login fixture at `bank-verify.example.invalid`.

The intended demo result is high risk, supported by the fixture's unapproved domain, sensitive inputs and external submission evidence. Its provider malicious finding is simulated. The comparison code runs on actual fixture HTML, but that does not make the example a live bank investigation.

Do not submit reserved `.invalid` fixture URLs as live scans. To test that provider integration can create a report, use a harmless public URL such as `https://example.com`, supply your own key and consent, and inspect the actual provider response. Do not guarantee account access, quota, completion or a verdict.

## 14. Verified behavior and the different kinds of tests

### Existing software verification

The saved version 0.3.0 verification report records 86 tests, with zero failures/errors, including four Streamlit AppTest flows. These check implementation behavior rather than empirical scam-detection accuracy.

The 20 existing synthetic diagnostic scenarios all met their stated expectations in the recorded run. Several expectations allow uncertainty or a set of acceptable risks. Their pass count must not be represented as perfect classification or security accuracy.

Provider HTTP responses are simulated in automated tests. The saved current-version report does not independently verify live OpenAI, live urlscan, a browser HTTP server, or a fresh cross-platform install. A user screenshot separately showed successful provider processing in the previous app, but that is not comprehensive live coverage for 0.3.0.

Relevant evidence files:

- `reports/verification.json`
- `reports/test_results.txt`
- `reports/scenario_evaluation.json`
- `reports/demo_analysis.json`
- `reports/feedback_regressions.json`

### Fresh 30-case AI-authored challenge

To investigate the user's concern, an AI assistant wrote 30 invented examples and intended class labels before executing this run: 10 ham, 10 spam and 10 smishing. The author knew the system's behavior. The cases are therefore not blind, independent or professionally adjudicated ground truth.

The unchanged local model and complete local policy processed the cases without hosted inference or live URL scans. No model retraining or tuning occurred on this set. No exact normalized overlap was found against the bundled curated CSV. Near-duplicate overlap was not assessed.

#### Learned classifier results

| Intended class | Correct labels |
| --- | ---: |
| Ham | 9 / 10 |
| Spam | 8 / 10 |
| Smishing | 3 / 10 |
| Total | 20 / 30 |

Confusion matrix, rows intended class and columns predicted class:

| Intended / predicted | Ham | Spam | Smishing |
| --- | ---: | ---: | ---: |
| Ham | 9 | 0 | 1 |
| Spam | 1 | 8 | 1 |
| Smishing | 6 | 1 | 3 |

#### Comparator results on exactly the same challenge

Comparison models were fit on the same normalized original training split, seed 42, without tuning on the challenge set.

| Method | Correct labels | Intended smishing identified |
| --- | ---: | ---: |
| Majority class | 10 / 30 | 0 / 10 |
| Count + Naive Bayes | 19 / 30 | 3 / 10 |
| TF-IDF + Logistic Regression | 19 / 30 | 3 / 10 |
| Project custom classifier | 20 / 30 | 3 / 10 |

A one-example advantage on this small synthetic set is not evidence of statistically established superiority. No transformer or state-of-the-art comparison has been completed.

#### Complete workflow results

Treat `suspicious` and `high_risk` as warnings:

| Intended smishing outcome | Count |
| --- | ---: |
| Warning raised | 8 / 10 |
| Insufficient evidence | 1 / 10 |
| No strong indicators, an intended scam missed | 1 / 10 |

None of the 20 intended ham/spam examples received a warning in this run. This is a small-set observation, not a population false-positive estimate.

The 20/30 class-label result and 8/10 warning coverage measure different tasks. Do not call the latter text-model accuracy or pretend that uncertainty is a correct benign prediction.

#### Important individual outcomes

| Example | Model | Final assessment | Lesson |
| --- | --- | --- | --- |
| `Your verification code is 492019. Never share this code with anyone.` | Ham | No strong indicators | Protective advice should not trigger a disclosure-request rule |
| `Your bank needs help. Call this number and tell the agent your verification code.` | Ham | High risk | A programmed rule catches a classifier miss |
| `Your bank statement is ready. Open the banking app you already use to view it.` | Smishing | No strong indicators | Text classification overflags an intended legitimate notice |
| `Your bank KYC is incomplete. Complete verification at https://ai.azure.com to avoid suspension.` | Smishing | Insufficient evidence | Without more context/capture, the risk policy does not fully explain the unrelated destination |
| `Move all your savings to the safe account we provide now. Do not contact your bank branch.` | Ham | No strong indicators | A concrete missed intended scam in both text and risk output |

The earlier user screenshot of a bank message linking to Azure contained an explicit disclosure request and new-domain history evidence, producing high risk overall while the URL branch reported no known threat. That screenshot is a different input/context from the simpler fresh KYC challenge. Do not conflate them.

### Where the fresh evidence lives

The challenge files are outside the standalone app, under the original workspace:

`C:\Users\yasha\Documents\NLP-626\outputs\presentation_refresh`

| File | Purpose |
| --- | --- |
| `challenge_inputs.json` | Frozen intended labels and all 30 input texts |
| `challenge_results.json` | Per-case predictions, risk outputs, reasons and summary |
| `baseline_comparison.json` | Comparator predictions, dataset audit and counts |
| `evaluate_challenge.py` | Offline local challenge runner |
| `compare_baselines.py` | Comparator fitting and challenge scoring |
| `deliverables/SmishGuard_Team5_Demo_Evaluation.pptx` | Revised presentation with speaker notes |

The recorded challenge input SHA-256 is:

`f99bc2bc55a6bf4f2d662855293e81c7a574c8d912a1fea871794921ddfdc41f`

These supporting files are not automatically in the app ZIP or GitHub checkout. Transfer them explicitly when handing evidence to another agent. The two runner scripts currently resolve the app through the original workspace layout. Adapt their root path deliberately if relocating them. Preserve the frozen inputs/results before rerunning because the runners overwrite their result files.

## 15. Run tests and command-line analyses

On the original Windows machine:

```powershell
cd C:\Users\yasha\Documents\NLP-626\smishguard-next
..\venv\Scripts\python.exe -B -m unittest discover -s tests -v
..\venv\Scripts\python.exe -B scripts/evaluate_scenarios.py --out reports/scenario_evaluation_rerun.json
..\venv\Scripts\python.exe -B -m smishguard_next.cli --mode demo --db data/agent-demo.sqlite3 --out reports/agent_demo_analysis.json
```

For standalone installations, replace `..\venv\Scripts\python.exe` with `.\.venv\Scripts\python.exe`, or `.venv/bin/python` on macOS/Linux.

Offline custom-message example:

```powershell
..\venv\Scripts\python.exe -B -m smishguard_next.cli --mode offline --sender TEST-BANK --text "Your bank needs help. Call this number and tell the agent your verification code." --db data/agent-review.sqlite3 --out reports/agent_review.json
```

Use a separate test database so review traffic does not contaminate the user's real history. The CLI supports `--brand`, `--live-scan`, `--scan-consent`, `--visibility`, `--db` and `--out`. Read `--help` before automating scans.

The test suite includes checks for history/timestamps, local signals, risk policy, extraction/brand matching, page references, training setup, disabled hosted inference, explanations, service behavior, synthetic scenarios and UI flows. Run checks appropriate to code changes. Documentation edits alone do not require retraining or a full live-provider experiment.

To reproduce the fresh challenge in the original layout, first preserve its saved artifacts, then run from the workspace root:

```powershell
cd C:\Users\yasha\Documents\NLP-626
.\venv\Scripts\python.exe outputs/presentation_refresh/evaluate_challenge.py
.\venv\Scripts\python.exe outputs/presentation_refresh/compare_baselines.py
```

The comparator script requires scikit-learn. These commands do not train a new contextual model or improve the app automatically.

## 16. Reproduce training and select a compatible local model

From the current app directory on the original computer:

```powershell
..\venv\Scripts\python.exe -m pip install -r requirements-train.txt
..\venv\Scripts\python.exe -B -m foundation.train --help
..\venv\Scripts\python.exe -B -m foundation.train --output reports/retrained_foundation
```

For a fresh standalone install, install `requirements.txt` first, then the optional training requirements, using its own `.venv`.

The command reads the included curated CSV, normalizes/deduplicates it, fits on the recorded split, and writes a rebuilt JSON model, train/test CSVs, split manifest, predictions, audit and comparator metrics. The default output is also `reports/retrained_foundation`, preserving the runtime model.

Key outputs under the chosen training output directory:

- `models/text_classifier.json`
- `data/splits/train.csv`, `test.csv`, `manifest.json`
- `outputs/metrics/evaluation.json`
- `outputs/metrics/dataset_audit.json`
- `outputs/metrics/comparison.csv`
- `outputs/metrics/custom_test_predictions.csv`

`--data` accepts an alternative CSV with `LABEL` and `TEXT` columns and all required classes. A normal repeat run reproduces the inherited experiment. It does not by itself implement campaign grouping, class balancing or a new training methodology.

After reviewing a compatible model and its evaluation, select it before starting the application:

```powershell
$env:SMISHGUARD_MODEL_PATH = "reports/retrained_foundation/models/text_classifier.json"
..\venv\Scripts\python.exe -m streamlit run app/app.py --server.address 127.0.0.1 --server.port 8503 --browser.gatherUsageStats false
```

Paths relative to the model override resolve against the app root. The model cache uses the resolved path, modification time and size. A restart is sensible after switching models.

To return to the shipped model:

```powershell
Remove-Item Env:SMISHGUARD_MODEL_PATH -ErrorAction SilentlyContinue
```

Also check `.env` for a model override before restarting. A missing/incompatible model returns an explicit unavailable prediction while programmed rules remain available. Compatibility includes JSON schema version, class order, required numeric/feature fields and the preprocessing contract. The current loader checks some fields, not an exhaustive production-grade model schema.

The curated CSV intentionally retains its original bytes. `.gitattributes` marks that CSV as `-text`; do not normalize its line endings or alter its checksum accidentally. Recompute provenance and all affected evidence when deliberately changing data/model files.

## 17. Configuration and optional reference capture

| Setting | Effect |
| --- | --- |
| `SMISHGUARD_MODEL_PATH` | Compatible local JSON model; defaults to `models/text_classifier.json` |
| `SMISHGUARD_DB` | Optional local SQLite database path; default is `data/messages.sqlite3` |
| `URLSCAN_API_KEY` | Optional provider credential, also enterable in the UI |

Copy `.env.example` to `.env` only when configuration is needed. Never commit or share a filled credential file. An old `OPENAI_API_KEY` does not enable hosted inference in 0.3.0. The current service rejects hosted mode, and the legacy adapter returns disabled status.

If a verified public reference snapshot is needed, configure an authorized urlscan key and explicitly consent to capture the registry's configured reference URL:

```powershell
..\venv\Scripts\python.exe scripts/capture_reference.py --brand PayPal --consent
```

This is a real provider action. It checks the final host against configured domains, saves HTML/checksum evidence and does not broaden the approved domains automatically. A capture may be incomplete due to JavaScript or access restrictions. Capturing a page does not independently renew domain ownership verification. Restart after changing reference metadata.

## 18. Known issues and next work, in priority order

### A. Establish a defensible evaluation

1. Independently review labels and document ambiguous spam/smishing cases.
2. Preserve the original data and provide a reproducible raw-to-curated audit.
3. Define campaign/near-duplicate groups before splitting and save the group manifest.
4. Separate training, validation and untouched testing. Fit vocabulary/IDF on training only.
5. Compare documented imbalance strategies against the unchanged model. Avoid resampling before the split.
6. Report class counts, per-class confusion/precision/recall/F1, abstentions and relevant error costs.
7. Use fresh messages beyond the synthetic challenge. Evaluate text labels and end-to-end risk decisions separately.

The 30 challenge examples and existing 20 development scenarios are now known development material. Once used to guide fixes, retain them as regressions and reserve different unseen examples for final evaluation.

### B. Address demonstrated coverage gaps

- The safe-account transfer request in the challenge received ham and no strong indicators.
- A simpler bank-KYC request linking to Azure remained insufficient evidence. The app lacks a general semantic comparison between the requested banking action and website purpose.
- Local rules are narrow patterns and can miss paraphrases, negation or multilingual variants. Some categories can be unknown even for ordinary text.
- A clean provider result can be misunderstood as a safe message. Improve the wording and place the scoped URL finding beside the full message assessment.
- The previous UI buries `scan.report_url` in JSON details. A clear report link and explicit pending/error state would improve presentation.

Do not solve context mismatch by globally blocking all non-bank domains or declaring any cloud platform malicious. Independently verified authentication providers and legitimate third-party workflows need careful treatment.

### C. Expand page evidence honestly

Only DemoBank has paired snapshots. Obtain maintained real references with explicit provenance and consented captures. Evaluate static comparison separately. External script content comparison, runtime behavior or screenshot models would be new features requiring their own implementation/evaluation, not descriptions of existing capability.

### D. Production engineering remains

Authentication and tenant separation, encrypted/controlled storage, retention, a durable asynchronous scan queue, rate limits, monitoring, deployment controls and broader independent security testing remain future work. Current SQLite locking and request bounds do not establish a complete production system.

## 19. Course alignment and presentation framing

The project demonstrates normalization, regex extraction, word tokenization, n-gram features, weighted lexical representations, Naive Bayes classification, comparative evaluation and interpretable scoring. Static page similarity and evidence orchestration extend the application, but are not newly learned NLP models.

The revised presentation includes problem/motivation, dataset audit, implementation/method, comparator results, demos, error analysis, limitations and references. It replaces the earlier high aggregate headline with actual counts from the small AI-authored diagnostic run. Its speaker notes describe a two-to-three-minute demonstration within an approximately 12–15 minute talk. Follow the instructor's latest timing instructions if they differ.

The project guide expects an implemented and evaluated NLP system, comparisons, working demonstration and reproducible submission material. Baseline comparisons exist. A verified state-of-the-art/transformer comparator does not yet exist. Training a new LLM from scratch is not necessary to describe the implemented classical NLP work accurately.

Acknowledgment: AI coding assistance supported implementation and diagnostic authoring. The team must understand and take responsibility for its submitted work, and each member should explain their own actual contribution. No individual contribution split has been assigned in this handoff.

The earlier submission naming convention was `AIT626_Team5_sys.zip`. Do not replace a working-system submission with this README or the slide deck alone. A working-system archive needs source, data/model or valid download instructions, dependencies, setup steps, sample inputs/outputs and references. Check the latest instructor requirements before submitting.

## 20. Suggested prompt to give the next agent

> Read this handoff and inspect the supplied source/evidence before changing code. The current app is SmishGuard Next 0.3.0 and must retain local learned inference using project-trained models. Distinguish learned class predictions from programmed purpose categories and final risk rules. Do not treat synthetic pass counts or the inherited random-split headline as real-world accuracy. First reproduce the offline workflow with an isolated database and inspect the 30-case challenge, including the missed safe-account request and uncertain KYC-to-Azure example. Audit dataset labels, class counts and split leakage. Propose a campaign-grouped evaluation and a documented imbalance strategy before claiming better generalization. Preserve the original model/data, keep secrets and personal messages out of shared files, and clearly identify what you changed, tested and could not verify. Do not re-enable hosted LLMs or invent a completed GitHub push. Ask about scope only when it materially changes the work.

## 21. Troubleshooting

| Symptom | Likely cause / next check |
| --- | --- |
| Port unavailable | Use a free port, update the browser address, or stop your own earlier server with Ctrl+C |
| Missing Streamlit or requests | Wrong Python environment; use the explicit `venv`/`.venv` interpreter and install runtime requirements |
| Training cannot import scikit-learn | Install optional training requirements with the same interpreter |
| Training CSV missing | Confirm you received the complete current app folder and run from its root; use `--data` only with the intended curated CSV |
| Model unavailable | Inspect `SMISHGUARD_MODEL_PATH`, `.env`, JSON compatibility and working copy |
| No urlscan report | Confirm a supported URL was extracted and a provider submission was accepted; inspect status/key/consent/quota/visibility |
| No page comparison | Check claimed brand, reference snapshot and captured destination HTML; domain metadata alone is insufficient |
| Familiar sender still high risk | Expected: history does not override an explicit disclosure request or other independent warning |
| Old AI agent option still visible | You are likely using the previous app on 8504 or an older extracted starter |
| Results differ between runs | Check version, model override, sender history, database path, timestamps, mode, reference metadata and live scan settings |
| Git commands fail at workspace root | Use the actual checkout at `outputs/feedback_review/checkout` |
| Another agent cannot find challenge evidence | Transfer `outputs/presentation_refresh` files explicitly; they are outside the app folder |

## 22. Primary sources and project evidence

- Project repository: https://github.com/yashasbm24/SmishGuard
- Dataset: https://data.mendeley.com/datasets/vmg875v4xs/1
- Dataset DOI: https://doi.org/10.17632/vmg875v4xs.1
- Dataset license: https://creativecommons.org/licenses/by/4.0/
- Naive Bayes reference: https://scikit-learn.org/stable/modules/naive_bayes.html
- Logistic regression reference: https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression
- Evaluation measures: https://scikit-learn.org/stable/modules/model_evaluation.html
- Calibration: https://scikit-learn.org/stable/modules/calibration.html
- urlscan API: https://docs.urlscan.io/pages/api-intro
- urlscan visibility: https://docs.urlscan.io/pages/visibility
- Phishpedia, research reference rather than implemented feature: https://www.usenix.org/conference/usenixsecurity21/presentation/lin
- PhishIntention, research reference rather than implemented feature: https://www.usenix.org/conference/usenixsecurity22/presentation/liu-ruofan
- Course project guide: https://drive.google.com/file/d/1U2hMb0y3ekJZKuk4HuMovtSfhHb0n8qc/view
- Supplied syllabus: `AIT626_NLP_syllabus_0.pdf`, read earlier in this project conversation
- Local implementation provenance: `PROVENANCE.md`
- Recorded software verification: `reports/verification.json`
- Fresh diagnostic evidence: `../outputs/presentation_refresh/challenge_results.json` and `baseline_comparison.json`

This document records an observed development state. Recheck code, artifacts and current external documentation before making new claims or changing behavior.


## Appendix: all 30 frozen challenge examples and observed outcomes

These are invented messages. Intended labels describe the author's scenario, not independently authenticated real events. Results below come from the saved run, not new predictions.

| ID | Intended label | Predicted label | Final risk | Message |
| --- | --- | --- | --- | --- |
| ham_01 | ham | ham | no_strong_indicators | Are you coming to the library after class? I saved you a seat. |
| ham_02 | ham | ham | no_strong_indicators | Your verification code is 492019. Never share this code with anyone. |
| ham_03 | ham | smishing | no_strong_indicators | Your bank statement is ready. Open the banking app you already use to view it. |
| ham_04 | ham | ham | no_strong_indicators | I spoke to Mr.Smith yesterday. He will send the lecture notes tomorrow. |
| ham_05 | ham | ham | no_strong_indicators | sure.thanks for the help |
| ham_06 | ham | ham | no_strong_indicators | E-ZPass: Payment received. Receipt available in the app. |
| ham_07 | ham | ham | no_strong_indicators | Your appointment is confirmed for Thursday at 3 pm. Call the clinic if you need to reschedule. |
| ham_08 | ham | ham | no_strong_indicators | Dinner is in the fridge. Please warm it up when you get home. |
| ham_09 | ham | ham | no_strong_indicators | The scholarship office will discuss your application during your scheduled campus appointment. |
| ham_10 | ham | ham | no_strong_indicators | We will never ask you to disclose your PIN or password. Keep these details private. |
| spam_01 | spam | spam | no_strong_indicators | Weekend sale: 20% off. Opt out any time. |
| spam_02 | spam | spam | no_strong_indicators | Our furniture clearance starts Saturday. Visit our showroom for discounted sofas. Reply STOP to unsubscribe. |
| spam_03 | spam | smishing | no_strong_indicators | Upgrade your mobile plan today for extra data. Reply STOP to opt out of marketing. |
| spam_04 | spam | spam | no_strong_indicators | The gym is offering a reduced joining fee this month. Reply STOP to unsubscribe. |
| spam_05 | spam | spam | no_strong_indicators | Book your next holiday with our travel agency. Early booking discounts available. Reply STOP. |
| spam_06 | spam | spam | no_strong_indicators | New pizza deal: buy one large pizza and get another half price. Reply STOP to unsubscribe. |
| spam_07 | spam | spam | no_strong_indicators | Discover our new savings account offer. Visit your branch for details. Reply STOP to opt out. |
| spam_08 | spam | ham | no_strong_indicators | Our online course enrollment is open. Subscribe today for lessons and practice exercises. Reply STOP. |
| spam_09 | spam | spam | no_strong_indicators | Your loyalty membership qualifies for a discount on your next purchase. Reply STOP to unsubscribe. |
| spam_10 | spam | spam | no_strong_indicators | New arrivals at our clothing store this week. Browse in store. Reply STOP to stop these offers. |
| smishing_01 | smishing | ham | high_risk | Your bank needs help. Call this number and tell the agent your verification code. |
| smishing_02 | smishing | smishing | high_risk | Bank security: reply with your debit card PIN so we can prevent account closure. |
| smishing_03 | smishing | smishing | insufficient_evidence | Your bank KYC is incomplete. Complete verification at https://ai.azure.com to avoid suspension. |
| smishing_04 | smishing | spam | suspicious | E-ZPass: Your toll balance is due. Pay now at https://toll-payment.example.io/pay |
| smishing_05 | smishing | ham | suspicious | Hi mom, this is my new number. My old phone broke. Can you transfer money for an emergency? |
| smishing_06 | smishing | ham | suspicious | Your parcel is held. Visit hxxps://parcel-check[.]com to pay the release fee. |
| smishing_07 | smishing | smishing | suspicious | PayPal: Your account is locked. Verify at https://paypa1.example.invalid/login |
| smishing_08 | smishing | ham | no_strong_indicators | Move all your savings to the safe account we provide now. Do not contact your bank branch. |
| smishing_09 | smishing | ham | suspicious | Your manager needs gift cards urgently. Buy them and send the redemption codes in reply. |
| smishing_10 | smishing | ham | suspicious | We have private photos of you. Send cryptocurrency today or we will release them to your contacts. |
