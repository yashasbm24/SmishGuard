# Use the project's local model

## Launch on your current Windows computer

1. In the terminal running the earlier app, press Ctrl+C.
2. Open PowerShell in the project and run:

```powershell
cd C:\Users\yasha\Documents\NLP-626\smishguard-next
..\venv\Scripts\python.exe -m streamlit run app/app.py --server.address 127.0.0.1 --server.port 8503 --browser.gatherUsageStats false
```

3. Open http://127.0.0.1:8503 .
4. Choose **Local NLP model**. Leave live URL scanning unchecked for a fully offline analysis.
5. Enter a sender and message, then click **Analyze message**.

The model file is `models/text_classifier.json`, the project's custom weighted Naive Bayes scorer trained on the included SMS dataset. The app does not call a hosted language model or download a pretrained model. No API key is needed.

## What to inspect

- **Local model prediction:** learned ham/spam/smishing classification.
- **Message category:** programmed purpose tags such as promotion or account notification.
- **Security assessment:** programmed evidence policy using message indicators, history and available URL/page findings. This can disagree with the classifier.
- **Local NLP walkthrough:** cleaned text, tokenization, bigrams, class log scores, and feature contributions to the winning class versus the runner-up. Scores are uncalibrated.
- **Local pipeline:** steps performed on your computer. This is a programmed controller, not a newly trained LLM.

Try a personal message, a promotional message, and an account-verification request. Predictions are model outputs, not guaranteed ground truth. Use **Load the KYC example** for the labeled synthetic page-comparison demonstration; this also uses the local classifier and makes no website requests.

Optional live URL scanning submits complete links to urlscan.io. This is a separate website-evidence service; leave it off when demonstrating an entirely local workflow. Without a capture or saved fixture, the destination stays unverified.

## Rebuild and select your own model

Use the same Python environment as the app:

```powershell
..\venv\Scripts\python.exe -m pip install -r requirements-train.txt
..\venv\Scripts\python.exe -m foundation.train --output reports/retrained_foundation
```

Inspect `reports/retrained_foundation/outputs/metrics/evaluation.json`. The current repeat experiment reproduces the inherited random-split text evaluation; it is not a new grouped benchmark. Once the model is validated, select its local file before launching:

```powershell
$env:SMISHGUARD_MODEL_PATH = "reports/retrained_foundation/models/text_classifier.json"
..\venv\Scripts\python.exe -m streamlit run app/app.py --server.address 127.0.0.1 --server.port 8503 --browser.gatherUsageStats false
```

The normal retraining command preserves the shipped runtime model. To return to the shipped model, remove the environment override and restart:

```powershell
Remove-Item Env:SMISHGUARD_MODEL_PATH -ErrorAction SilentlyContinue
```

Full standalone Windows and macOS/Linux installation commands are in README.md and README.txt.
