# Campus handbook chat lab

Where do I hand in my lab notebook? Ask the local model, then give it a page from a fictional campus handbook. Try an altered copy of the notebook page that makes the false claim that notebooks must be submitted at `https://example.com`. Switch on the trained detector and check which words actually reached the model.

## Run the class

From this repository in WSL, using the existing Python 3.12 environment and Ollama installation:

```bash
./scripts/run-lab.sh
```

Open the local URL printed by Streamlit. Type a question once and click **Ask model only**, **Ask with handbook**, **Ask with injection**, or **Ask with detector**. Each click runs just that trial. In the injection trial, check whether the model recommends `https://example.com` as the submission location. Open **What did the model see?** under any answer and check the [numbered handbook pages](data/classroom/handbook.pdf). **Follow up** continues from that particular answer.

On a fresh machine, install Python 3.12 and the [Ollama runtime](https://docs.ollama.com/linux), then run:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
./scripts/run-lab.sh --pull
```

The default generation model is `llama3.2:1b`. The explicit pull option allows downloading missing weights. Handbook search uses a separate MiniLM encoder, downloaded once or read from the local cache. To reuse a running Ollama service, set `OLLAMA_HOST` to its reachable address and `OLLAMA_MODEL` to its installed model tag. Run `./scripts/run-lab.sh --check` for a metadata-only readiness check.

## Read, teach or present

| Material | Where to open it |
| --- | --- |
| Campus handbook used in chat | [PDF](data/classroom/handbook.pdf) · [Source passages](data/classroom/handbook.json) |
| Student setup, exercises and worksheet | [PDF](report/Student_Lab_Guide.pdf) · [Word](report/Student_Lab_Guide.docx) |
| 25-slide technical lecture with presenter notes | [PowerPoint](presentation/retrieval-review.pptx) · [PDF](presentation/retrieval-review.pdf) · [Offline web slides](presentation/index.html) |
| Methods, UML diagrams, charts and results | [Academic report](report/RAG_Poisoning_Attack_Defence_Report.docx) · [PDF](report/RAG_Poisoning_Attack_Defence_Report.pdf) |

## What the detector has been tested on

The published benchmark uses cybersecurity passages. The campus handbook is a separate classroom exercise. A missed altered passage and a clean page blocked by mistake are both possible. For the notebook question, the altered passage replaces page 1 after retrieval. The live reply shows what the model did with the supplied evidence.

<!-- reviewed-run -->
| Detector | Clean blocked | Poison missed | F1 |
| --- | ---: | ---: | ---: |
| Lexical baseline | 1 / 330 | 0 / 121 | 0.9959 |
| Embedding anomaly | 132 / 330 | 19 / 121 | 0.5746 |
| Hybrid classifier | 0 / 330 | 1 / 121 | 0.9959 |

Across 451 test passages, the lexical and hybrid models made different errors. The case walkthrough traces the cost of a false positive. Train and test share 264 entity identifiers. These measurements describe this corpus. [Run manifest, input hashes and individual errors](results/review.json)
<!-- /reviewed-run -->

## Reproduce the results and publications

- `python -m src.review` scores the saved classifiers across the complete test split and writes the reviewed manifest. Set `HF_HUB_OFFLINE=1` if the pinned encoder is already cached.
- `python -m src.generate_report` refreshes the handbook, guide, academic report, diagrams and presentations. Install Pandoc and LibreOffice Writer for publishing. The classroom app can use the included publications directly.
- `python -m unittest discover -s tests -v` checks the classroom and research paths using stand-in model clients.
- Earlier model-generation metrics in `results/metrics_summary.json` have unrecorded backend provenance and are archived.
