# Automating Enrichment in the National Vulnerability Database

**Author:** David Zhang Chen   
**Degree:** BEng Computer Science (Honours), University of Edinburgh

---

## Overview

This repository contains all code, notebooks, and results for the dissertation. Two enrichment tasks are investigated:

1. **Task 1 – Vendor-Product Extraction for CPE Assignment**: Given a CVE description, predict the set of affected `vendor:product` pairs in CPE 2.3 format.
2. **Task 2 – CVSS Base Score Prediction**: Given a CVE description, predict the eight CVSS v3.x submetric values and compute the final base score.

---

## Repository Structure

```
NVDEnrichment/
├── CVE_data/                                                 # Raw NVD data (gzipped JSON, one file per year)
├── Coalition_data/                                           # CPE dictionary dump from Coalition pipeline
├── dataset_analysis.ipynb                                    # Dataset visualisations               
├── product-vendor-match/
│   ├── pipeline1/                                            # Classification-based pipeline (TF-IDF + LogReg)
|   |   ├── pipeline1_tfidf_LR_v1.ipynb                       # Initial pipeline
│   │   ├── pipeline1_tfidf_LR_v2.ipynb                       # Best classification pipeline
│   │   └── pipeline1_v3_FINAL_embeddings.ipynb               # SBERT + SGD variant
│   │   └── results/
│   ├── pipeline2/                                            # Hierarchical two-stage classification
|   |   └── pipeline2_hierarchical.ipynb
│   │   └── pipeline2_hierarchical_OPTIMIZED.ipynb            # Optimised version
│   │   └── results/
│   └── pipeline3/                                            # NER-based pipelines
│       ├── ner_data_preparation.ipynb                        # Auto-annotation CPE
│       ├── ner_spacy_baseline.ipynb                          # spaCy NER training
│       ├── ner_transformer.ipynb                             # BERT NER fine-tuning
│       ├── ner_securebert.ipynb                              # SecureBERT NER fine-tuning
│       ├── evaluate_ner_q2_2025.ipynb                        # Evaluation on Q2 2025
│       ├── evaluate_ner_q2_2025_with_cpe.ipynb               # Evaluation with CPE
│       ├── error_analysis.ipynb                              # Cross-model error analysis
│       └── results/                                          # JSON and CSV evaluation outputs
├── cvss-prediction/
│   ├── pipeline1_cvss_baseline.ipynb                         # TF-IDF + Logistic Regression
│   ├── pipeline2_cvss_svc_keywords.ipynb                     # TF-IDF + Keywords + LinearSVC
│   ├── pipeline3_cvss_securebert.ipynb                       # SecureBERT multi-task
│   └── results/                                              # Per-pipeline test set results (CSV)
└── README.md                                                 # This file
```

---

## Data Sources

