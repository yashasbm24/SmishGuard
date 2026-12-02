# Foundation and evidence provenance

The original NLP-626 workspace and December 1 Team 5 submission remain unchanged. This new folder copies `submission/SmishGuard_Team5/smishguard` into `foundation` and the trained JSON model into `models/text_classifier.json`. Only runtime baseline/HTML/URL utilities are reused; the old training entry point expects its original datasets and is not the new project's training command.

Original project: Team 5, Yashas Belimogga Manjunath and Dwight. Existing repository reference: https://github.com/yashasbm24/SmishGuard . Individual contributions should be documented accurately by the team.

The inherited model was trained on 5,826 messages with 1,457 held-out messages from the previously curated dataset. Its original recorded accuracy was 96.36%, macro-F1 95.58%, and smishing recall 96.88% on that split. Those numbers do not evaluate this new contextual pipeline. The custom weighted Naive Bayes scorer is intentionally preserved; scores are uncalibrated. No retraining is performed here.

Original dataset attribution: Munoz, Miriam; Islam, Muhammad (2025), *A Balanced Dataset for Spam and Smishing Detection using Large Language Models (LLMs)*, Mendeley Data v1, DOI 10.17632/vmg875v4xs.1, CC BY 4.0. https://data.mendeley.com/datasets/vmg875v4xs/1 . It includes generated content and has known curation/label limitations. The original raw and processed datasets remain in the original project and are not required to run this version.

The new message/page scenarios, DemoBank HTML, and demonstration history are hand-authored synthetic examples. They are development checks, not an independent benchmark. Responses from mocked AI/scanning providers are not evidence of a live successful API request.

Real first-party domain references are checked against the official source URLs recorded in `fixtures/references.json`. Those checks do not certify every subdomain, third-party authentication provider, or script. Only DemoBank initially includes paired HTML snapshots. Real public snapshots can be captured with `scripts/capture_reference.py` after configuring an authorized scanning account. No real banking credentials are used.

AI code generation assisted this implementation. Hosted model reasoning is external inference, not a newly trained model owned by this project.
