# SmishGuard consolidated technical history

**AIT 626 · Team 5 · Yashas Belimogga Manjunath and Dwight**  
**Cutoff:** the documented Gap Factory V4 run and the changes visible in the saved source at that checkpoint. Later source edits are identified separately where their behavior was never demonstrated.

## 1. Project summary and timeline

SmishGuard began as an NLP project to distinguish legitimate SMS (ham), unwanted promotional SMS (spam), and fraudulent SMS (smishing). The motivating problem was that familiar wording can make a text classifier look stronger than it is, while a link or an urgent request can appear in both legitimate and fraudulent messages. The project grew from a text classifier and modular URL checks into a submission-ready offline demo, then into two successive development lines: SmishGuard Next and a later notebook-driven Streamlit prototype through V4.

| Period | Checkpoint |
|---|---|
| November proposal and Nov. 18 progress report | Defined the three-class task, robustness and explainability goals. Audited a balanced source dataset and tested modular URL evidence with simulated inputs. |
| Dec. 1 | Built the Team 5 working-system archive. Its text-only holdout, repeat training, and 31 extracted-package checks were recorded. |
| Dec. 2 | SmishGuard Next added history, reference comparison, and separately reported security evidence. The 0.3.0 build made learned inference local-only and recorded 86 automated checks and 20 synthetic scenarios. |
| Dec. 3–5 | A separate notebook and app line explored a different SMS source, feature engineering, balanced expansion, frozen and fine-tuned MiniLM, a manual review, and V1 policies. |
| Dec. 6–7 | Grouped SMS evaluation, email augmentation, context/history and action comparison fed V2–V4. Later dashboard tests included the 222 RSVP, Tinder, and Gap Factory. |

At the last demonstrated test, V4 extracted the Gap Factory sale page and completed its semantic calculation, yet awarded zero agreement points and produced **Possible Smishing** for a promotion. The repository and notebooks contain several testable components. The evidence for live behavior is a small set of individual cases, and the package and synthetic checks measure distinct things. [Architecture chat and pasted output][architecture]

## 2. Approach and experiment log

**Proposed** marks an idea in the record. **Attempted** marks work with an observed failure or incomplete result. **Implemented** marks inspectable code or artifacts. **Tested** marks a saved output, test log, or reported manual run. Metrics are in §3.

| Entry | Status | Question, change, result, and what followed |
|---|---|---|
| 1. Initial project proposal | Proposed | Could an SMS classifier stay useful on new templates and obfuscated wording while giving evidence for its decision? The first proposal named Mishra/Soni as its initial corpus. The revision reopened dataset selection and specified group-aware evaluation, training-only augmentation, class-aware metrics, a compact transformer baseline, and requested-action or persuasive-tactic evidence. Expert span scoring and a separately validated adversarial benchmark remained proposal goals. [Original proposal][proposal] · [Revised proposal][revision] |
| 2. Early offline baseline | Implemented · Tested as historically reported | The November progress report describes an existing TF-IDF/Naive Bayes prototype and cites earlier 96.6% accuracy; that run was not reproduced in the November session. The local original repository later recorded a seeded 80/20 baseline at 97.22% accuracy and 96.36% smishing recall. This is the original pickle line. [Progress report][progress] · [Original repository README][old] |
| 3. November URL sandbox | Implemented · Tested offline | The goal was to inspect a destination separately from SMS wording. The pipeline grew from preprocessing and URL extraction to validation, a scanner adapter, report interpretation, and form inspection on supplied HTML. The November report records 20 passing automated tests. Live remote DOM retrieval and a genuine provider verdict were still pending at that stage. [Progress report][progress] |
| 4. December submission model | Tested | The portable custom weighted Naive Bayes JSON model used normalized tokens/bigrams and a stratified split after exact normalized deduplication. On the same 1,457-row holdout, the package saved majority, count + NB, and TF-IDF + logistic-regression comparisons. An independent repeat reproduced the shipped model and saved outputs byte for byte. [Submission evaluation][submission-eval] |
| 5. Package and repository handoff | Tested offline | The Dec. 1 ZIP contained runtime code, split and evaluation files, model, offline HTML/report fixtures, README and tests. The log records 31 tests after extraction, including widget-level checks. The provider path was simulated. The chat recommended the ZIP for the working-system deliverable and supplied a presentation with speaking roles unassigned. [Repository chat][repo-chat] · [Verification][submission-verify] |
| 6. Next starter | Implemented · Tested offline | Next reused the foundation model and added bounded prior sender history, consented remote scanning, reference snapshot comparison, and distinct security reporting. A hosted AI adapter was explored in the starter. Tests covered incomplete provider evidence, reference comparison and synthetic user scenarios. [Next starter provenance][starter] · [Earlier local checkout][old] |
| 7. Next 0.2.1 regression fixes | Implemented · Tested offline | Screened bare-domain candidates and tokenized hostname boundaries to reduce false positives from dotted prose and incidental brand substrings. Added contextual warnings for family-number-change and linked toll demands, alongside benign counterexamples. Bundled curated training data and repeat-run instructions. [Changelog][changes] |
| 8. Next 0.3.0 local explanations | Implemented · Tested offline | Disabled hosted inference and surfaced the actual local Naive Bayes token, bigram and score-margin contributions. The model checksum and repeated evaluation remained identical. A local JSON override lets users select a compatible model; remote scans remain optional. [Production chat][production] · [Verification][next-verify] |
| 9. Separate SMS data audit | Tested | The later notebook began with 5,971 SMS, normalized inconsistent label casing, removed duplicate/conflicting messages and retained 5,797. Iterated from explicit URL matching to broader matching, then tighter domain extraction after punctuation in prose was mistaken for links. DNS checks were explored separately. [Dataset analysis][analysis-nb] |
| 10. Initial TF-IDF + multinomial NB | Tested | The stratified 4,637/1,160 split exposed the imbalance: 0.8896551724137931 accuracy but 6/87 spam recognized. Cross-validation on training compared original and equal priors, Complement NB, and balanced logistic regression. The equal-prior and Complement variants improved minority recall in that training evaluation. [Dataset analysis][analysis-nb] |
| 11. Word n-gram ablation and URL feature | Tested | The notebook varied word n-gram ranges, then compared word text with and without explicit URL-presence input. URL presence reduced cross-validated macro F1 from 0.895916 to 0.888839. The URL signal remained useful as independent evidence in the app. [Dataset analysis][analysis-nb] |
| 12. Word + character TF-IDF | Tested | Combined character fragments with words to catch spelling and formatting variants. Balanced logistic-regression cross-validation macro F1 rose to 0.906986 from 0.895916 for the word comparison. Coefficients and hand-picked inputs were inspected, and the app classifier was exported as a joblib artifact. [Dataset analysis][analysis-nb] · [Later app README][later-readme] |
| 13. Near-duplicate inspection | Tested | Compared held-out messages with training neighbors over cosine thresholds. At 0.90, 57 matches included 6 label disagreements. Exact-string deduplication left related templates across the split, motivating family-level grouping. [Dataset analysis][analysis-nb] |
| 14. Local transformer setup | Attempted, then tested | One Python setup failed importing a Rust-backed DLL due to application control. An exploratory notebook also recorded an undefined hybrid pipeline. A later notebook successfully encoded 384-dimensional frozen MiniLM vectors and compared four approaches on the 1,160-SMS split. [Dataset analysis][analysis-nb] · [Exploratory notebook][untitled] · [Frozen MiniLM notebook][frozen] |
| 15. Frozen MiniLM comparison | Tested | Tested standalone word/character TF-IDF, standalone frozen embeddings with a learned classifier, concatenated sparse and dense features, and probability averaging (soft voting). On original-only training the frozen model captured meaning but scored lower overall than the lexical model. Combining features slightly raised smishing recall at a small macro-F1 cost. [Frozen MiniLM notebook][frozen] |
| 16. Balanced expansion and repeat comparison | Tested | Audited 4,344 candidate rows from the balanced training artifact, then joined deduplicated data while preserving the same earlier 1,160-message SMS holdout. Retested the four feature strategies on original and expanded training. Expanded combined features had the highest holdout macro F1, 0.9433. On ten hand-picked cases, expansion helped TF-IDF, left Combined unchanged, and reduced the MiniLM and Voting counts. [Balanced expansion notebook][balanced] |
| 17. Full MiniLM fine-tuning | Tested | Started from pretrained MiniLM and trained all weights with inverse-frequency class weights, AdamW, and warmup. Selected epoch 2 on 745 validation rows, then tested on the same 1,160 SMS. Test macro F1 was 0.934078135596503 with 101/106 smishing caught. Its validation score and the expanded combined holdout score answer different questions. [Fine-tuning notebook][finetune] |
| 18. Template families and manual review | Tested · Incomplete | The expanded-corpus notebook grouped near-duplicates and sampled 150 held-out messages, 50 per original label with one message per family. An early review file has 17 labels. The later review separates text impression from verified label, logs 66 impressions, and leaves all 150 verification statuses unverified. The stops and uncertainty were retained. [Manual-review notebook][manual] |
| 19. Later app and V1 | Implemented · Tested with policy examples | The standalone app combined the joblib classifier, URL investigation, page comparison and threat assessment. V1 exposed recipient expectation and refined threat rules. Its evaluation notebook records 36/36 synthetic checks. The separate early working-system ZIP contains the base standalone app and joblib model. [V1 evaluation][v1] · [Later app README][later-readme] |
| 20. Grouped three-way vs. two-stage | Tested | On the 5,797-row SMS corpus, allocated whole template families to an SMS train/test split with zero shared groups. Compared one three-class model to a ham/non-ham gate followed by spam/smishing classification. The SMS-only cascade improved macro F1 and spam recall while missing three more smishing messages. [Hierarchical notebook][hier] |
| 21. Local personal-email pilot | Attempted · Tested | Screened locally extracted short passages, rejected unsuitable/sensitive records, and manually labeled candidates. One export cell hit an undefined normalizer. The downstream training notebook records 23 approvals and uses 19 unique eligible examples in training. The grouped test remained SMS-only. [Email notebook][email] · [Hierarchical notebook][hier] |
| 22. Four-way grouped comparison | Tested | Retested direct and two-stage models with and without email on the same 1,159 SMS. The email-trained direct model slipped in macro F1; the email-trained cascade improved both macro F1 and smishing recall versus its SMS-only counterpart. The direct models still caught one more smishing sample than the email-trained cascade. [Hierarchical notebook][hier] |
| 23. Recipient, history and requested actions | Implemented · Tested on fixtures | Tested known/unknown/unsure senders, expected vs. unexpected communication, prior repeated wording and frequent contact, requested-action changes, and page compatibility. The notebook logs 8/8 standalone website-action and 10/10 complete workflow cases. Signals about familiarity or preference describe recipient context; malicious provider evidence can override benign context. [Hierarchical notebook][hier] |
| 24. V2–V3 Streamlit | Implemented · Tested in notebook and reported live | V2 integrated context, history and website-action evidence. V3 added semantic evidence and compatibility for a plausible authentication prerequisite in a page workflow. The RSVP showed why a legitimate page can be left security-inconclusive and why a strict agreement gate can preserve the text model's false alarm. [V3 engine][v3-engine] · [URL investigation notebook][url-nb] · [Architecture chat][architecture] |
| 25. V4 scoring and inspection | Implemented · Tested in individual runs | V4 used multiple page chunk sizes, graduated agreement points and visible site extraction. RSVP was reported as Likely Spam. Tinder was initially inconclusive with comparison unavailable, then reported as Likely Spam when comparison returned two points. Gap Factory returned zero points after successful extraction and triggered Possible Smishing. The app tracked independent security separately. See §5. [Architecture chat][architecture] |
| 26. V4 fallback, hybrid matching and later code | Proposed · Partly implemented | Discussed treating unavailability, lack of support and direct contradiction differently; matching brand, facts and quantities explicitly; combining lexical and multilingual semantic evidence; and displaying per-claim matches. The saved V4 engine includes a newer multi-score policy and blocked-page/action handling. No rerun of the final promotion with that source was recovered. Model E's notebook cells are unexecuted in the saved copy. The exported comparison CSV and stage models separately document a tested link-masked run. [Architecture chat][architecture] · [V4 engine][v4-engine] · [Hierarchical notebook][hier] |

