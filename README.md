# SmishGuard

SmishGuard classifies SMS messages as legitimate, spam, or smishing. The included model works offline. From the project directory, run:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app/app.py
```

Paste a message and select **Analyze message**. The rule-based sandbox worker inspects extracted hostnames locally. To request a remote scan, set the URLSCAN_API_KEY environment variable before starting the app and select the urlscan.io checkbox. The provider receives the URLs as unlisted submissions, follows redirects remotely, and returns its verdict. SmishGuard then retrieves the captured page markup from urlscan.io and checks for password, one-time-code, and card fields. Expand **Captured page markup** to inspect the source. The checkbox authorizes sharing complete links, including query strings and fragments. A skipped or unavailable scan leaves the destination unverified.

## Training and verification

Run `python -m models.train_classifier` to recreate the model from the cleaned CSV and print class-level evaluation metrics. The seeded 80/20 message-level split produced 97.22% accuracy and 96.36% smishing recall. Similar message templates may occur across splits.

Run `python -m unittest discover -s tests` for the offline tests. Provider responses are simulated.
