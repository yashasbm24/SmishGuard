# Foundation and evidence provenance

The original NLP-626 workspace and December 1 Team 5 submission remain unchanged. This new folder copies `submission/SmishGuard_Team5/smishguard` into `foundation` and the trained JSON model into `models/text_classifier.json`. The copied foundation training entry point has been adjusted for standalone use as `python -m foundation.train`; its data is now included and its training dependencies are optional. A normal repeat run writes under `reports/retrained_foundation` and does not overwrite the runtime model.

Original project: Team 5, Yashas Belimogga Manjunath and Dwight. Existing repository reference: https://github.com/yashasbm24/SmishGuard . Individual contributions should be documented accurately by the team.

The inherited model was trained on 5,826 messages with 1,457 held-out messages from the previously curated dataset. The training input contains 7,376 rows; exact-normalization deduplication collapses 93 same-label duplicates, leaving 7,283 messages with no conflicting normalized groups at this stage. The experiment uses one 80/20 random stratified holdout with seed 42, not a campaign-grouped or time-based split. Vocabulary and IDF are fit on the training portion. Near-duplicate campaign templates may still appear across the split.

Its original recorded accuracy was 96.36%, macro-F1 95.58%, and smishing recall 96.88% on that split. Those numbers do not evaluate this new contextual pipeline or establish independent real-world generalization. The custom weighted Naive Bayes scorer is intentionally preserved; scores are uncalibrated. The shipped runtime model weights have not been replaced by the new pipeline. Optional repeat training reproduces that inherited text experiment, including Count + Naive Bayes and TF-IDF + Logistic Regression comparisons, and is not training a new hosted language model or contextual agent.

The included curated CSV SHA-256, matching `training_metadata.dataset_sha256` in the shipped model, is:

`d524f52f3d2b9db021dcca29163f620af9b4302eab8ec48ca1a0ccd9d17e912b`

The inherited JSON model SHA-256 is:

`80973013f1c6d35aa447564925ba2944a363ed2402e87409444b84fad6a22db6`

Standalone reproduction was checked on December 2, 2026, using the existing Windows Python 3.14.7/scikit-learn 1.9.1 environment and a fresh temporary output directory. The rebuilt model was byte-identical to the inherited JSON model, its custom-model accuracy was 0.9636238846945779, and the runtime model checksum was unchanged before and after the check. The temporary outputs were not substituted for runtime files. This verifies reproducibility in that observed environment, not a fresh-machine or cross-platform installation.

Any teammate-reported campaign-grouped scores require the actual evaluation artifact before comparison. This bundle does not verify such a result or present an informal numerical range as measured performance. A comparable grouped experiment must document its input checksum, grouping algorithm and threshold, group-to-split manifest, random seed, preprocessing/model settings, and per-class metrics. Grouping must precede train/validation/test allocation; model selection and calibration belong on validation data, with a fresh untouched test set reserved for the final comparison.

Original dataset attribution: Munoz, Miriam; Islam, Muhammad (2025), *A Balanced Dataset for Spam and Smishing Detection using Large Language Models (LLMs)*, Mendeley Data v1, DOI 10.17632/vmg875v4xs.1, CC BY 4.0. https://data.mendeley.com/datasets/vmg875v4xs/1 . License: https://creativecommons.org/licenses/by/4.0/ . The creators report generated content and cite Mishra and Soni (2022), DOI 10.17632/f45bkkt8pr.1, as source data. The original dataset records 10,191 rows, balanced at 3,397 per recorded class; curation changes those counts.

The curated `data/processed/sms_cleaned.csv` is intentionally omitted from this shared folder. The included JSON model retains the source dataset checksum in its metadata, but retraining and reproducing the recorded experiment require separately obtaining the curated CSV with appropriate sharing rights. In the original project, that CSV was copied byte-for-byte from the existing Team 5 submission and retains the attribution above. It is an adapted project artifact; its complete earlier raw-to-curated transformation history is unknown and is not invented here. The original CSV has known curation/label limitations and includes generated content. The app itself needs neither raw data nor training dependencies.

The new message/page scenarios, DemoBank HTML, and demonstration history are hand-authored synthetic examples. They are development checks, not an independent benchmark. Responses from mocked AI/scanning providers are not evidence of a live successful API request.

Real first-party domain references are checked against the official source URLs recorded in `fixtures/references.json`. Those checks do not certify every subdomain, third-party authentication provider, or script. Only DemoBank initially includes paired HTML snapshots. Real public snapshots can be captured with `scripts/capture_reference.py` after configuring an authorized scanning account. No real banking credentials are used.

AI code generation assisted this implementation. Hosted model reasoning is external inference, not a newly trained model owned by this project.