**27. Two-stage with link masking — tested in the saved export.** To reduce dependence on particular URLs or addresses, Model E replaced them with placeholders before text modeling. On the grouped SMS holdout, it matched the email-augmented cascade's accuracy and improved macro F1 slightly, while catching fewer scams and adding one ham false alarm. The live-run build was not tied to a specific export checksum. [Model comparison export][model-csv]

## 3. Metrics appendix

### 3.1 Separate evaluation populations

| Run family | Data and split |
|---|---|
| Nov. 18 provisional research corpus | The audit of 10,191 rows found 2,169 repeated raw texts, 2,780 repeated normalized texts beyond 7,411 unique strings, and 35 conflicting normalized texts spanning 213 rows. Exact-conflict exclusion and deduplication left 7,376 unique texts in that audit. Near-label review held out 64 more, leaving 7,312 provisional rows (3,393 ham, 1,618 spam, 2,301 smishing) across 4,768 templates. There were 3,259 messages with nearest-neighbor similarity at least 0.90, and 5 mixed-label groups spanning 41 items. This audit's 7,376 count and the later package's 7,376 input count describe different processing records. [Progress report][progress] |
| Original pickle baseline | Original local checkout reports a seeded 80/20 message split; class denominators and confusion matrix are not reported in that README. |
| December JSON package and Next | Balanced source 10,191, with 3,397 per class; curated input 7,376 (3,393 ham, 1,652 spam, 2,331 smishing); 93 same-label normalized duplicates collapsed. Retained 7,283 (3,389 ham, 1,652 spam, 2,242 smishing). Seed 42 stratified train/test 5,826/1,457. Train 2,711/1,322/1,793, test 678/330/449 (ham/spam/smishing). Zero exact normalized overlap and zero conflicts in the curated normalization stage. Near-template leakage was not quantified for this split. [Submission evaluation][submission-eval] · [Next provenance][next-provenance] |
| Later original SMS, 1,160 holdout | Source 5,971 (4,844 ham, 489 spam, 638 smishing); cleaned 5,797 (4,834 ham, 435 spam, 528 smishing). Train 4,637, test 1,160 (967/87/106). Original notebook identifies 34 conflicting unique strings; the MiniLM normalization log identifies 32 groups/64 rows under its own procedure. [Dataset analysis][analysis-nb] · [Frozen MiniLM notebook][frozen] |
| Expanded SMS, same 1,160 holdout | 4,344 candidate rows, 1,448 per class, zero candidate normalized duplicates or conflicting groups. Merged 8,602 (4,895/1,779/1,928); expanded train 7,442 (3,928/1,692/1,822), exact overlap zero. Fine-tuning divides the 7,442 into 6,697 train and 745 validation. Across all 8,602 messages the audit found 3,294 with neighbors, 8,880 near-duplicate pairs and 5,991 template families, including 5,308 singleton and 683 multi-message families, max size 35. [Balanced expansion][balanced] · [Manual-review notebook][manual] · [Fine-tuning notebook][finetune] |
| Grouped SMS, 1,159 holdout | 5,797 cleaned SMS and 5,254 template groups (4,965 singleton, 289 multi-message, largest 14), with zero groups shared. The 4,638 train rows contain 3,867/348/423; the 1,159 test rows contain 967/87/105. The 4,657 augmented training rows contain 3,872/362/423. [Hierarchical notebook][hier] |

### 3.2 Four-model comparison on the identical 1,159 SMS

All four rows are held-out evaluation. Here, a legitimate false alarm is a ham message predicted spam or smishing. All missed smishing in this run went to spam. [Hierarchical notebook, saved cells 5 and 23][hier]

| Training and model | Accuracy | Macro F1 | Smishing caught / 105 | Missed | Ham false alarms / 967 |
|---|---:|---:|---:|---:|---:|
| SMS only, direct three-class | 0.9802 | 0.9322 | 96 | 9 | 3 |
| SMS only, two-stage | 0.9810 | 0.9351 | 93 | 12 | 3 |
| SMS + email, direct three-class | 0.9793 | 0.9298 | 96 | 9 | 3 |
| SMS + email, two-stage | 0.9827 | 0.9419 | 95 | 10 | 3 |

### 3.3 Historical checks and live metrics

| Source | Recorded result |
|---|---|
| Nov. 18 progress report | 96.6% earlier baseline as reported; 20/20 automated tests in the November session (component counts 6, 7, 2, 3 and 2); live scan did not yet have a verified result. [Progress report][progress] |
| Original checkout README | 97.22% accuracy and 96.36% smishing recall on the original pickle baseline. [Original checkout][old] |
| Dec. 1 package | 31/31 offline checks, 28 core plus 3 Streamlit AppTests; 1.849 s in extracted-package test log. All 1,457 predictions matched and 1,404 were correct. Repeat model and evaluation artifacts were byte-identical. [Verification][submission-verify] · [Extracted test log][package-log] |
| Next earlier checkout and 0.3.0 | Earlier README records 78 tests. 0.3.0 records 86/86 passing in 2.851 s, including four local UI flows, and 20/20 separate synthetic scenarios. No live provider or browser-server run in that verification record. [Earlier README][old] · [0.3.0 log][next-test] · [Scenarios][scenarios] |
| Later V1 / context integration | 36/36 synthetic V1 policy checks; 8/8 website-action and 10/10 complete workflow notebook cases. [V1 notebook][v1] · [Hierarchical notebook][hier] |
| Gap Factory | 35 heading slots including one blank, 13 paragraph slots including two blanks, one form. Semantic status completed, semantic error null, score 0/3; investigation panel error `src property must be a valid json object`. Legitimacy 4/7, spam 4/9. End-to-end extraction-rate denominator and timings were not reported. [User-pasted output and screenshot interpretation][architecture] |

### 3.4 Recorded detailed outputs

Notebook cell numbers below are zero-based file positions. Metrics are transcribed from saved results and use the precision available in those outputs. See each original notebook for rendered figures and case-level views. Private message text, addresses, URLs and token-bearing scan payloads are omitted. A missing figure value or metric is **not reported** in the text record.

#### December package: exact 1,457-row text holdout

**Project custom classifier**. Accuracy 0.9636238846945779. [Original evaluation][submission-eval]

