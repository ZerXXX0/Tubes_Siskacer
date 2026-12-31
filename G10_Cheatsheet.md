# G10 Project Cheatsheet: Autoencoder vs Decision Tree, held-out Exploits

**One-line summary:** A Decision Tree beat a benign-only Autoencoder on almost everything (F1 0.893 vs 0.828, Exploits caught 96.1% vs 91.9%, 22x faster to train). The Autoencoder's only real advantage is that it needs no attack labels.

---

## 1. Setup

| Item | Value |
|---|---|
| Course / group | CII4K3, Group 10 |
| Assigned model | Autoencoder (AE), anomaly detection |
| Baseline | Decision Tree (DT), supervised, scikit-learn CART |
| Data set | UNSW-NB15, official partitions: train 175,341 rows, test 82,332 rows, 45 columns |
| Held-out attack (zero-day) | **Exploits**: removed from all training, tuning and threshold selection. It appears only in the test set (11,132 rows). |
| Task | **Task A only** (binary: normal vs attack). An AE gives an anomaly score, not an attack class, so Task B (multi-class) does not apply. |
| Hardware | CPU only: AMD Ryzen 5 7500F (6 cores / 12 threads), 32 GB RAM, no GPU |
| Software | Python 3.13, scikit-learn 1.9, PyTorch 2.15, seed 42 |

---

## 2. Data pipeline (know these numbers)

| Step | Rows | Note |
|---|---|---|
| Raw training file | 175,341 | 68.1% attacks in train, but only 55.1% in test |
| Drop duplicates (train only) | 107,740 | 67,601 duplicates removed. The check is done after dropping `id`, otherwise every row is unique. |
| Drop Exploits | 87,896 | the zero-day simulation |
| 80/20 stratified split (seed 42) | fit set 70,316 / validation 17,580 | fit set: 41,512 normal + 28,804 attack. Validation: 10,378 normal + 7,202 attack. |
| Test set | 82,332 | **not** deduplicated, kept intact. 37,000 normal, 34,200 other attacks, 11,132 Exploits. |

**Dropped columns**
- `id`: row number. The file is stored in class blocks, so `id` correlates 0.727 with `label` and would leak the file order.
- `stcpb`, `dtcpb`: random TCP starting sequence numbers. Over 99% of their non-zero values are unique, their correlation with the label is below 0.005, and they describe no behaviour.
- `label`, `attack_cat`: targets, not inputs.

**Features used:** **40** (3 categorical: `proto`, `service`, `state`; 37 numeric).
- Numeric: median imputation, then StandardScaler.
- Categorical: OneHotEncoder with `handle_unknown="ignore"`.
- **DT input = 190 columns.** Its preprocessor is fit on the full fit set (normal + attack).
- **AE input = 61 columns.** Its preprocessor is fit on the 41,512 normal rows only, and normal traffic uses fewer protocols and states.

**Leakage control:** preprocessors are fit on training rows only. The test set is never used for any choice of model, threshold or seed.

---

## 3. Models

### Autoencoder
- Architecture: **61 -> 128 -> 64 -> 16 -> 64 -> 128 -> 61**. Each hidden layer uses BatchNorm, LeakyReLU (0.1) and dropout 0.1.
- 35,277 parameters; stopped after 38 epochs.
- Trained on **normal traffic only** (41,512 rows). It never sees an attack while learning its weights.
- Training: AdamW (lr 1e-3, weight decay 1e-5), batch 512, MSE loss, at most 40 epochs.
  - The learning rate is halved after 2 epochs without improvement.
  - Early stopping after 6 epochs without improvement, measured on the 10,378 normal validation rows.
- Anomaly score = per-row reconstruction MSE. A row is flagged as an attack if score >= threshold.
- Tuning: 3 variants, chosen by validation ROC-AUC.

  | Variant | Validation ROC-AUC |
  |---|---|
  | **compact, k=16** (selected) | **0.763** |
  | medium, k=32 | 0.758 |
  | denoising, k=24 | 0.749 |