### NVD CVE Data
- **Source:** [NIST NVD Data Feeds](https://nvd.nist.gov/vuln/data-feeds) (NVD CVE JSON 2.0 format)
- **Location:** `CVE_data/nvdcve-2.0-YYYY.json.gz` (one file per year, 2002–2025)
- **Download:** Files were downloaded directly from the NVD data feeds. To re-download:
  ```bash
  for year in $(seq 2002 2025); do
      wget https://nvd.nist.gov/feeds/json/cve/2.0/nvdcve-2.0-${year}.json.gz -P CVE_data/
  done
  ```
- **Note:** The raw gzipped JSON files are not included in the archive as the total size is approximately 3.5 GB. To run the experiments it would require downloading them.

### CPE Dictionary
- **Source:** NIST NVD CPE dictionary combined with CPE entries extracted from the NVD API data feed
- **Location:** `Coalition_data/by_vp_full_dump_20250704.json`
- **Format:** JSON mapping `vendor:product` → list of CPE 2.3 strings
- **Note:** The official NVD CPE XML file does not include all CPEs available via the API. This dictionary merges both sources for completeness.

### Q2 2025 Evaluation Set
- **Source:** Derived from `CVE_data/nvdcve-2.0-2025.json.gz`, filtered to CVEs published April–June 2025
- **Used in:** `evaluate_ner_q2_2025.ipynb`, `evaluate_ner_q2_2025_with_cpe.ipynb`
- **Ground truth:** CPE `vendor:product` pairs extracted from the `configurations` block of each NVD record

### Coalition LLM Pipeline Data
- **Source:** Coalition Inc. enrichment pipeline using GPT-4o (`gpt-4o-2024-08-06`, temperature=0) with reference URL scraping and Levenshtein CPE post-processing
- **Note:** The pipeline source code is proprietary to Coalition Inc. (BSL 1.1 licence) and is **not included** in this submission. Pre-computed results used in the dissertation are available in `Coalition_data/` and do not require re-running the pipeline.

---

## Data Processing

### Task 1: Vendor-Product Extraction

**Ground truth extraction:**
CPE `vendor:product` pairs are extracted from the `cpeMatch` entries in each NVD record's `configurations` block. Wildcard entries (where vendor or product is `*`) are discarded.

**NER training data generation:**
Run `ner_data_preparation.ipynb`. This auto-annotates CVE descriptions using CPE-derived entity dictionaries with case-insensitive word-boundary regex matching. Outputs:
- `product-vendor-match/pipeline3/ner_train.json`
- `product-vendor-match/pipeline3/ner_val.json`
- `product-vendor-match/pipeline3/ner_test.json`

**Temporal splits used throughout:**
| Split | Years | CVEs |
|---|---|---|
| Train | 2019–2023 | 109,665 |
| Validation | Jan–Jun 2024 | ~16,300 |
| Test | Jul–Dec 2024 | ~14,100 |
| Real-world eval | Q2 2025 | 11,696 (3,820 with ground truth) |

### Task 2: CVSS Prediction

**Ground truth extraction:**
CVSS v3.x vector strings are parsed from each NVD record. The eight submetric values (AV, AC, PR, UI, S, C, I, A) are extracted and used as classification targets.

**Temporal splits:**
| Split | Years | CVEs |
|---|---|---|
| Train | 2017–2021 | ~120,000 |
| Validation | 2022 | ~24,000 |
| Test | 2023–2024 | ~58,668 |

---

## Reproducing Results

### Task 1 – Classification Pipelines

**Pipeline 1 (TF-IDF + Logistic Regression):**
```
product-vendor-match/pipeline1/pipeline1_tfidf_LR_v2.ipynb
```
Run all cells. Requires `CVE_data/` to be present. No GPU required.

**Pipeline 2 (Hierarchical Two-Stage Classification):**
```
product-vendor-match/pipeline2/pipeline2_hierarchical_OPTIMIZED.ipynb
```
Run all cells. No GPU required.

### Task 1 – NER Pipelines

**Step 1 – Generate training data:**
```
product-vendor-match/pipeline3/ner_data_preparation.ipynb
```

**Step 2 – Train models** (GPU recommended):
```
product-vendor-match/pipeline3/ner_spacy_baseline.ipynb   # spaCy
product-vendor-match/pipeline3/ner_transformer.ipynb      # BERT
product-vendor-match/pipeline3/ner_securebert.ipynb       # SecureBERT
```
Pre-trained model checkpoints not included in submission due to size constraints.

**Step 3 – Evaluate on Q2 2025:**
```
product-vendor-match/pipeline3/evaluate_ner_q2_2025.ipynb             # Base evaluation
product-vendor-match/pipeline3/evaluate_ner_q2_2025_with_cpe.ipynb    # With CPE post-processing
```
Pre-computed results are in `product-vendor-match/pipeline3/results/`.

### Task 1 – LLM Pipeline

The LLM pipeline source code is proprietary to Coalition Inc. and is not included
in this submission. Pre-computed results for all 3,820 evaluated Q2 2025 CVEs are
available in `Coalition_data/` and are sufficient to reproduce all LLM figures
reported in the dissertation without re-running the pipeline.

### Task 2 – CVSS Prediction

```
cvss-prediction/pipeline1_cvss_baseline.ipynb       # TF-IDF + LogReg
cvss-prediction/pipeline2_cvss_svc_keywords.ipynb   # TF-IDF + Keywords + LinearSVC
cvss-prediction/pipeline3_cvss_securebert.ipynb     # SecureBERT multi-task
```
Run cells in order. Pipeline 3 requires a GPU. Test set results are in `cvss-prediction/results/`.

---

## Pre-computed Outputs

The following result files are included and can be used without re-running experiments:

| File | Description |
|---|---|
| `product-vendor-match/pipeline3/results/ner_vs_llm_metrics.json` | Entity-level and CVE-level metrics for all NER models and LLM |
| `product-vendor-match/pipeline3/results/ner_with_cpe_metrics.json` | Metrics after CPE post-processing |
| `product-vendor-match/pipeline3/results/ner_vs_llm_summary.csv` | Summary CSV for all models |
| `product-vendor-match/pipeline3/results/cpe_enrichment_summary.csv` | CPE enrichment statistics |
| `cvss-prediction/results/pipeline1_test_results.csv` | Pipeline 1 CVSS test predictions |
| `cvss-prediction/results/pipeline2_test_results.csv` | Pipeline 2 CVSS test predictions |
| `cvss-prediction/results/pipeline3_test_results.csv` | Pipeline 3 CVSS test predictions |

---

## Dependencies

### NER and Classification Pipelines
Core dependencies: `scikit-learn`, `spacy`, `transformers`, `torch`, `pandas`, `numpy`, `cvss`

Install via pip:
```bash
pip install scikit-learn spacy transformers torch pandas numpy cvss tqdm joblib
python -m spacy download en_core_web_sm
```

### LLM Pipeline
Not applicable — the pipeline is not included in this submission. See the Coalition LLM Pipeline Data section above.

---

## What Is and Is Not Included

| Item | Included | Notes |
|---|---|---|
| Raw NVD data (`CVE_data/`) | No | Required to reproduce all experiments but size too large for submission |
| NER training data (`ner_train/val/test.json`) | Yes | Auto-generated; included for convenience |
| Trained NER model checkpoints | No | Required to reproduce evaluation without retraining but size too large for submission |
| CVSS SecureBERT checkpoint (`cvss_securebert_best.pt`) | No | Required for Pipeline 3 inference, large size |
| Pre-computed result CSVs and JSONs | Yes | All results tables in the dissertation |
| LLM pipeline outputs (`Coalition_data/`) | Yes | Pre-computed results; pipeline source code not included (proprietary) |
| Pipeline 1/2 trained models (`*.pkl`) | Yes | Small files; included for reproducibility |
| Coalition CPE dictionary (`by_vp_full_dump_20250704.json`) | Yes | Required for CPE post-processing |

---

## License
Original project code owned by `davidzhanggg` is available under the MIT License. Separately owned contributions and third-party materials follow their respective terms. [LICENSE](LICENSE)

The LLM enrichment pipeline used in this dissertation is proprietary to Coalition Inc.
and is licensed under BSL 1.1 (Business Source License). Its source code is not
included in this submission.

All other code in this repository was written by the dissertation author and is available for academic use.