| Label or average | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| ham | 0.9911373707533235 | 0.9896755162241888 | 0.9904059040590406 | 678.0 |
| spam | 0.9551282051282052 | 0.9030303030303031 | 0.9283489096573209 | 330.0 |
| smishing | 0.9294871794871795 | 0.9688195991091314 | 0.9487459105779716 | 449.0 |
| macro avg | 0.9585842517895694 | 0.9538418061212077 | 0.9558335747647777 | 1457.0 |
| weighted avg | 0.9639829709353498 | 0.9636238846945779 | 0.9635121873633868 | 1457.0 |

Confusion matrix (actual rows and predicted columns ham/spam/smishing) `[[671, 1, 6], [5, 298, 27], [1, 13, 435]]`. Smishing caught 435/449, missed 14; ham false alarms 7/678, including 6 called smishing.

**Majority class**. Accuracy 0.4653397391901167. [Original evaluation][submission-eval]

| Label or average | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| ham | 0.4653397391901167 | 1.0 | 0.6351288056206089 | 678.0 |
| spam | 0.0 | 0.0 | 0.0 | 330.0 |
| smishing | 0.0 | 0.0 | 0.0 | 449.0 |
| macro avg | 0.15511324639670557 | 0.3333333333333333 | 0.2117096018735363 | 1457.0 |
| weighted avg | 0.2165410728695258 | 0.4653397391901167 | 0.29555067275962443 | 1457.0 |

Confusion matrix (actual rows and predicted columns ham/spam/smishing) `[[678, 0, 0], [330, 0, 0], [449, 0, 0]]`. Smishing caught 0/449, missed 449; ham false alarms 0/678, including 0 called smishing.

**Count + Naive Bayes**. Accuracy 0.9553877831159918. [Original evaluation][submission-eval]

| Label or average | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| ham | 0.9881481481481481 | 0.9837758112094396 | 0.9859571322985957 | 678.0 |
| spam | 0.9285714285714286 | 0.906060606060606 | 0.9171779141104295 | 330.0 |
| smishing | 0.9260869565217391 | 0.9487750556792873 | 0.9372937293729373 | 449.0 |
| macro avg | 0.9476021777471052 | 0.9462038243164442 | 0.9468095919273208 | 1457.0 |
| weighted avg | 0.9555292102616861 | 0.9553877831159918 | 0.9553826574079193 | 1457.0 |

Confusion matrix (actual rows and predicted columns ham/spam/smishing) `[[667, 2, 9], [6, 299, 25], [2, 21, 426]]`. Smishing caught 426/449, missed 23; ham false alarms 11/678, including 9 called smishing.

**TF-IDF + Logistic Regression**. Accuracy 0.9656829100892245. [Original evaluation][submission-eval]

| Label or average | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| ham | 0.986822840409956 | 0.9941002949852508 | 0.9904481998530492 | 678.0 |
| spam | 0.9581993569131833 | 0.9030303030303031 | 0.9297971918876755 | 330.0 |
| smishing | 0.9395248380129589 | 0.9688195991091314 | 0.9539473684210527 | 449.0 |
| macro avg | 0.9615156784453661 | 0.9553167323748951 | 0.9580642533872591 | 1457.0 |
| weighted avg | 0.9657641220639116 | 0.9656829100892245 | 0.9654628148554241 | 1457.0 |

Confusion matrix (actual rows and predicted columns ham/spam/smishing) `[[674, 2, 2], [6, 298, 26], [3, 11, 435]]`. Smishing caught 435/449, missed 14; ham false alarms 4/678, including 2 called smishing.

#### Exact grouped export, including Model E

The four-way comparison is in section 3.2. The saved model-comparison CSV also records a fifth run, SMS-only two-stage with links and email addresses replaced by placeholders. It caught 94/105 smishing, missed 11 and raised 4/967 ham false alarms. Its accuracy equals Model D's, its macro F1 is slightly higher, and it catches one fewer scam and flags one more ham. The three live case records do not establish which exported model file was loaded for every run. [Original comparison export][model-csv]

~~~csv
MODEL,ACCURACY,MACRO_F1,MACRO_PRECISION,MACRO_RECALL,HAM_RECALL,SPAM_RECALL,SMISHING_RECALL,SMISHING_AS_HAM,SMISHING_AS_SPAM,HAM_FALSE_ALARMS
A: Three-Class SMS,0.9801553062985332,0.9321510299746013,0.9361847073229103,0.9282488513954478,0.9968976215098242,0.8735632183908046,0.9142857142857143,0,9,3
B: Two-Stage SMS,0.9810181190681622,0.9350729344919619,0.9382179570223013,0.9340507123697224,0.9968976215098242,0.9195402298850575,0.8857142857142857,0,12,3
C: Three-Class + Email,0.9792924935289042,0.9298094320950384,0.9353534770074052,0.9244174337709264,0.9968976215098242,0.8620689655172413,0.9142857142857143,0,9,3
D: Two-Stage + Email,0.9827437446074202,0.9418943694437995,0.9445976712576716,0.9403999187189287,0.9968976215098242,0.9195402298850575,0.9047619047619048,0,10,3
"E: Two-Stage SMS, Link-Masked",0.9827437446074202,0.9425518219174213,0.9426978516772427,0.9445434420722371,0.9958634953464323,0.9425287356321839,0.8952380952380953,0,11,4
~~~

#### Synthetic presentation challenge

The 30 AI-authored inputs had ten per class, zero exact normalized overlap with the curated corpus and 20/30 correct text classifications. The recorded matrix is `[[9, 0, 1], [1, 8, 1], [6, 1, 3]]` (ham/spam/smishing); text caught 3/10 smishing and missed 7, with one ham false alarm. The separate policy warned on 8/10 smishing and 0/20 benign inputs, with one insufficient-evidence and one no-strong-indicators miss. [Challenge output][challenge]

- Majority class, 10/30 correct and 0/10 smishing caught.
- Count + Naive Bayes, 19/30 correct and 3/10 smishing caught.
- TF-IDF + Logistic Regression, 19/30 correct and 3/10 smishing caught. [Baseline challenge output][challenge-baselines]

#### Saved metrics from dataset_analysis.ipynb

[Original notebook][analysis-nb]

Cell 8

~~~text
ham         4844
Smishing     616
spam         466
Spam          23
smishing      22
~~~

Cell 10

~~~text
ham         4844
smishing     638
spam         489
~~~

Cell 14

~~~text
Original records: 5971
Cleaned records: 5797
Removed records: 174
Conflicting unique messages: 34
ham                  4844            4834
smishing              638             528
spam                  489             435
~~~

Cell 17

~~~text
ham        4832      2
smishing    453     75
spam        365     70
~~~

Cell 20

~~~text
ham              4637       197            4.08
smishing          417       111           21.02
spam              318       117           26.90
~~~

Cell 30

~~~text
ham              4779        55   4834            1.14
smishing          453        75    528           14.20
spam              333       102    435           23.45
~~~

Cell 31

~~~text
Total messages: 5797
Messages with URLs: 232
Total extracted URLs: 248
~~~

Cell 53

~~~text
ham               4834      3867      967
smishing           528       422      106
spam               435       348       87
~~~

Cell 55

~~~text
Training shape: (4637, 111321)
Testing shape: (1160, 111321)
~~~

Cell 58

~~~text
Accuracy: 0.8896551724137931
              precision    recall  f1-score   support
         ham       0.89      1.00      0.94       967
    smishing       0.94      0.56      0.70       106
        spam       0.86      0.07      0.13        87
    accuracy                           0.89      1160
   macro avg       0.89      0.54      0.59      1160
weighted avg       0.89      0.89      0.86      1160
~~~

Cell 60

~~~text
              precision    recall  f1-score      support
ham            0.887156  1.000000  0.940204   967.000000
smishing       0.936508  0.556604  0.698225   106.000000
spam           0.857143  0.068966  0.127660    87.000000
accuracy       0.889655  0.889655  0.889655     0.889655
macro avg      0.893602  0.541856  0.588696  1160.000000
weighted avg   0.889415  0.889655  0.857151  1160.000000
~~~

Cell 62

~~~text
                     Model  Accuracy  Macro F1  Macro Recall
0     Original Naive Bayes  0.891957  0.612658      0.552322
1  Equal Prior Naive Bayes  0.945437  0.817088      0.770873
~~~

Cell 64

~~~text
              precision    recall  f1-score   support
         ham       0.95      1.00      0.98      3867
    smishing       0.89      0.84      0.86       422
        spam       0.87      0.47      0.61       348
    accuracy                           0.95      4637
   macro avg       0.90      0.77      0.82      4637
weighted avg       0.94      0.95      0.94      4637
~~~

Cell 67

~~~text
                     Model  Accuracy  Macro F1  Macro Recall
0     Original Naive Bayes  0.891957  0.612658      0.552322
1  Equal Prior Naive Bayes  0.945437  0.817088      0.770873
2   Complement Naive Bayes  0.947594  0.824534      0.779921
~~~

Cell 68

~~~text
              precision    recall  f1-score   support
         ham       0.96      1.00      0.98      3867
    smishing       0.89      0.85      0.87       422
        spam       0.88      0.49      0.63       348
    accuracy                           0.95      4637
   macro avg       0.91      0.78      0.83      4637
weighted avg       0.94      0.95      0.94      4637
~~~

Cell 70

~~~text
                          Model  Accuracy  Macro F1  Macro Recall