### Decision Tree
- Selected setting: **unlimited depth, min_samples_leaf 20, gini**. 1,725 nodes, validation F1 0.897.
- Five settings were compared by validation F1. All scored between 0.888 and 0.897.

### Imbalance and thresholds
- **DT:** no rebalancing, balanced class weights and 1:1 undersampling all give F1 of about 0.897. Rebalancing only trades a lower FNR for a higher FPR, so we kept **no rebalancing**.
- **AE thresholds**, both chosen on validation data:
  - **Opt-F1, threshold 0.0178.** The threshold with the best F1 on the mixed validation set. This is the **main** threshold.
  - **Benign 95th percentile, threshold 0.0437.** Fully unsupervised: it aims for a 5% FPR. This is the **strict / low-alarm** option.
  - Opt-F1 and the architecture choice use the labels of the *other* attacks in validation. Exploits is never seen.

---

## 4. Main results (test set, 82,332 rows)

| Metric | DT | AE Opt-F1 | AE strict (Q95) |
|---|---|---|---|
| Accuracy | **0.874** | 0.800 | 0.801 |
| Precision | 0.833 | 0.787 | **0.895** |
| Recall | **0.963** | 0.873 | 0.723 |
| **F1** | **0.893** | 0.828 | 0.800 |
| FPR | 23.6% | 29.0% | **10.4%** |
| FNR | **3.7%** | 12.7% | 27.7% |
| ROC-AUC | **0.958** | 0.886 | 0.886 |
| Train time | **0.69 s** | 15.34 s | 15.34 s |
| Inference | 0.30 µs/row | 0.40 µs/row | 0.40 µs/row |
| Size | **136 KB** | 151 KB | 151 KB |

**Confusion counts**

| | False positives | False negatives |
|---|---|---|
| DT | 8,747 | 1,667 |
| AE Opt-F1 | 10,731 | 5,735 |
| AE strict | 3,830 | 12,548 |

The strict threshold only moves errors from one side to the other.

**Seed stability (AE retrained with seeds 42, 1, 2, 3)**
- ROC-AUC is stable: 0.883 ± 0.004.
- The Opt-F1 threshold is not: FPR ranges from 25.9% to 40.0%.
- No seed reaches the tree's F1.

**Validation vs test FPR:** DT 8.3% -> 23.6%, AE 18.6% -> 29.0%. This is a distribution shift in normal traffic; see the TTL section.

---

## 5. Zero-day test (Exploits, 11,132 test rows)

| | DT | AE Opt-F1 | AE strict |
|---|---|---|---|
| Exploits detected | 10,698 (**96.1%**) | 10,226 (91.9%) | 7,456 (67.0%) |
| Recall on attacks seen in training | 96.4% | 85.9% | 74.1% |
| Exploits rate over 4 seeds | n/a | 92.6 ± 0.8% | 66.2 ± 3.2% |
| Exploits rate at the tree's FPR (23.6%) | 96.1% | **89.2%** | n/a |
| Exploits rate without "twins" | 95.5% | 90.5% | 65.5% |

- **The tree generalises to the unseen attack as well as to the seen ones** (96.1% vs 96.4%).
- **The AE catches more of the unseen attack than of the seen ones** (91.9% vs 85.9%), as an anomaly detector should. It is still below the tree.
- **Why Exploits is easy:** its median reconstruction error is 0.060, six times normal traffic (0.010) and close to DoS (0.065). It looks like other attacks, not like normal traffic.
- **Twins:** 1,566 Exploits test rows (14.1%) are identical to an attack of another category in training, mostly Backdoor (1,383) and Analysis (677). None is identical to a normal row. Without the twins the tree still gets 95.5%, so they explain only a small part of its result.
- The "rate at the tree's FPR" figure is read from the AE's test ROC curve. It is a diagnostic only and was not used to choose anything.

---

## 6. Per-category detection and error analysis

