# SmishGuard Next

A separate working version of the NLP-626 project. It combines persistent SMS history, the original trained text model, tool-calling hosted AI, static URL checks, optional remote scans, and comparison with curated page references.

## Standalone setup and start

This folder includes the source, trained foundation model, curated training input, demo fixtures, and tests. It does not require the parent NLP-626 folder. Use Python 3.11 or newer; the observed Windows environment used Python 3.14.7. No API key is needed for the local workflow or synthetic demonstration. `README.txt` mirrors this document for submission viewers that do not render Markdown.

Windows PowerShell, from the extracted project folder:

```powershell
cd C:\path\to\smishguard-next
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app/app.py --server.address 127.0.0.1 --server.port 8502 --browser.gatherUsageStats false
```

macOS/Linux terminal, from the extracted project folder:

```bash
cd /path/to/smishguard-next
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app/app.py --server.address 127.0.0.1 --server.port 8502 --browser.gatherUsageStats false
```

Replace the example `cd` path with the location where you extracted this folder. Open **http://127.0.0.1:8502** and stop the server with Ctrl+C. The commands bind to this computer only and do not require activating the environment. Installation requires internet access unless dependencies are already available. The macOS/Linux commands are provided for portability; a fresh macOS/Linux installation has not been tested here.

On the original Windows computer only, `cd C:\Users\yasha\Documents\NLP-626\smishguard-next` followed by `.\run.ps1` is a convenience shortcut. That launcher can reuse the parent project's tested `venv` if `.venv` is absent. The explicit standalone commands above are the primary installation procedure.

## Try the complete workflow without keys

1. Click **Load the KYC example**. This selects **Synthetic demo**.
2. Click **Analyze message**.
3. Observe three prior DemoBank messages, a familiar sender, and a **high risk** assessment for the new KYC request.
4. Inspect the page comparison: copied wording/structure, an unrelated host, and sensitive fields with external form/script destinations.
5. Try a normal promotion or a protective 'never share your code' notification in local baseline mode. Category and security are reported separately.

Demo history and pages are invented and visibly labeled. No hosted AI or websites are contacted in synthetic demo mode. Other URLs have no demo fixture.

## Enable the real AI agent

Choose **AI agent** in the sidebar. Enter your OpenAI API key into the password field, or copy `.env.example` to `.env` and configure `OPENAI_API_KEY`. Leave the model as `gpt-4.1-mini` initially. Approve sharing the current message and up to 10 bounded earlier messages for that analysis.

The adapter uses the real OpenAI Responses API and function calling. The AI must use four restricted tools before returning a schema-validated assessment:

1. `inspect_message`: the original NLP prediction and explicit content signals.
2. `review_history`: earlier messages, domain changes, and your explicit relationship.
3. `screen_urls`: extracted links and available provider evidence.
4. `compare_reference_page`: available captured page evidence against curated references.

The model cannot supply arbitrary URLs or override sharing choices. Tool results are cached within an analysis, so repeated calls do not resubmit scans. An evidence guard keeps observed high-risk findings from being downgraded. Instructions embedded in messages/pages are untrusted data. Raw captured HTML and API credentials are excluded from AI tool summaries.

Without a valid key, consent, or a completed provider response, the app explicitly displays a local fallback. An AI response is advisory, not a guarantee. Model configuration is replaceable in `smishguard_next/ai_agent.py`; the tools and history remain usable with a future local model.

## Enable real URL screening

Select **Request a live URL scan**, provide your own urlscan.io API key, and approve sharing complete detected URLs. The UI requests **private** scans. The provider receives query strings and tokens as part of the URL. Private-scanning access depends on your account; permission/quota failures stay unknown and never fall back to public visibility.

Requests from this app go to urlscan.io, never directly to the suspicious website. Evidence can include provider verdicts, document navigation observations, captured HTML, form destinations, and literal JavaScript network destinations. This is not a complete runtime analysis of JavaScript. Provider captures can fail, be stale, or miss conditional content. No credentials are entered to test pages.

Static checks can run locally without sharing data. If you explicitly enable live scanning in local baseline mode, that mode can contact urlscan.io; it still does not use hosted AI.

## References for real banks

`fixtures/references.json` separates independently checked first-party domains from a simulated DemoBank reference. Real bank/page snapshots must be captured before full HTML-to-HTML comparison can run. A missing snapshot is disclosed; an official-looking URL alone never becomes a safety verdict.