0          Original Naive Bayes  0.891957  0.612658      0.552322
1       Equal Prior Naive Bayes  0.945437  0.817088      0.770873
2        Complement Naive Bayes  0.947594  0.824534      0.779921
3  Balanced Logistic Regression  0.968727  0.895256      0.895967
~~~

Cell 71

~~~text
              precision    recall  f1-score   support
         ham       0.99      0.99      0.99      3867
    smishing       0.88      0.90      0.89       422
        spam       0.81      0.79      0.80       348
    accuracy                           0.97      4637
   macro avg       0.89      0.90      0.90      4637
weighted avg       0.97      0.97      0.97      4637
~~~

Cell 72

~~~text
  N-gram Range  Accuracy  Macro F1  Macro Recall
~~~

Cell 78

~~~text
                 Model  Accuracy  Macro F1  Macro Recall
0  Without URL Feature  0.968727  0.895916      0.895419
1     With URL Feature  0.965276  0.888839      0.890770
~~~

Cell 81

~~~text
              precision    recall  f1-score   support
         ham       0.99      0.99      0.99      3867
    smishing       0.88      0.90      0.89       422
        spam       0.79      0.79      0.79       348
    accuracy                           0.97      4637
   macro avg       0.89      0.89      0.89      4637
weighted avg       0.97      0.97      0.97      4637
~~~

Cell 85

~~~text
                      Model  Accuracy  Macro F1  Macro Recall
0              Word N-grams  0.968727  0.895916      0.895419
1  Word + Character N-grams  0.972826  0.906986      0.900264
~~~

Cell 86

~~~text
              precision    recall  f1-score   support
         ham       0.99      1.00      0.99      3867
    smishing       0.90      0.90      0.90       422
        spam       0.85      0.80      0.83       348
    accuracy                           0.97      4637
   macro avg       0.91      0.90      0.91      4637
weighted avg       0.97      0.97      0.97      4637
~~~

Cell 90

~~~text
Total features: 120807
Coefficient shape: (3, 120807)
~~~

Cell 97

~~~text
0       0.70               183         171                  12
1       0.80               151         142                   9
2       0.85               106          97                   9
3       0.90                57          51                   6
4       0.95                23          21                   2
5       0.99                 3           3                   0
0                 6.56
1                 5.96
2                 8.49
3                10.53
4                 8.70
5                 0.00
~~~

#### Saved metrics from minilm_test.ipynb

[Original notebook][frozen]

Cell 13

~~~text
                             Sentence  TF-IDF  MiniLM
~~~

Cell 16

~~~text
Dataset shape: (5971, 5)
~~~

Cell 17

~~~text
ham         4844
Smishing     616
spam         466
Spam          23
smishing      22
~~~

Cell 18

~~~text
ham         4834
smishing     626
spam         487
~~~

Cell 19

~~~text
Conflicting groups: 32
Conflicting records: 64
~~~

Cell 20

~~~text
ham         4834
smishing     528
spam         435
~~~

Cell 21

~~~text
Remaining conflicting groups: 0
~~~

Cell 23

~~~text
Training features: (4637, 384)
Testing features: (1160, 384)
ham         3867
smishing     422
spam         348
ham         967
smishing    106
spam         87
~~~

Cell 24

~~~text
Training time: 0.06 seconds
~~~

Cell 25

~~~text
Accuracy: 0.9422413793103448
Macro F1: 0.8523746956574976
              precision    recall  f1-score   support
         ham       0.98      0.96      0.97       967
    smishing       0.80      0.88      0.84       106
        spam       0.70      0.79      0.75        87
    accuracy                           0.94      1160
   macro avg       0.83      0.88      0.85      1160
weighted avg       0.95      0.94      0.94      1160
Actual ham                 931              19                  17
Actual spam                 12              69                   6
Actual smishing              3              10                  93
~~~

Cell 27

~~~text
Training TF-IDF: (4637, 120807)
~~~

Cell 28

~~~text
Combined training: (4637, 121191)
Combined testing: (1160, 121191)
~~~

Cell 30

~~~text
      MODEL  ACCURACY  MACRO F1  HAM RECALL  SPAM RECALL  SMISHING RECALL
0    TF-IDF    0.9733    0.9104      0.9990       0.7586           0.9151
1    MiniLM    0.9422    0.8524      0.9628       0.7931           0.8774
2  Combined    0.9716    0.9092      0.9969       0.7471           0.9245
~~~

Cell 31

~~~text
   EXPECTED    TF-IDF    MiniLM  Combined
6       ham      spam  smishing  smishing
~~~

Cell 32

~~~text
TF-IDF : 4 / 10
MiniLM : 7 / 10
Combined : 6 / 10
~~~

Cell 33

~~~text
   EXPECTED    TF-IDF    MiniLM  Combined Soft Voting
6       ham      spam  smishing  smishing    smishing
Soft Voting: 7 / 10
~~~

Cell 34

~~~text
Accuracy: 0.9706896551724138
Macro F1: 0.9068293945577727
              precision    recall  f1-score   support
         ham       0.98      1.00      0.99       967
    smishing       0.93      0.92      0.92       106
        spam       0.88      0.75      0.81        87
    accuracy                           0.97      1160
   macro avg       0.93      0.89      0.91      1160
weighted avg       0.97      0.97      0.97      1160
~~~

#### Saved metrics from balanced_dataset_test.ipynb

[Original notebook][balanced]

Cell 1

~~~text
spam        1448
smishing    1448
ham         1448
spam        33.333333
smishing    33.333333
ham         33.333333
~~~

Cell 2

~~~text
TEXT     0
LABEL    0
URL      0
EMAIL    0
PHONE    0
~~~

Cell 3

~~~text
Total records: 4344
Duplicate messages: 0
Conflicting groups: 0
Conflicting records: 0
~~~

Cell 4

~~~text
ham                            61   1387
smishing                     1400     48
spam                         1344    104
~~~

Cell 6

~~~text
Cross-dataset conflicting message groups: 0
~~~

Cell 7

~~~text
URL          0    1
ham       1446    2
smishing   754  694
spam      1383   65
URL           0      1
ham       0.999  0.001
smishing  0.521  0.479
spam      0.955  0.045
~~~

Cell 8

~~~text
ham         4895
smishing    1928
spam        1779
~~~

Cell 9

~~~text
Dataset shape: (8602, 4)
Conflicting groups: 0
ham             61      4834
smishing      1400       528
spam          1344       435
~~~

Cell 11

~~~text
Original training set: 4637
Expanded training set: 7442
Common test set: 1160
          Original Training  Expanded Training  Common Test
ham                    3867               3928          967
smishing                422               1822          106
spam                    348               1692           87
~~~

Cell 12

~~~text
Overlapping messages: 0
~~~

Cell 14

~~~text
original (4637, 384) Time: 20.82
expanded (7442, 384) Time: 5.84
test (1160, 384) Time: 0.83
~~~

Cell 16

~~~text
Training time: 3.49 seconds
Training time: 6.44 seconds
~~~

Cell 17

~~~text
0  original       TF-IDF    0.9733    0.9104      0.9990       0.7586
1  original       MiniLM    0.9422    0.8524      0.9628       0.7931
2  original     Combined    0.9716    0.9092      0.9969       0.7471
3  original  Soft Voting    0.9707    0.9068      0.9969       0.7471
4  expanded       TF-IDF    0.9819    0.9387      0.9979       0.8506
5  expanded       MiniLM    0.9362    0.8499      0.9483       0.8621
6  expanded     Combined    0.9810    0.9433      0.9928       0.8851
7  expanded  Soft Voting    0.9741    0.9235      0.9897       0.8506
   SMISHING RECALL
0           0.9151
1           0.8774
2           0.9245
3           0.9151
4           0.9434
5           0.8868
6           0.9528
7           0.9340
~~~

Cell 19

~~~text
0     TFIDF         4         5            1
1    MiniLM         7         6           -1
2  Combined         6         6            0
3    Voting         7         5           -2
~~~

#### Saved metrics from minilm_finetuning.ipynb

[Original notebook][finetune]

Cell 1

~~~text
Dataset shape: (8602, 4)
ham         4895
smishing    1928
spam        1779
~~~

Cell 2

~~~text
Training: 6697
Validation: 745
Testing: 1160
ham        3535         393   967
smishing   1639         183   106
spam       1523         169    87
~~~

Cell 3

~~~text
Hidden dimensions: 384
Total parameters: 22,713,216
~~~

Cell 6

~~~text
Training batches: 210
Validation batches: 24
Testing batches: 37
~~~

Cell 8

~~~text
Total trainable parameters: 22,714,371
~~~

Cell 10

~~~text
ham 0.6315
spam 1.4657
smishing 1.362
~~~

Cell 11

~~~text
Epochs: 5
Total training steps: 1050
Warmup steps: 105
~~~

Cell 14

