# SmishGuard Next

A separate working version of the NLP-626 project. It combines persistent SMS history, the original trained text model, tool-calling hosted AI, static URL checks, optional remote scans, and comparison with curated page references.

## Start now on this computer

Open PowerShell and run:

```powershell
cd C:\Users\yasha\Documents\NLP-626\smishguard-next
.\run.ps1
```

The launcher uses the project's existing working `venv` if a new local environment does not exist. Open **http://127.0.0.1:8502**. Stop with Ctrl+C. It binds to this computer only. If script execution is disabled, use:

```powershell
..\venv\Scripts\python.exe -m streamlit run app/app.py --server.address 127.0.0.1 --server.port 8502 --browser.gatherUsageStats false
```

On a new computer:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app/app.py --server.address 127.0.0.1 --server.port 8502 --browser.gatherUsageStats false
```

For macOS/Linux use `.venv/bin/python` in place of the Windows environment path. Python 3.11+ is required. The current computer's parent `.venv` lacks dependencies; the parent `venv` is the tested environment.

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

```powershell
..\venv\Scripts\python.exe scripts/capture_reference.py --brand PayPal --consent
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

```powershell
..\venv\Scripts\python.exe -B -m unittest discover -s tests -v
..\venv\Scripts\python.exe -B scripts/evaluate_scenarios.py
..\venv\Scripts\python.exe -B -m smishguard_next.cli --mode demo --db data/demo.sqlite3 --out reports/demo_analysis.json
```

`reports/scenario_evaluation.json` records results for hand-authored synthetic diagnostics. These cases test intended behavior; their pass rate is not real-world detection accuracy. Hosted AI and provider tests simulate HTTP responses and explicitly distinguish mocked calls from live certification. No real messages or malicious links are submitted by the test suite.

## Course work and next steps

This version uses an existing hosted language model. We built the agent orchestration, tools, state/history, evidence policy, and UI. We have not trained a new foundation model or established improved real-world detection accuracy. The original trained custom weighted Naive Bayes model remains a baseline under `foundation/` and `models/`; see `PROVENANCE.md`.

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
