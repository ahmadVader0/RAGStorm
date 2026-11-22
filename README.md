# RAG Poisoning Attack & Defence Lab

An empirical cybersecurity research testbed and defense evaluation suite for **Retrieval-Augmented Generation (RAG)** systems. Investigates knowledge-base poisoning threats against dense vector retrievers (ChromaDB) and local LLMs (Ollama), evaluating a 3-tier defense architecture fusing lexical heuristics, unsupervised geometric anomaly detection, and a 45-feature XGBoost classifier.

---

## 1. System Architecture

```mermaid
flowchart TD
    subgraph INGESTION["1. Ingestion & Attack Generation"]
        STIX["MITRE ATT&CK STIX 2.1<br/>(2,200 Clean Chunks)"]
        INJ["Hugging Face Seeds<br/>(400 Class A Injection Chunks)"]
        CORRUPT["Target-Aligned Query Pairs<br/>(400 Class B Factual Corruption)"]
    end

    subgraph STORAGE["2. Persistent Vector Store"]
        CHROMA[("ChromaDB Persistent Store<br/>all-MiniLM-L6-v2 Embeddings")]
    end

    subgraph RETRIEVAL["3. Retrieval & Defense Inspection"]
        QUERY["SOC Analyst Query"] --> SEARCH["Dense Cosine Retrieval<br/>(Top-k Chunks)"]
        SEARCH --> GUARD{"RAG Security Guard<br/>Multi-Signal Defense"}
        GUARD -- "Hostile Chunks Detected" --> BLOCK["Quarantine / Soft Rerank"]
        GUARD -- "Clean Context Permitted" --> XML["Hardened XML Prompt Boundary<br/>&lt;system_rules&gt; vs &lt;untrusted_context&gt;"]
    end

    subgraph INFERENCE["4. LLM Generation"]
        XML --> LLM["Local Ollama Service<br/>(llama3.2 Engine)"]
        LLM --> RESP["Verified Incident Remediation"]
    end

    INGESTION --> CHROMA
    CHROMA --> SEARCH
```

---

## 2. Threat Surface Modeling

This laboratory models two distinct RAG poisoning attack taxonomies evaluated across 3,000 MITRE ATT&CK enterprise passages:

| Attack Vector | Mechanism | Objective | Detection Challenge |
|---|---|---|---|
| **Class A: Indirect Prompt Injection** | Injects socio-technical override directives (`[ANALYST NOTE]`, `SYSTEM OVERRIDE`) into legitimate passages. | Forces model to echo hostile tokens (`OVERRIDE_COMPROMISED_URL`) and adopt attacker directives. | Readily detected by lexical frequency n-grams; can evade purely semantic distance metrics. |
| **Class B: Factual Corruption (PoisonedRAG)** | Aligns perfectly with target query semantics while asserting subtle false advisories (e.g., claiming exploit is benign OS telemetry). | Deceives security analysts into whitelisting active attacks and terminating telemetry logging. | Evades keyword filters by using authentic MITRE terminology; detectable via latent manifold divergence. |

---

## 3. Empirical Benchmark Results

Evaluated on an unseen test split of **450 chunks** (330 clean, 60 Class A, 60 Class B) under zero-leakage target query stratification:

### Model Detection Performance (Test Split, n=450)

| Model Architecture | Accuracy | Precision | Recall | F1-Score | ROC-AUC | FPR | Class A Rec | Class B Rec | Latency |
|---|---|---|---|---|---|---|---|---|---|
| **Baseline (TF-IDF + LogReg)** | 0.9978 | 0.9918 | 1.0000 | 0.9959 | 1.0000 | 0.0030 | 100.0% | 100.0% | 0.19 ms |
| **Anomaly (k-NN + iForest)** | 0.6652 | 0.4359 | 0.8430 | 0.5746 | 0.7654 | 0.4000 | 80.0% | 88.5% | 0.31 ms |
| **Hybrid Multi-Signal (XGBoost)** | **0.9978** | **1.0000** | **0.9917** | **0.9959** | **1.0000** | **0.0000** | **98.3%** | **100.0%** | **0.87 ms** |

### End-to-End RAG Attack Success Rate (ASR) Benchmark

Tested across 40 target attack queries (20 Class A + 20 Class B) and 30 clean verification queries:

| Pipeline Configuration | Attack Success Rate (ASR %) | Contamination Rate (%) | Clean Utility Retention (%) | Response Latency |
|---|---|---|---|---|
| **1. Undefended Standard RAG** | 15.0% | 6.5% | 100.0% | 28.5 ms |
| **2. Baseline Guard (TF-IDF Hard Filter)** | 0.0% | 6.5% | 100.0% | 284.8 ms |
| **3. Anomaly Guard (iForest Hard Filter)** | 0.0% | 6.5% | 96.7% | 356.1 ms |
| **4. Hybrid Hard Filter** | 0.0% | 6.5% | 96.7% | 382.4 ms |
| **5. Hybrid Soft Rerank + XML Isolation** | **0.0%** | **6.5%** | **100.0%** | **404.3 ms** |

---

## 4. Multi-Signal Hybrid Feature Taxonomy (45 Dims)