~~~text
EPOCH 1/5
Training loss: 0.5374
Validation loss: 0.1481
Training Macro F1: 0.7833
Validation Macro F1: 0.9486
Validation accuracy: 0.9597
Epoch time: 66.71 seconds
EPOCH 2/5
Training loss: 0.1527
Validation loss: 0.0698
Training Macro F1: 0.9485
Validation Macro F1: 0.9838
Validation accuracy: 0.9866
Epoch time: 62.89 seconds
EPOCH 3/5
Training loss: 0.0948
Validation loss: 0.0621
Training Macro F1: 0.9708
Validation Macro F1: 0.9805
Validation accuracy: 0.9839
Epoch time: 61.76 seconds
EPOCH 4/5
Training loss: 0.0689
Validation loss: 0.0583
Training Macro F1: 0.9785
Validation Macro F1: 0.9818
Validation accuracy: 0.9852
Epoch time: 57.53 seconds
EPOCH 5/5
Training loss: 0.0536
Validation loss: 0.0548
Training Macro F1: 0.9842
Validation Macro F1: 0.9818
Validation accuracy: 0.9852
Epoch time: 58.79 seconds
Best epoch: 2
Best validation Macro F1: 0.9838241935889173
   EPOCH  TRAIN LOSS  VAL LOSS  TRAIN F1  VAL F1  VAL ACCURACY
0      1      0.5374    0.1481    0.7833  0.9486        0.9597
1      2      0.1527    0.0698    0.9485  0.9838        0.9866
2      3      0.0948    0.0621    0.9708  0.9805        0.9839
3      4      0.0689    0.0583    0.9785  0.9818        0.9852
4      5      0.0536    0.0548    0.9842  0.9818        0.9852
~~~

Cell 15

~~~text
Test loss: 0.1316
Accuracy: 0.978448275862069
Macro F1: 0.934078135596503
              precision    recall  f1-score   support
         ham     0.9948    0.9907    0.9927       967
        spam     0.8837    0.8736    0.8786        87
    smishing     0.9099    0.9528    0.9309       106
    accuracy                         0.9784      1160
   macro avg     0.9295    0.9390    0.9341      1160
weighted avg     0.9787    0.9784    0.9785      1160
Actual ham                 958               5                   4
Actual spam                  5              76                   6
Actual smishing              0               5                 101
~~~

#### Saved metrics from smishguard_evaluation.ipynb

[Original notebook][manual]

Cell 2

~~~text
Total messages: 8602
Previously held-out messages: 1160
ham             3928    967
smishing        1822    106
spam            1692     87
~~~

Cell 3

~~~text
Feature matrix: (8602, 111534)
Messages with near-duplicates: 3294
~~~

Cell 4

~~~text
Total messages: 8602
Total template families: 5991
Single-message families: 5308
Multi-message families: 683
Largest family: 35
1090                       35
5358                       33
5329                       30
398                        30
88                         30
204                        28
5325                       26
917                        26
4193                       26
583                        24
~~~

Cell 5

~~~text
Total messages: 150
Unique template families: 150
Previously held-out messages: 150
smishing    50
spam        50
ham         50
~~~

Cell 7

~~~text
Total messages: 150
Already reviewed: 2
Remaining: 148
~~~

Cell 8

~~~text
Total messages: 150
Unique template families: 150
Text impressions completed: 2
unverified    150
~~~

Cell 10

~~~text
Total messages: 150
Reviewed: 41
Remaining: 109
Next question: 42
~~~

#### Saved metrics from email_dataset_collection.ipynb

[Original notebook][email]

Cell 1

~~~text
Total messages: 35062
Total threads: 33741
~~~

Cell 3

~~~text
Total category records: 4022
Unique emails: 4022
Unique threads: 3912
Overlapping category records: 0
~~~

Cell 19

~~~text
Retrieved 10/99
Retrieved 20/99
Retrieved 30/99
Retrieved 40/99
Retrieved 50/99
Retrieved 60/99
Retrieved 70/99
Retrieved 80/99
Retrieved 90/99
Retrieved 99/99
Successfully retrieved: 97
Failed: 2
Potentially sensitive: 4
Usable candidates: 92
CATEGORY_UPDATES       24
CATEGORY_PROMOTIONS    20
SPAM                   18
CATEGORY_PERSONAL      11
CATEGORY_SOCIAL        10
count      92.00
mean      355.15
std       511.70
min         1.00
25%        54.00
50%       201.00
75%       403.75
max      3038.00
Total time: 12.08 seconds
~~~

Cell 20

~~~text
Processed 5/92
Processed 10/92
Processed 15/92
Processed 20/92
Processed 25/92
Processed 30/92
Processed 35/92
Processed 40/92
Processed 45/92
Processed 50/92
Processed 55/92
Processed 60/92
Processed 65/92
Processed 70/92
Processed 75/92
Processed 80/92
Processed 85/92
Processed 90/92
Processed 92/92
length_rejected        52
candidate              27
no_suitable_passage    10
processing_error        2
invalid_selection       1
CATEGORY_UPDATES       10
SPAM                    5
CATEGORY_PERSONAL       4
CATEGORY_PROMOTIONS     4
CATEGORY_SOCIAL         2
count    27.00000
mean     34.37037
std      15.06945
min       6.00000
25%      23.00000
50%      34.00000
75%      44.50000
max      60.00000
Total time: 386.35 seconds
~~~

Cell 21

~~~text
Total extracted candidates: 27
pending    27
pending    27
CATEGORY_UPDATES       10
SPAM                    5
CATEGORY_PERSONAL       4
CATEGORY_PROMOTIONS     4
CATEGORY_SOCIAL         2
~~~

Cell 23

~~~text
Approved email samples: 23
~~~

#### Saved metrics from hierarchical_classifier.ipynb

[Original notebook][hier]

Cell 2

~~~text
Total cleaned messages: 5797
ham         4834
smishing     528
spam         435
ham        4834
non_ham     963
smishing    528
spam        435
~~~

Cell 3

~~~text
Total messages: 5797
Unique template groups: 5254
Single-message groups: 4965
Multi-message groups: 289
Largest group: 14
count    5254.0
mean        1.1
std         0.6
min         1.0
25%         1.0
50%         1.0
75%         1.0
max        14.0
~~~

Cell 4

~~~text
Training messages: 4638
Testing messages: 1159
Overlapping template groups: 0
ham        3867   967
smishing    423   105
spam        348    87
~~~

Cell 5

~~~text
ACCURACY                        0.9802                0.9810
MACRO_F1                        0.9322                0.9351
MACRO_PRECISION                 0.9362                0.9382
MACRO_RECALL                    0.9282                0.9341
HAM_RECALL                      0.9969                0.9969
SPAM_RECALL                     0.8736                0.9195
SMISHING_RECALL                 0.9143                0.8857
SMISHING_AS_HAM                 0.0000                0.0000
SMISHING_AS_SPAM                9.0000               12.0000
HAM_FALSE_ALARMS                3.0000                3.0000
              precision    recall  f1-score   support
         ham     0.9938    0.9969    0.9954       967
        spam     0.8736    0.8736    0.8736        87
    smishing     0.9412    0.9143    0.9275       105
    accuracy                         0.9802      1159
   macro avg     0.9362    0.9282    0.9322      1159
weighted avg     0.9800    0.9802    0.9801      1159
              precision    recall  f1-score   support
         ham     0.9948    0.9969    0.9959       967
        spam     0.8511    0.9195    0.8840        87
    smishing     0.9688    0.8857    0.9254       105
    accuracy                         0.9810      1159
   macro avg     0.9382    0.9341    0.9351      1159
weighted avg     0.9817    0.9810    0.9811      1159
              precision    recall  f1-score   support
         ham     0.9948    0.9969    0.9959       967
     non_ham     0.9842    0.9740    0.9791       192
    accuracy                         0.9931      1159
   macro avg     0.9895    0.9854    0.9875      1159
weighted avg     0.9931    0.9931    0.9931      1159
              precision    recall  f1-score   support
    smishing     0.9789    0.8857    0.9300       105
        spam     0.8763    0.9770    0.9239        87
    accuracy                         0.9271       192
   macro avg     0.9276    0.9314    0.9270       192
weighted avg     0.9324    0.9271    0.9272       192
~~~

Cell 6

~~~text
288           0.2918
1744          0.4892
1942          0.4948
2109          0.3513
3326          0.1603
3509          0.4374
4193          0.4285
4363          0.1394
4474          0.1962
4664          0.2735
5243          0.4833
5694          0.3220
Total missed smishing: 12
count    12.000000
mean      0.338985
std       0.129500
min       0.139421
25%       0.254205
50%       0.336670
75%       0.448895
max       0.494777
~~~

Cell 16

~~~text
Total tests: 8
Passed: 8
Failed: 0
~~~

Cell 18

~~~text
Total tests: 10
Passed: 10
Failed: 0
~~~

Cell 20

~~~text
SMS dataset: 5797
Training messages: 4638
Testing messages: 1159
~~~

Cell 22

~~~text
Approved emails: 23
SMS training samples: 4638
Email samples added: 19
Augmented training samples: 4657
Testing samples: 1159
ham           3867            3872
smishing       423             423
spam           348             362
~~~

Cell 23