- **AE best:** Analysis 100%, Generic 99.4%, Backdoor 96.1%.
  - Generic sends 2 packets and gets 0 back, so its reconstruction error is 0.651.
- **AE worst:** Shellcode 36.0%, Reconnaissance 48.0%, Fuzzers 60.1%.
- **DT worst:** Fuzzers 82.0%, Worms 93.2%.
  - Worms has only 44 test rows, so one error moves its rate by 2.3 points.
- **Why the AE misses Shellcode and Recon.** Their median flows look like normal traffic:
  - 10 packets sent and window size 255, the same as normal;
  - slightly fewer bytes (543 and 564, against 974 for normal);
  - reconstruction errors of 0.014 and 0.017, both below the threshold of 0.0178.
  - The tree has labels for these attacks and detects 97.9% and 99.6% of them.
- **Lesson:** low-volume attacks are separable with labels but look normal without them.

---

## 7. Features and the TTL problem

- **Feature importance method.**
  - DT: Gini importance, summed over all one-hot columns of the same original feature.
  - AE: grouped permutation importance, i.e. the drop in ROC-AUC on 15,000 validation rows, averaged over 3 repeats.
- **`sttl` dominates both models.**
  - It holds 70% of the tree's importance; the next feature has about 4%.
  - Shuffling it lowers the AE's ROC-AUC by 0.175, twice as much as any other feature.
- **What `sttl` is:** the IP time-to-live set by the sender. In this data set, TTL 254 appears mostly in attacks and TTL 31 only in normal traffic, so part of this signal reflects the **testbed setup**, not attack behaviour.
- **TTL shift:**
  - Normal flows with `sttl` = 254 are 19.2% of normal training traffic but 40.7% of normal test traffic.
  - They cause 7,705 of the tree's 8,747 false positives.
  - The tree's FPR is 51.2% on these flows, against 4.8% on other normal flows.
  - The AE's FPR is 37.7% on these flows and 23.0% elsewhere, so TTL explains only part of the AE's false positives.
- **Top-10 features:**

  | Used by | Features |
  |---|---|
  | Both | `sttl`, `ct_state_ttl`, `dmean`, `sloss` |
  | Tree only | `sbytes`, `smean`, `synack`, `ct_dst_src_ltm`, `ct_srv_src`, `ct_srv_dst` (volume, handshake timing, connection counts) |
  | AE only | `swin`, `dwin`, `state`, `service`, `spkts`, `trans_depth` (connection properties) |

  The `ct_*` features count connections among the last 100.

### Retraining on the top-10 features only

| Model | Input columns | F1 | AUC | FPR | Exploits | Train time |
|---|---|---|---|---|---|---|
| DT, all features | 190 | 0.893 | 0.958 | 23.6% | 96.1% | 0.69 s |
| DT, top-10 | 10 | 0.893 | **0.965** | 23.4% | 96.9% | **0.09 s** |
| AE, all features | 61 | 0.828 | 0.886 | 29.0% | 91.9% | 15.34 s |
| AE, top-10 | 26 | 0.787 | 0.808 | 44.4% | 92.5% | 11.22 s |

- The tree loses nothing and trains 8x faster.
- The AE gets worse. Its 10-feature version also uses a smaller network (64 -> 32 -> 8), so not all of the drop comes from removing features.
- Its Exploits rate rises only because it raises many more alarms.

---

## 8. Limitations

- Lab traffic captured in 2015 with synthetic attacks (IXIA PerfectStorm), so the results may not carry over to real networks.
- Small classes: only 44 Worms and 378 Shellcode test rows.
- Distribution shift between the official train and test partitions (the TTL shift).
- Optimistic validation: 1,287 validation rows (7.3%) have a twin in the fit set. This affects tuning only, not the test numbers.
- Imperfect zero-day simulation: 14.1% of Exploits have twins in training.
- Limited search: 5 tree settings, 3 AE architectures, one scaling scheme.
- Future work: drop the TTL features, log-scale heavy-tailed inputs (`sbytes` has skewness 45; `sload` goes up to 6e9), set thresholds per service.

