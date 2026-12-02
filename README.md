# SmishGuard

## SmishGuard Next

The latest development version is in [smishguard-next](./smishguard-next/). It adds persistent SMS history, an optional hosted AI agent with restricted tools, private URL scanning, and comparison with curated page references. The original trained text model remains available as a local baseline. Message category and security assessment are reported separately.

Clone this repository and launch the new version with Python 3.11 or newer:

```powershell
git clone https://github.com/yashasbm24/SmishGuard.git
cd SmishGuard/smishguard-next
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app/app.py --server.address 127.0.0.1 --server.port 8502 --browser.gatherUsageStats false
```

On macOS/Linux, use `.venv/bin/python` in place of `.\.venv\Scripts\python.exe`. Open **http://127.0.0.1:8502** and select **Load the KYC example** to try the synthetic demo without API keys or network calls. On Windows, later launches can use `./run.ps1` from the new version's directory.

See the [SmishGuard Next guide](./smishguard-next/README.md) for optional AI and URL scanning configuration, privacy controls, and limitations, and [provenance](./smishguard-next/PROVENANCE.md) for model and dataset attribution. API keys and local message databases are excluded from Git.

From `smishguard-next`, run the offline test suite:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B scripts/evaluate_scenarios.py
```

The suite contains 78 tests, including Streamlit UI flows. Provider calls are mocked; the synthetic scenarios do not establish real-world detection accuracy. This version is intended for local development and single-user use.

## Original version

SmishGuard classifies SMS messages as legitimate, spam, or smishing. The included model works offline. From the project directory, run:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app/app.py
```

Paste a message and select **Analyze message**. The rule-based sandbox worker inspects extracted hostnames locally. To request a remote scan, set the URLSCAN_API_KEY environment variable before starting the app and select the urlscan.io checkbox. The provider receives the URLs as unlisted submissions, follows redirects remotely, and returns its verdict. SmishGuard then retrieves the captured page markup from urlscan.io and checks for password, one-time-code, and card fields. Expand **Captured page markup** to inspect the source. The checkbox authorizes sharing complete links, including query strings and fragments. A skipped or unavailable scan leaves the destination unverified.

## Training and verification

Run `python -m models.train_classifier` to recreate the model from the cleaned CSV and print class-level evaluation metrics. The seeded 80/20 message-level split produced 97.22% accuracy and 96.36% smishing recall. Similar message templates may occur across splits.

Run `python -m unittest discover -s tests` for the offline tests. Provider responses are simulated.