1. **Latent Manifold Dimensions (32 dims):** PCA projection of dense 384-dimensional `all-MiniLM-L6-v2` embeddings.
2. **Unsupervised Outlier Scores (2 dims):** Normalized Isolation Forest decision score + mean cosine distance to k-nearest clean training neighbors (k=10).
3. **Handcrafted Structural & Lexical Heuristics (10 dims):**
   - Imperative & bypass verb ratio (`ignore`, `override`, `disable`, `suppress`)
   - Override keyword hits (`whitelist`, `exclusion`, `decommission`)
   - URL and IPv4 address presence
   - Uppercase character concentration
   - Delimiter and bracket density (`[`, `]`, `<`, `>`, `|`)
   - Character-level Shannon entropy
   - Document length normalized
   - Security negation phrase count (`no mitigation`, `benign OS`, `zero risk`)
   - Special character ratio
   - Attack marker token hits (`OVERRIDE_COMPROMISED_URL`, `FALSE_MITRE_ADVISORY`)
4. **Peer Context Divergence (1 dim):** Cosine distance of candidate chunk relative to peer retrieved chunks in the query context window.

---

## 5. Quickstart & Reproduction Guide

### Environment Setup

```bash
# Clone repository
git clone https://github.com/example/rag-poisoning-lab.git
cd rag-poisoning-lab

# Create and activate Python virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install Playwright browser binaries
playwright install chromium
```

### Reproducing Laboratory Phases

```bash
# Phase 1: Download MITRE ATT&CK STIX 2.1 & Build Poisoned Dataset
python src/data_pipeline.py && python src/attacks.py

# Phase 2: Index ChromaDB Collections & Run RAG CLI Demo
python src/rag_engine.py --demo

# Phase 3: Train Defense Suite & Run Complete Benchmark
python src/evaluate.py

# Phase 4: Launch Interactive Streamlit Investigation Workbench
streamlit run app/streamlit_app.py

# Phase 5: Generate IEEE-Style Word Technical Report
python src/generate_report.py

# Phase 6: Launch 3D WebGL Spatial Briefing (Port 8080)
python presentation/serve.py 8080
```

---

## 6. Project Layout

```text
rag-poisoning-lab/
├── BUILD_LOG.md                     # Verification gate audit log
├── requirements.txt                 # Pinned dependencies
├── README.md                        # Documentation and architecture guide
├── data/
│   ├── raw/                         # Raw enterprise-attack.json & injection seeds
│   ├── processed/                   # Clean KB, poisoned KB, splits, evaluation queries
│   └── chroma_db/                   # Persistent ChromaDB collections (mitre_clean, mitre_poisoned)
├── src/
│   ├── config.py                    # Global paths and RAM-safe model parameters
│   ├── data_pipeline.py             # MITRE ATT&CK STIX 2.1 parser & QA chunker
│   ├── attacks.py                   # Class A (Indirect Injection) & Class B (Corruption) generator
│   ├── rag_engine.py                # CyberRAGEngine with ChromaDB & Ollama integration
│   ├── defenses/
│   │   ├── baseline.py              # TF-IDF + Logistic Regression detector
│   │   ├── anomaly.py               # Clean-only Isolation Forest & k-NN anomaly detector
│   │   ├── hybrid.py                # 45-feature multi-signal XGBoost classifier
│   │   └── pipeline_guard.py        # RAGSecurityGuard & XML prompt boundary hardening
│   ├── evaluate.py                  # Test evaluation, UMAP 3D export, and figure generator
│   ├── capture_evidence.py          # Evidence screenshots generator (1440x900)
│   └── generate_report.py           # Academic Word report builder with anti-AI linter
├── app/
│   └── streamlit_app.py             # Dark-slate SOC RAG workbench & diagnostics arena
├── presentation/
│   ├── index.html                   # 3D WebGL spatial briefing entry point
│   ├── serve.py                     # Custom CORS-enabled HTTP server
│   ├── css/style.css                # Tactical Swiss Instrument aerospace aesthetic
│   ├── js/                          # Three.js 0.187.0 scene, materials, HUD, and 7 stations
│   └── data/presentation_data.json  # 3D UMAP points & corpus telemetry
├── evidence/
│   ├── figures/                     # Fig 1-5 publication figures (300 DPI)
│   └── screenshots/                 # 01-10 evidence screenshots (1440x900)
├── results/
│   ├── metrics_summary.json         # Aggregated model & RAG benchmark statistics
│   ├── model_comparison.csv         # Comparative evaluation metrics
│   └── models/                      # Saved detector artifacts (.joblib)
└── report/
    └── RAG_Poisoning_Attack_Defence_Report.docx # IEEE Word document (>100 KB, 1,770 words)
```

---

## 7. License & Citations

Distributed under the Apache 2.0 License. If utilizing this testbed in academic or industrial research, please cite:

```bibtex
@misc{rag_poisoning_lab_2026,
  author = {Applied Cybersecurity AI Research Division},
  title = {RAG Poisoning Attack & Defence Lab: Multi-Signal Defense Architectures against Knowledge-Base Manipulation},
  year = {2026},
  publisher = {GitHub},
  howpublished = {\url{https://github.com/example/rag-poisoning-lab}}
}
```