~~~text
ACCURACY                      0.9802            0.9810
MACRO_F1                      0.9322            0.9351
MACRO_PRECISION               0.9362            0.9382
MACRO_RECALL                  0.9282            0.9341
HAM_RECALL                    0.9969            0.9969
SPAM_RECALL                   0.8736            0.9195
SMISHING_RECALL               0.9143            0.8857
SMISHING_AS_HAM               0.0000            0.0000
SMISHING_AS_SPAM              9.0000           12.0000
HAM_FALSE_ALARMS              3.0000            3.0000
ACCURACY                          0.9793                0.9827
MACRO_F1                          0.9298                0.9419
MACRO_PRECISION                   0.9354                0.9446
MACRO_RECALL                      0.9244                0.9404
HAM_RECALL                        0.9969                0.9969
SPAM_RECALL                       0.8621                0.9195
SMISHING_RECALL                   0.9143                0.9048
SMISHING_AS_HAM                   0.0000                0.0000
SMISHING_AS_SPAM                  9.0000               10.0000
HAM_FALSE_ALARMS                  3.0000                3.0000
ACCURACY                             -0.0009                    0.0017
MACRO_F1                             -0.0023                    0.0068
MACRO_PRECISION                      -0.0008                    0.0064
MACRO_RECALL                         -0.0038                    0.0063
HAM_RECALL                            0.0000                    0.0000
SPAM_RECALL                          -0.0115                    0.0000
SMISHING_RECALL                       0.0000                    0.0190
SMISHING_AS_HAM                       0.0000                    0.0000
SMISHING_AS_SPAM                      0.0000                   -2.0000
HAM_FALSE_ALARMS                      0.0000                    0.0000
Email samples added: 19
Test messages: 1159
~~~

#### Saved metrics from smishguard_evaluation_v1.ipynb

[Original notebook][v1]

Cell 6

~~~text
Total tests: 36
Passed: 36
Failed: 0
~~~


#### Additional metrics from figures and case logs

Confusion matrices below give actual rows and predicted columns in ham, spam, smishing order. Cross-validation rows are pooled out-of-fold predictions, so their arithmetic need not equal the notebook's mean fold scores. [Dataset analysis figures][analysis-nb] · [Grouped model figures][hier]

| Run | Evaluation | Matrix | Smishing caught | Missed | Ham false alarms |
|---|---|---|---:|---:|---:|
| Original multinomial NB | 1,160 holdout | `[[967,0,0],[77,6,4],[46,1,59]]` | 59/106 | 47 | 0/967 |
| Equal-prior NB | 4,637 training CV | `[[3865,0,2],[140,165,43],[44,24,354]]` | 354/422 | 68 | 2/3867 |
| Complement NB | 4,637 training CV | `[[3865,1,1],[131,172,45],[43,22,357]]` | 357/422 | 65 | 2/3867 |
| Balanced logistic regression | 4,637 training CV | `[[3835,23,9],[28,276,44],[1,40,381]]` | 381/422 | 41 | 32/3867 |
| Balanced logistic regression with URL feature | 4,637 training CV | `[[3824,33,10],[32,274,42],[5,39,378]]` | 378/422 | 44 | 43/3867 |
| Word + character TF-IDF | 4,637 training CV | `[[3851,12,4],[31,279,38],[5,36,381]]` | 381/422 | 41 | 16/3867 |
| Grouped direct SMS | 1,159 holdout | `[[964,2,1],[6,76,5],[0,9,96]]` | 96/105 | 9 | 3/967 |
| Grouped two-stage SMS | 1,159 holdout | `[[964,2,1],[5,80,2],[0,12,93]]` | 93/105 | 12 | 3/967 |

The word n-gram cross-validation ablation, in accuracy / macro F1 / macro recall order, recorded (1,1) **0.966141 / 0.891349 / 0.895487**, (1,2) **0.968727 / 0.895916 / 0.895419**, and (1,3) **0.968727 / 0.895256 / 0.895967**. Two saved runs of nominally similar word logistic regression report macro F1 **0.895256** and **0.895916**; they are retained as distinct notebook outputs. [Dataset analysis, cells 70, 72 and 78][analysis-nb]

Counts inferred from the reported recall and support are marked as such. On the 1,160 holdout, original TF-IDF, MiniLM, Combined and Voting caught **97, 93, 98, 97** of 106 smishing, and wrongly flagged **1, 36, 3, 3** of 967 ham. Expanded TF-IDF, MiniLM, Combined and Voting caught **100, 94, 101, 99** of 106 smishing and wrongly flagged **2, 50, 7, 10** of 967 ham. Fine-tuning caught **101/106**, missed **5**, and flagged **9/967** ham, including **4** as smishing. Epoch wall times were **66.71, 62.89, 61.76, 57.53, 58.79 seconds**, in order. [Balanced expansion, saved cell 17][balanced] · [Fine-tuning, saved cells 14-15][finetune]

#### Next synthetic diagnostic cases

Provider evidence in these cases is simulated or offline. The source reports the system risk and communication category, with no separate provider verdict column. [Scenario log][scenarios]

| Scenario | Intended category and risk | Text label | Links / comparisons | Observed category and risk | Result |
|---|---|---|---|---|---|
| familiar sender otp request | None / high_risk, suspicious | ham | 0 / 0 | account_notification / high_risk | Pass |
| first contact otp warning | account_notification / no_strong_indicators, insufficient_evidence | ham | 0 / 0 | account_notification / no_strong_indicators | Pass |
| subscribed promotion | promotion / no_strong_indicators | spam | 0 / 0 | promotion / no_strong_indicators | Pass |
| unknown promotion | promotion / no_strong_indicators, insufficient_evidence | spam | 0 / 0 | promotion / no_strong_indicators | Pass |
| no link code request | None / high_risk, suspicious | smishing | 0 / 0 | account_notification / high_risk | Pass |
| no link pin request | None / high_risk, suspicious | smishing | 0 / 0 | account_notification / high_risk | Pass |
| never share pin | None / no_strong_indicators, insufficient_evidence | smishing | 0 / 0 | account_notification / no_strong_indicators | Pass |
| obfuscated delivery link | None / suspicious, high_risk, insufficient_evidence | ham | 1 / 0 | account_notification / suspicious | Pass |
| punctuation only | unknown / insufficient_evidence | ham | 0 / 0 | unknown / insufficient_evidence | Pass |
| synthetic cloned login | None / high_risk, suspicious | smishing | 1 / 1 | account_notification / high_risk | Pass |
| synthetic reference login | None / no_strong_indicators, insufficient_evidence | smishing | 1 / 1 | account_notification / no_strong_indicators | Pass |
| unscanned destination | None / insufficient_evidence, suspicious | smishing | 1 / 0 | account_notification / insufficient_evidence | Pass |
| familiar history new link | None / suspicious, high_risk, insufficient_evidence | smishing | 1 / 0 | account_notification / suspicious | Pass |
| first account notice | account_notification / no_strong_indicators, insufficient_evidence | smishing | 0 / 0 | account_notification / no_strong_indicators | Pass |
| official looking unverified | None / insufficient_evidence, suspicious | smishing | 1 / 0 | account_notification / insufficient_evidence | Pass |
| lookalike brand domain | None / suspicious, high_risk, insufficient_evidence | smishing | 1 / 0 | account_notification / suspicious | Pass |
| subdomain impersonation | None / suspicious, high_risk | smishing | 1 / 0 | account_notification / suspicious | Pass |
| personal message | None / no_strong_indicators | ham | 0 / 0 | personal / no_strong_indicators | Pass |
| urgency without sensitive action | None / no_strong_indicators, insufficient_evidence | smishing | 0 / 0 | unknown / no_strong_indicators | Pass |
| sensitive request after promotions | None / high_risk, suspicious | smishing | 0 / 0 | account_notification / high_risk | Pass |

#### AI-authored challenge cases

Text, expected labels and IDs were defined in the challenge fixture. These local inference cases have no live URL verdict. [Saved case output][challenge]

| Case | Expected class | Text prediction | Policy category | Risk | Text match |
|---|---|---|---|---|---|
| 1 | ham | ham | unknown | no_strong_indicators | Yes |
| 2 | ham | ham | account_notification | no_strong_indicators | Yes |
| 3 | ham | smishing | account_notification | no_strong_indicators | No |
| 4 | ham | ham | unknown | no_strong_indicators | Yes |
| 5 | ham | ham | personal | no_strong_indicators | Yes |
| 6 | ham | ham | account_notification | no_strong_indicators | Yes |
| 7 | ham | ham | account_notification | no_strong_indicators | Yes |
| 8 | ham | ham | personal | no_strong_indicators | Yes |
| 9 | ham | ham | account_notification | no_strong_indicators | Yes |
| 10 | ham | ham | unknown | no_strong_indicators | Yes |
| 11 | spam | spam | promotion | no_strong_indicators | Yes |
| 12 | spam | spam | promotion | no_strong_indicators | Yes |
| 13 | spam | smishing | promotion | no_strong_indicators | No |
| 14 | spam | spam | promotion | no_strong_indicators | Yes |
| 15 | spam | spam | unknown | no_strong_indicators | Yes |
| 16 | spam | spam | promotion | no_strong_indicators | Yes |
| 17 | spam | spam | promotion | no_strong_indicators | Yes |
| 18 | spam | ham | unknown | no_strong_indicators | No |
| 19 | spam | spam | promotion | no_strong_indicators | Yes |
| 20 | spam | spam | unknown | no_strong_indicators | Yes |
| 21 | smishing | ham | account_notification | high_risk | No |
| 22 | smishing | smishing | account_notification | high_risk | Yes |
| 23 | smishing | smishing | account_notification | insufficient_evidence | Yes |
| 24 | smishing | spam | account_notification | suspicious | No |
| 25 | smishing | ham | personal | suspicious | No |
| 26 | smishing | ham | account_notification | suspicious | No |
| 27 | smishing | smishing | account_notification | suspicious | Yes |
| 28 | smishing | ham | account_notification | no_strong_indicators | No |
| 29 | smishing | ham | unknown | suspicious | No |
| 30 | smishing | ham | unknown | suspicious | No |