---

## 9. Likely questions, short answers

**Why an autoencoder for zero-day detection?**
It learns only what normal traffic looks like, so it needs no labels of the new attack. Anything it cannot reconstruct is flagged.

**Why only Task A?**
The AE outputs one anomaly score, not an attack type. Multi-class classification doesn't fit it.

**Why train the AE on normal traffic only?**
That is the anomaly-detection idea. If it saw attacks, it would learn to reconstruct them too and stop flagging them.

**Did any attack labels leak into the AE?**
Not into its weights. Labels of the 8 non-Exploits attacks in validation were used to pick the architecture and the Opt-F1 threshold. The strict Q95 threshold uses no labels at all. Exploits was never seen anywhere.

**Why two thresholds?**
Opt-F1 (0.0178) gives the best F1. Q95 (0.0437) is fully unsupervised and keeps false alarms around 10%. Together they show the FPR/FNR trade-off.

**Why deduplicate only the training set?**
So the model doesn't learn repeated rows twice, while every group is still tested on the same complete 82,332 rows.

**Why are the AE input (61) and the DT input (190) different widths?**
Each preprocessor is fit on its own training data. The AE's preprocessor sees only normal rows, which use fewer protocols and states, so there are fewer one-hot columns.

**Why is the test FPR much higher than the validation FPR?**
Normal traffic shifts between the partitions. The share of normal flows with TTL 254 doubles from 19% to 41%, and the tree flags half of them.

**Why does the tree detect a zero-day attack so well?**
Exploits looks like the other attacks it learned (its error is close to DoS). 14.1% of Exploits rows are even exact copies of other attack rows. Without them the tree still gets 95.5%.

**Why does the AE catch more Exploits than seen attacks?**
Its seen-attack recall is pulled down by attacks that look normal (Shellcode 36%, Recon 48%, Fuzzers 60%). Exploits doesn't look normal.

**Was the comparison fair given the AE's higher FPR?**
Yes, we also compared at equal FPR: at the tree's 23.6% the AE detects 89.2% of Exploits, still below the tree's 96.1%.

**Why no rebalancing for the tree?**
All three strategies gave F1 of about 0.897. Rebalancing only traded FNR for FPR.

**Is the AE worth it?**
Not here: it is slower, has a lower F1 and AUC, catches fewer zero-day rows, and its threshold is unstable across seeds. It would make sense when no labelled attacks exist.

**Which error is worse, a false positive or a false negative?**
A false negative: an attack passes with no alert. Too many false positives also hurt, because analysts get alert fatigue. The AE is worse on both, and the gap is biggest on false negatives (5,735 vs 1,667).

**How was AI used?**
Claude (Anthropic) suggested code and helped debug the notebook, and drafted the report text and the figure script. All experiments and numbers come from our notebook, and the group checked them.

---

## 10. Metric reminders (attack = positive class)

- **Precision** = TP / (TP + FP): of all alerts, how many were real attacks.
- **Recall (detection rate)** = TP / (TP + FN): of all attacks, how many were caught.
- **FPR** = FP / (FP + TN): share of normal traffic wrongly flagged.
- **FNR** = FN / (FN + TP) = 1 - recall: share of attacks missed.
- **F1**: harmonic mean of precision and recall.
- **ROC-AUC**: ranking quality across all thresholds, independent of the chosen threshold.

---

## 11. Who presents what

| Slides | Presenter | Topic |
|---|---|---|
| 1–4 | Bimo | Opening, zero-day setup, cleaning, leakage |
| 5–6 | Ghozy | Autoencoder, thresholds, main results |
| 7–8 | Cipto | Exploits detection, per-category errors |
| 9–10 | Daffa | `sttl` / TTL shift, conclusion, limitations |
| 11–13 | Irvan | Top-10 features, 10-feature retrain, sources and AI, closing |
