# Development history (V1 → V4)

Working files from the local development folder that led to the V4 app at the
repository root. These are kept for reference. The app does not import them.

| Folder | Contents |
|---|---|
| `versions/` | Earlier apps and engines: `app.py` / `engine.py` (first Streamlit build with `message_analyzer.py`, `threat_assessment.py`), then `app_v1`–`app_v3` and `engine_v1`, `engine_v3`. `engine_v2.py` and the V4 files are at the repository root. |
| `notebooks/` | Dataset analysis, balanced-dataset checks, MiniLM test and fine-tuning, the hierarchical (two-stage) classifier training that produced `hierarchical_models/`, the evaluation runs, and urlscan.io investigation experiments |
| `data/` | `Dataset.csv` (original labeled SMS set), `smishguard_dataset_v2.csv` (original + balanced, with `SOURCE`), `smishguard_balanced_training.csv`, and the two manual-review sheets |
| `results/` | `model_case_results.csv`, the output of `tests/evaluate_model_cases.py` |

The notebooks read `URLSCAN_API_KEY` from the environment or prompt for it. No keys are stored here.
Two local notebooks were left out on purpose: one connected to a personal mailbox, and a scratch
notebook that held an API key.

The full written project report is in [`../docs/SmishGuard_Consolidated_Report.md`](../docs/SmishGuard_Consolidated_Report.md).