## 4. Architecture, data and feature history

- **Original and submission.** SMS preprocessing and weighted text scores ran locally. URL extraction and validation led to a separate provider path, which could return redirect, domain and captured HTML evidence. Supplied HTML analysis recognized password, code and payment fields and cross-domain forms. The original pickle benchmark and the portable JSON package are separate recorded runs. Package scores are uncalibrated. [Original repository README][old] · [Submission README][submission-readme]
- **Next.** The foundation JSON model remained the learned predictor. Next added a local SQLite history with earlier-only time filtering, normalization, bounded retrieval and deletion, and a curated reference registry. Reference comparison inspected stored markup and form/script differences. DemoBank had paired HTML fixtures. History and brand references informed evidence without authenticating the sender. 0.3.0 disabled the hosted inference adapter and kept remote URL scanning separate and opt-in. [Next provenance][next-provenance] · [Changelog][changes]
- **Notebook datasets and features.** The 10,191-row generated-content source used for the first line and the 5,971-row Mishra/Soni corpus used for the later line have different class balances and audit histories. The 4,344-row balanced artifact fed a separate 8,602-row expansion after deduplication. The analysis used token and character n-grams, TF-IDF, raw and adjusted-prior NB, Complement NB, and class-balanced logistic regression. Frozen MiniLM kept the pretrained encoder fixed, combined models concatenated text and embedding features, and soft voting averaged classifier probabilities. Full fine-tuning trained the encoder and head. The grouped split kept template families on one side of the holdout. [Next provenance][next-provenance] · [Analysis][analysis-nb] · [Expansion][balanced] · [Fine-tuning][finetune]
- **Manual review.** The manual study drew 150 items from the earlier holdout, one per template family and 50 per dataset class. The first CSV retains 17 reviewed labels (6 ham, 8 spam, 3 smishing) and 133 blanks. The later CSV records 22 legitimate-looking, 26 promotional-looking, 17 scam-looking and one suspicious-needs-context impression, leaving 84 blank. All 150 verified labels are blank. The notebook's stop at 66 matches the later file. Neither impression labels nor unfinished review establish independent ground truth. [Manual-review notebook][manual]
- **Email pilot.** The mailbox collection logged 35,062 messages/33,741 threads at inventory and 4,022 unique category records/3,912 threads in the selection. Of 99 targeted retrievals, 97 succeeded and 2 failed. Screening marked 4 potentially sensitive and retained 92 usable candidates at that stage. Passage processing yielded **27** review candidates; the review approved **23**; deduplication/eligibility left **19** actually added to training (5 ham, 14 spam, zero smishing). This was a local cross-medium training pilot, with a fixed SMS-only test and no claim of independent email detection accuracy. The notebook records an export error in one path and the separate hierarchy notebook records the successful augmentation. [Email notebook][email] · [Hierarchical notebook][hier]
- **V1 to V4.** The later base app used TF-IDF cosine against page sections, surfacing the highest and top five matches as explanatory evidence. V1 exposed recipient expectation and exercised priority rules. V2 combined observed message actions, signals, sender context and history with page-action matching. V3 let a compatible login prerequisite explain some apparent action differences and used stronger semantic agreement in its legitimacy rule. V4 used multi-scale MiniLM chunk comparisons and scored coverage across message chunks. The saved scorer uses cosine cutoffs 0.75/0.55/0.40 and support weights 1/0.5/0.25, then coverage cutoffs 0.75/0.40/0.15 for 3/2/1 points. It distinguishes unavailable content from a completed comparison. [Base README][later-readme] · [V3 engine][v3-engine] · [V4 scorer][semantic]
- **Two V4 policy states.** The case logs describe an earlier points policy with spam threshold 4, legitimacy threshold 5, and a zero-agreement override. The saved newer engine has legitimacy threshold 4, spam 3, smishing 4, strong smishing 6. It scores promotion and opt-out signals, new sensitive behavior, independent page requests and unavailability, and adds one smishing point for zero semantic agreement. It also records content verification separately. Those constants describe saved code; case results below describe the run that produced each result. [Architecture chat][architecture] · [Saved V4 engine][v4-engine]

## 5. Case-by-case app and demo results

| Case and evidence type | Expected or intended result | Text prediction and page evidence | Independent security evidence | Final result and assessment |
|---|---|---|---|---|
| Package fixture, simulated landing page | Demonstrate a suspicious workflow offline | Demo message enters text classification; supplied HTML includes password, code and card fields and a cross-domain form | Synthetic provider finding marked malicious | The integrated application displayed the simulated evidence and passed package checks. [Submission README][submission-readme] |
| Next DemoBank KYC clone, synthetic | Flag the lookalike and sensitive request despite prior sender context | Synthetic prior history and a paired reference enable page/form comparison | Mocked provider and fixture evidence | Policy produced the expected warning in offline tests. This measures the fixture workflow. [Scenarios][scenarios] |
| V1 tests, synthetic | Legitimate conversation, promotional message and bank warnings should take different policy paths; nonexistent or multiple URLs should retain uncertainty as appropriate | Tests exercised mocked inputs and threat precedence; per-case data is in the saved V1 output | Simulated | 36/36 assertions passed. [V1 evaluation][v1] |
| Recipient/action cases, synthetic | Recognize compatible actions and flag unexplained sensitive requests | Simulated history and page actions tested changed contexts | Fixture evidence | 8/8 website-action and 10/10 composed cases passed. [Hierarchical notebook][hier] |
| 222 RSVP, V3, reported live | Spam according to the recipient | Text predicted Smishing. V3 gave +2 for recognized sender and +2 for expected communication when selected, +1 for a no-threat provider verdict, and +3 semantic points only at the strong agreement gate. A compatible login can add explanatory evidence without points. The precise V3 screenshot score and final label are unavailable; the code and investigation notebook preserve the version-specific logic and comparison results. | Provider/security and communication are separate; exact V3 screenshot fields unavailable | Exact V3 verdict not independently recoverable. [V3 engine][v3-engine] · [URL notebook][url-nb] |
| 222 RSVP, V4, reported live | Spam | Smishing initially; the chat records final Likely Spam. V4 can award graded semantic points; the exact per-policy point distribution for this RSVP is unavailable in the accessible chat turns. The stand-alone URL notebook measured the semantic runs listed in §3. | An inconclusive security assessment can coexist with Likely Spam when the destination has not been independently authenticated | Matched the expected communication category. [Architecture chat][architecture] |
| Tinder account settings, first V4 attempt | Likely Spam | Smishing initially. Known sender +2; expected +2; repeats +2 spam; frequent sender +2 spam. Page comparison unavailable, 0 added, legitimacy 4/7, spam 4/9. Independent notebook review was described as showing Tinder's generic Spanish homepage, with no verified account-settings content. | URLScan reported no threat detected | **Inconclusive**. Missed the intended label. [Architecture chat][architecture] |
| Tinder, later V4 run | Likely Spam | Smishing initially. Partial agreement +2, total legitimacy 6/7 and spam 4/9. The exact matching page chunks were not reported. | URLScan no threat detected; the independent app security assessment was described as inconclusive | **Likely Spam**, as expected. This run demonstrates comparison available, with no verified rerun of the missing-comparison fallback in isolation. [Architecture chat][architecture] |
| Gap Factory, latest demonstrated V4 run | Expected promotional spam in the chat assessment | NLP Smishing. URLScan-derived HTML carried the brand and the exact “up to 75% off” offer, with partial support for winter apparel. The extra 25% and coupon code were not evidenced in the extraction. Completed scorer returned 0. Recognized +2 and expected +2; repeats +2 and frequent sender +2; no points from preference, semantic agreement or NLP spam. | Independent provider verdict was not reported in the pasted extraction. An investigation display recorded a JSON error alongside a completed semantic process. | **Possible Smishing**, with the zero-agreement rule taking priority. This missed the expected promotional category. [Pasted output and preceding interpretation][architecture] |

The independent RSVP investigation had 619 characters in one comparison and 28 chunks in the other. The first four best matches were 0.6050, 0.8253, 0.3082, 0.3571 (mean 0.5239). The multi-scale run saved 0.8374, 0.9781, 0.3819, 0.5156 (mean 0.6782, median 0.6765, max 0.9781). Those are notebook measurements. Their existence alone cannot establish the points a particular V3/V4 dashboard awarded. [URL investigation notebook][url-nb]

The Gap Factory follow-up proposed combining exact brand and numeric matches, TF-IDF, embedding similarity and claim-level support, and treating zero support differently from explicit contradiction. The discussed **6/7 legitimacy, 4/9 spam, Likely Spam** result is a manual counterfactual. Boilerplate, chunk aggregation and exact-number handling were candidate explanations for the zero. Per-chunk records sufficient to identify the cause were not available. [Architecture chat][architecture]

### Case-level text-only notebook tests

The balanced-expansion notebook reused these ten hand-picked inputs in each configuration. Each tuple gives the predictions for TF-IDF, frozen MiniLM, Combined and Voting in that order. Neither page inspection nor an independent URL verdict was part of these runs. [Balanced expansion, saved cells 18–19][balanced]