With `URLSCAN_API_KEY` configured in `.env`, capture the registry's configured public reference page:

Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe scripts/capture_reference.py --brand PayPal --consent
```

macOS/Linux:

```bash
.venv/bin/python scripts/capture_reference.py --brand PayPal --consent
```

This submits only the curated public reference URL through urlscan.io, checks the final host against its configured domains, and saves the snapshot and checksum. It does not broaden the approved domains automatically. Restart the app after editing reference metadata. A captured page can be incomplete because many login pages require JavaScript. Legitimate external authentication services require independent verification before adding them. Domain verification expires after the configured reference age; a fresh capture does not silently reverify ownership.

The current comparator measures text-token overlap and HTML tag-count similarity, compares added/removed external script URLs and whitespace-normalized inline-script fingerprints, extracts sensitive fields/form actions and static network-call literals, and identifies domain mismatches. Script changes are evidence, not automatic scam verdicts. External script contents are not downloaded or compared. These are transparent baseline features. It does not yet run a visual screenshot model, prove complete credential data flow, or establish that a similar page is legitimate.

## History and privacy

Messages are grouped by a conservatively normalized sender identifier and saved in `data/messages.sqlite3`. Only messages earlier than the current message's received time contribute to context. Enter an ISO 8601 received time with timezone when adding older messages. The service uses the latest 30 prior messages and shares at most 10 truncated examples with hosted AI when authorized.

Relationships (`unknown`, `recognized`, `subscribed`) are explicitly set by you. A trail never establishes subscription or authenticates a sender. The database stores plaintext private message content locally; this starter is intended for one user on their own computer. API keys entered in the app remain in session memory and are not put in the message database. `.env` is a local plaintext configuration file and should never be shared. Use the confirmed delete action in the sidebar to remove saved messages and relationships.

Message category is separate from security assessment:

| Category | Security assessment |
| --- | --- |
| Personal, account notification, promotion, unknown | High risk, suspicious, no strong indicators, insufficient evidence |

Promotions are not automatically malicious. User preference is retained as relationship context; this version does not claim it can independently determine whether every promotion is unsolicited.

## Run the analyses and tests

Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B scripts/evaluate_scenarios.py
.\.venv\Scripts\python.exe -B -m smishguard_next.cli --mode demo --db data/demo.sqlite3 --out reports/demo_analysis.json
```

macOS/Linux:

```bash
.venv/bin/python -B -m unittest discover -s tests -v
.venv/bin/python -B scripts/evaluate_scenarios.py
.venv/bin/python -B -m smishguard_next.cli --mode demo --db data/demo.sqlite3 --out reports/demo_analysis.json
```

`reports/scenario_evaluation.json` records results for hand-authored synthetic diagnostics. These cases test intended behavior; their pass rate is not real-world detection accuracy. Hosted AI and provider tests simulate HTTP responses and explicitly distinguish mocked calls from live certification. No real messages or malicious links are submitted by the test suite.

## Reproduce the inherited foundation model

The app loads the included JSON model without scikit-learn. Retraining and baseline comparisons require the optional dependencies in `requirements-train.txt` and a separately obtained curated CSV; the training dataset is not included in this shared folder. The model metadata retains the dataset checksum. Run from this folder:

Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-train.txt
.\.venv\Scripts\python.exe -B -m foundation.train --help
.\.venv\Scripts\python.exe -B -m foundation.train --data C:\path\to\curated.csv --output reports/retrained_foundation
```

macOS/Linux:

```bash
.venv/bin/python -m pip install -r requirements-train.txt
.venv/bin/python -B -m foundation.train --help
.venv/bin/python -B -m foundation.train --data /path/to/curated.csv --output reports/retrained_foundation
```

The default output is also `reports/retrained_foundation`, so a normal repeat run preserves `models/text_classifier.json`. Outputs include a rebuilt JSON model, the exact train/test CSVs, a split manifest, test predictions, dataset audit, and comparison metrics under the chosen directory. `--data` selects an alternative CSV with `LABEL` and `TEXT` columns. Do not replace the runtime model with an alternative experiment without checking its preprocessing and class contract. `--help` works without the optional dependencies; missing data or dependencies produce concrete setup guidance.

The inherited experiment uses 7,376 curated rows, reduces them to 7,283 exact-normalized unique messages, and makes an 80/20 random stratified split with seed 42: 5,826 training and 1,457 test messages. Its recorded custom-model accuracy is **96.36%**, macro-F1 **95.58%**, and smishing recall **96.88%**. These are text-only results from that specific holdout, not accuracy for the new history/agent/URL pipeline. Exact normalized duplicates are controlled; near-duplicate campaign templates can still cross the split. Scores are uncalibrated.

A campaign-grouped result cannot be directly compared without the grouped experiment's artifact, grouping definition, input checksum, split manifest, seed, and per-class metrics. No teammate-reported grouped result is verified by this bundle. A fair follow-up must hold related campaigns together, select settings using separate validation data, and preserve a fresh untouched test set. The full provenance and dataset attribution are in `PROVENANCE.md`.

## Course work and next steps

This version uses an existing hosted language model. We built the agent orchestration, tools, state/history, evidence policy, and UI. We have not trained a new foundation model or established improved real-world detection accuracy. The original trained custom weighted Naive Bayes model remains a baseline under `foundation/` and `models/`; its reproduction command is `python -m foundation.train` after installing the optional training dependencies. See `PROVENANCE.md`.

For a custom course model later: create a labeled contextual dataset, group related campaigns before splitting, retain a locked external test set, train/compare models, calibrate on separate validation data, and replace the hosted adapter behind the same tools. User corrections should be reviewed before becoming training labels.

This is a functional local development version, not a finished multiuser production service. Production work still includes authentication/tenant separation, a durable background scan queue, rate limits, retention/encryption controls, monitoring, secure deployment, independent real-message validation, and verified reference coverage.

## Primary references

- OpenAI function calling: https://developers.openai.com/api/docs/guides/function-calling
- OpenAI structured outputs: https://developers.openai.com/api/docs/guides/structured-outputs
- urlscan visibility: https://docs.urlscan.io/pages/visibility
- Phishpedia: https://www.usenix.org/conference/usenixsecurity21/presentation/lin
- PhishIntention: https://www.usenix.org/conference/usenixsecurity22/presentation/liu-ruofan
- OWASP SSRF guidance: https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html
- Probability calibration: https://scikit-learn.org/stable/modules/calibration.html