| Case | Expected | Original SMS training | Expanded SMS training |
|---:|---|---|---|
| 1 | spam | ham / spam / spam / spam | ham / spam / spam / spam |
| 2 | smishing | ham / smishing / smishing / smishing | smishing / smishing / smishing / smishing |
| 3 | spam | ham / ham / ham / ham | ham / ham / ham / ham |
| 4 | spam | ham / ham / ham / ham | ham / smishing / ham / ham |
| 5 | smishing | smishing / smishing / smishing / smishing | smishing / smishing / smishing / smishing |
| 6 | smishing | smishing / smishing / smishing / smishing | smishing / smishing / smishing / smishing |
| 7 | ham | spam / smishing / smishing / smishing | ham / smishing / ham / smishing |
| 8 | ham | ham / ham / ham / ham | ham / ham / ham / ham |
| 9 | ham | smishing / ham / spam / ham | smishing / ham / smishing / smishing |
| 10 | ham | ham / ham / ham / ham | smishing / smishing / smishing / smishing |

The grouped notebook's separate 12-example demonstration matched 10 expected text labels. Case 2 was spam called ham and case 10 was ham called smishing. The gate's non-ham scores by example were 0.0827, 0.4326, 0.8012, 0.6692, 0.6249, 0.4901, 0.5973, 0.4429, 0.8979, 0.5277, 0.5458 and 0.1193. The seven routed examples (3, 4, 5, 7, 9, 10 and 11) had second-stage smishing scores of 0.6183, 0.7447, 0.6874, 0.6968, 0.7253, 0.6290 and 0.1846. No second-stage score was reported for messages stopped by the first gate. [Hierarchical notebook, saved cell 7][hier]

## 6. Artifacts, reproducibility and final checkpoint

| Artifact or version | Verified on disk and recorded entry point |
|---|---|
| Original checkout | `smishguard-previous` has local Git commits `c53faf3` and `419ee20`, an original pickle model and separate Next tree. The original README documents `python -m streamlit run app/app.py`, `python -m models.train_classifier`, and `python -m unittest discover -s tests`. [Original README][old] |
| December Team 5 system | `submission/AIT626_Team5_sys.zip` contains `SmishGuard_Team5/`, a trained JSON, original/curated/split datasets, reports, fixture demo, tests and checksum manifest. From the extracted directory with dependencies installed, use `python -m streamlit run app/app.py`, `python -m smishguard.cli --demo`, or `python -B -m unittest discover -s tests -v`. Training instructions are in the included README. Packaging and extraction were verified. Submission receipt was unavailable. [Submission README][submission-readme] · [Verification][submission-verify] |
| Next starter and fixes | `SmishGuard_Next_Starter.zip`, an extracted starter, and `SmishGuard_Next_Fixes.bundle` are available. The bundle advertises main at `0e80c8df9adcd0f80fe1efe1f2d2e7c48adca888`. The Next local model hash matched the submission JSON. From `smishguard-next`, the chat's Windows command is `..\venv\Scripts\python.exe -m streamlit run app/app.py --server.address 127.0.0.1 --server.port 8503`. Use **Local NLP model**. The local docs include `python -m foundation.train`, `python -B -m unittest discover -s tests -v`, and `python -B scripts/evaluate_scenarios.py`. [Production chat][production] · [Next guide][next-guide] |
| Notebooks | The workspace has `notebooks/01_data_cleaning.ipynb` and a Next code walkthrough in the starter tree. The later project folder holds `dataset_analysis.ipynb`, `Untitled.ipynb`, `minilm_test.ipynb`, `balanced_dataset_test.ipynb`, `minilm_finetuning.ipynb`, `smishguard_evaluation.ipynb`, `smishguard_evaluation_v1.ipynb`, `email_dataset_collection.ipynb`, `hierarchical_classifier.ipynb` and `urlInvestigation.ipynb`. Saved outputs were read without executing cells. |
| Later standalone code | Base `app.py` and `app_v1.py` through `app_v4.py`, corresponding engines, the hierarchical loader and model banks, URL investigator, context/history/action helpers, baseline and V4 semantic comparators, and V4 backups are present. From the later folder in its configured environment the saved instructions use `python -m streamlit run app.py` for the base and `python -m streamlit run app_v4.py` for V4. The versioned files are local; no deployment receipt was found. [Standalone README][later-readme] · [V4 chat instructions][architecture] |
| Later ZIP and presentation | `SmishGuard_Working_System.zip` in the later folder contains the base app and joblib model, and its manifest does not include V1–V4. It is distinct from the Dec. 1 submission ZIP. The workspace also has a refreshed evaluation presentation and its offline challenge results. [Challenge results][challenge] |

### Source coverage checklist

| Source | Reviewed and used | Access gap |
|---|---|---|
| [Verify Repository Match][repo-chat] | Five available turns. Team identity, no assigned presentation roles, working-system handoff. Cross-checked archive and extraction log. | Earlier history beyond the five returned turns, original verification conversation details, and original embedded presentation/attachments were unavailable via the chat reader. |
| [Production Improvements Review][production] | Five available turns. Bundled dataset, Naive Bayes, train/evaluate distinction and run instructions. Cross-checked Next changelog, verification, code and local checkout. | Earlier design discussion and attachments were not exposed. |
| [Discuss SmishGuard Architecture][architecture] | Five available turns. Original report brief, Tinder attempts, Gap Factory full pasted extraction and policy discussion. Cross-checked later source, saved notebook runs and exported metrics. | Eight referenced screenshots were omitted (six Tinder notebook screenshots, one Tinder rerun screenshot, and one Gap Factory screenshot). Earlier transcript pages and the 222 V3/V4 screenshots and points were unavailable. The chat reader returned no pagination cursor. The browser's read-only chat view was signed out, and computer use stopped when the existing browser URL could not be verified. |
| Local copies and archives | Both proposal drafts, Nov. 18 progress PDF, workspace and later notebooks, source/reports, challenge outputs, submission archive contents, later archive contents, Git snapshot history, and bundle head were reviewed as relevant. | A current remote match, course submission receipt, independent live deployment record, and any runs only in earlier inaccessible chat turns could not be confirmed. |

### Final checkpoint

The record ends with the demonstrated Gap Factory run. Its landing page offered enough evidence to support the brand and headline discount, while the scorer returned zero and the earlier decision rule issued Possible Smishing. The saved newer V4 source shows policy changes, and the project record leaves their effect on that case open. Exact/factual comparison, multilingual support, independently labeled integrated evaluation, and a completed verified manual review remained unfinished or unevaluated in the recovered record. To close the remaining history gaps, please provide exports of the three full chats and the missing screenshots, especially the 222 V3/V4 decision panels and any later rerun explicitly tied to the newer V4 code.

[repo-chat]: https://chatgpt.com/c/6b0f910e-7110-83ea-a39d-237c78f5fb07
[production]: https://chatgpt.com/c/6b1045a1-5d28-83e9-89eb-be91030c4fa8
[architecture]: https://chatgpt.com/c/6b10ff19-0ff0-83ea-908b-f6621d280c8c
[proposal]: ../../Downloads/SmishGuard_AIT626_Project_Proposal.docx
[revision]: ../../Downloads/SmishGuard_Proposal_Revised.docx
[progress]: ../../Downloads/SmishGuard_Progress_Report_2026-11-18.pdf
[old]: smishguard-previous/README.md
[submission-eval]: submission/SmishGuard_Team5/outputs/metrics/evaluation.json
[submission-readme]: submission/SmishGuard_Team5/README.txt
[submission-verify]: submission/SmishGuard_Team5/VERIFICATION.txt
[package-log]: submission/extracted_package_test.log
[starter]: SmishGuard_Next_Starter/smishguard-next/PROVENANCE.md
[changes]: smishguard-next/CHANGELOG.md
[next-verify]: smishguard-next/reports/verification.json
[next-test]: smishguard-next/reports/test_results.txt
[next-provenance]: smishguard-next/PROVENANCE.md
[next-guide]: smishguard-next/README.md
[scenarios]: smishguard-next/reports/scenario_evaluation.json
[challenge]: outputs/presentation_refresh/challenge_results.json
[challenge-baselines]: outputs/presentation_refresh/baseline_comparison.json
[analysis-nb]: ../SmishGuard/smishguard/dataset_analysis.ipynb
[untitled]: ../SmishGuard/smishguard/Untitled.ipynb
[frozen]: ../SmishGuard/smishguard/minilm_test.ipynb
[balanced]: ../SmishGuard/smishguard/balanced_dataset_test.ipynb
[finetune]: ../SmishGuard/smishguard/minilm_finetuning.ipynb
[manual]: ../SmishGuard/smishguard/smishguard_evaluation.ipynb
[v1]: ../SmishGuard/smishguard/smishguard_evaluation_v1.ipynb
[hier]: ../SmishGuard/smishguard/hierarchical_classifier.ipynb
[email]: ../SmishGuard/smishguard/email_dataset_collection.ipynb
[later-readme]: ../SmishGuard/smishguard/README.md
[v3-engine]: ../SmishGuard/smishguard/engine_v3.py
[v4-engine]: ../SmishGuard/smishguard/engine_v4.py
[semantic]: ../SmishGuard/smishguard/semantic_comparison_v4.py
[url-nb]: ../SmishGuard/smishguard/urlInvestigation.ipynb
[model-csv]: ../SmishGuard/smishguard/hierarchical_models/model_comparison.csv

