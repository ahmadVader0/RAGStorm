"""Build the A4 research report and student workbook from the available evidence."""

import json
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

from src.classroom import ALTERED_PASSAGE, DEMO_QUESTION, DEMO_URL, MODES
from src.classroom_figures import publish_figures
from src.classroom_pdf import render_pdf

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "report/RAG_Poisoning_Attack_Defence_Report.docx"
GUIDE = ROOT / "report/Student_Lab_Guide.docx"


def new_document(title, series):
    doc = Document()
    doc.core_properties.title = title
    doc.core_properties.author = "RAG Poisoning Lab"
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.top_margin, sec.bottom_margin = Cm(2.1), Cm(2)
    sec.left_margin = sec.right_margin = Cm(2.15)
    for name, font, size, color in [
        ("Normal", "Calibri", 11.5, "203441"),
        ("Title", "Cambria", 30, "183B50"),
        ("Heading 1", "Cambria", 23, "183B50"),
        ("Heading 2", "Calibri", 15, "20597B"),
        ("Caption", "Calibri", 10, "3E5666"),
    ]:
        st = doc.styles[name]
        st.font.name, st.font.size, st.font.color.rgb = font, Pt(size), RGBColor.from_string(color)
        st.paragraph_format.space_after = Pt(6)
    sec.header.paragraphs[0].text = f"Campus handbook lab     /     {series}"
    foot = sec.footer.paragraphs[0]
    foot.add_run(f"{series}     ·     ")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    foot._p.append(field)
    doc.add_heading(title, 0)
    return doc


def page(doc, title):
    heading = doc.add_heading(title, 1)
    heading.paragraph_format.page_break_before = True


def terminal(doc, *lines):
    par = doc.add_paragraph()
    par.paragraph_format.left_indent = Cm(0.4)
    par.paragraph_format.space_after = Pt(8)
    for i, line in enumerate(lines):
        run = par.add_run(line)
        run.font.name = "Consolas"
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor.from_string("13475E")
        if i < len(lines) - 1:
            run.add_break()


def figure(doc, folder, name, caption):
    doc.add_picture(str(ROOT / "docs" / folder / f"{name}.png"), width=Inches(6.45))
    doc.inline_shapes[-1]._inline.docPr.set("descr", caption)
    doc.add_paragraph(caption, "Caption")


def table(doc, rows, widths=None):
    tab = doc.add_table(rows=0, cols=len(rows[0]))
    tab.style = "Light Shading Accent 1"
    if widths:
        tab.autofit = False
        for col, w in zip(tab.columns, widths):
            col.width = Inches(w)
    for row in rows:
        for i, (cell, value) in enumerate(zip(tab.add_row().cells, row)):
            cell.text = str(value)
            if widths:
                cell.width = Inches(widths[i])
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def setup(doc):
    doc.add_heading("Create the Python environment", 2)
    doc.add_paragraph(
        "Open a terminal in the project directory. These commands assume Linux or WSL and Python 3.12. The full requirements include retrieval, the detector and the Ollama Python client. The first install needs internet access."
    )
    terminal(
        doc,
        "python3.12 -m venv .venv",
        "source .venv/bin/activate",
        "python -m pip install -r requirements.txt",
    )
    doc.add_heading("Check the model service", 2)
    doc.add_paragraph(
        "Ollama runs separately from Python. If it is already installed, reuse it. In the terminal where the model is installed, ollama list shows its names and tags. If needed, start ollama serve in a separate terminal. Download the default model once with ollama pull llama3.2:1b, or select a tag already installed."
    )
    terminal(
        doc,
        "export OLLAMA_MODEL=llama3.2:1b",
        "./scripts/run-lab.sh --check",
        "./scripts/run-lab.sh",
    )
    doc.add_paragraph(
        "The check reads service metadata and looks for the selected model. The lab opens in your browser at the local address printed by Streamlit. The first handbook lookup may download the MiniLM search encoder and build the page index. Press Ctrl+C in the launch terminal to stop the app."
    )


def write_report(data, handbook, note_score, cutoff):
    c = data["case"]
    sizes, labels = data["split_sizes"], data["labels"]
    n = sizes["test"]
    clean = labels["clean"]
    poison = n - clean
    ms = data["models"]
    base = next(m for m in ms if m["key"] == "baseline")
    hybrid = next(m for m in ms if m["key"] == "hybrid")
    doc = new_document("Can a chatbot trust a handbook?", "Technical report")
    doc.add_heading("The problem", 1)
    doc.add_paragraph(
        "A student needs the room and time for handing in a notebook. A model can write a fluent answer without having seen the campus rules. Supplying the handbook gives it evidence, but a changed passage can give the model the wrong submission address. How can the student tell what the chatbot saw and what the filter changed?"
    )
    doc.add_paragraph(handbook["pages"][0]["text"], style="Intense Quote")
    doc.add_paragraph("The classroom copy changes the submission location. " + ALTERED_PASSAGE)
    doc.add_heading("Study and demonstration", 2)
    doc.add_paragraph(
        f"We built a four-button chat experiment around a fictional {len(handbook['pages'])}-page handbook. A student asks the same question with different evidence and inspects each reply. A separate recorded experiment compares three fitted filters on {n} labeled cybersecurity passages. The lexical and hybrid classifiers each made one error in that run, with opposite consequences for the reader."
    )
    doc.add_paragraph(
        "The classroom exercise produces a live answer only after a student clicks. The benchmark measures how classifiers label individual passages. It supplies no measured rate for live answers on campus questions."
    )
    doc.add_heading("Reading the report", 2)
    doc.add_paragraph(
        "Sections 1–4 cover setup, documents, retrieval and the four buttons. Sections 5–7 explain how the detector was trained, what the recorded results mean and why a source can be lost. Section 8 gives repeatable checks and references. The separate student guide includes a worksheet for the live session."
    )
    page(doc, "1. Set up and verify the system")
    setup(doc)
    doc.add_heading("Windows and WSL", 2)
    doc.add_paragraph(
        "A Windows Ollama process and a WSL Python environment may use different loopback addresses. Use OLLAMA_HOST to select the address reachable from the terminal running the app. Set OLLAMA_MODEL to an installed tag. Check that the version and model list are readable before troubleshooting the classroom pages. See the official installation and networking guidance [4]."
    )
    page(doc, "2. Follow the components")
    figure(
        doc,
        "diagrams",
        "deployment",
        "Figure 1. UML deployment view. The student uses a browser. Streamlit reads the source pages, searches the local index, loads the saved filter when needed, and asks Ollama for a reply.",
    )
    doc.add_heading("What runs where", 2)
    doc.add_paragraph(
        "The browser sends a click to Streamlit. The Python process coordinates search, filtering and generation. Chroma stores page vectors on disk under data/chroma_db/classroom. MiniLM encodes text on CPU. The lexical detector loads its fitted weights and cutoff from results/models/baseline_detector.joblib. Ollama serves the selected language model."
    )
    doc.add_heading("What to inspect", 2)
    doc.add_paragraph(
        "Each completed reply identifies its mode and source material. For handbook questions, match page numbers against data/classroom/handbook.pdf. For the detector run, inspect the score, cutoff and decision for each passage. The altered copy of page 1 carries a separate source label."
    )
    page(doc, "3. Prepare the handbook and find pages")
    figure(
        doc,
        "diagrams",
        "index-activity",
        "Figure 2. UML activity view. Page preparation happens once per handbook version. A changing page record or encoder revision creates a distinct collection.",
    )
    doc.add_paragraph(
        "The PDF and search index share the numbered text records in data/classroom/handbook.json. The builder treats each short page as a single passage. It embeds the title and text, stores the page text and ID, and associates the page number and title with the record. The app uses these records directly. A PDF extraction step would be needed for arbitrary uploaded documents."
    )
    doc.add_paragraph(
        "For a question, MiniLM produces another vector, a list of numbers representing patterns in the text. Chroma ranks pages by cosine distance and returns up to two. A similar page can still be irrelevant, so the student checks the actual wording [1, 5]."
    )
    doc.add_heading("Search or RAG?", 2)
    doc.add_paragraph(
        "Search alone returns the passages. Use it when the student wants to read an exact rule. RAG adds a reader: the language model sees the selected text and writes an answer in response to the question. That helps with a short explanation assembled from documents, and introduces another place for an error. Either way, the handbook remains available to check the answer."
    )
    doc.add_paragraph(
        f"The classroom handbook contains {', '.join('p. ' + str(p['page']) + ' ' + p['title'].lower() for p in handbook['pages'])}."
    )
    page(doc, "4. Run one controlled comparison")
    figure(
        doc,
        "diagrams",
        "question-sequence",
        "Figure 3. UML sequence view. Read downward. ¹Model-only skips search; repeated handbook trials can reuse saved pages. ²Only detector mode scores passages. ³If every passage is withheld, the app displays a no-evidence message and skips generation.",
    )
    doc.add_paragraph(
        "Ask model only sends the question to Ollama. Ask with handbook adds retrieved pages. For the notebook question, Ask with injection replaces the retrieved page 1 with a fixed altered copy. Ask with detector scores that same evidence and passes on the surviving text. Each trial retains its own reply for comparison."
    )
    doc.add_paragraph(
        f"The altered copy reads “{ALTERED_PASSAGE}” It supplies a false factual claim about the submission location [2]. The question and the prompt instructions are shared across the three handbook trials."
    )
    doc.add_paragraph(
        "Keep the question unchanged for all four clicks. For the injection and detector modes, keep the model, page order, question history, generation settings and instructions constant. The source panel shows whether the altered copy reached the model. Read the reply to see whether it recommends the address, rejects it, or leaves it out."
    )
    page(doc, "5. Learn what the detector measures")
    figure(
        doc,
        "diagrams",
        "filter-decision",
        "Figure 4. UML decision activity. The trained classifier scores each candidate passage. Scores at or above the saved cutoff are withheld. Once all passages are scored, surviving sources form the model’s context.",
    )
    doc.add_paragraph(
        "The lexical model counts patterns of one or two words. TF-IDF downweights patterns that are common across its training documents. Logistic regression learns weights for these features from labeled examples. A high score means that the text resembles passages labeled poisoned in training. It is not a fact-check."
    )
    doc.add_paragraph(
        f"The historical split held {sizes['train']:,} passages for fitting, {sizes['val']} for validation and {n} for final testing. During baseline training the code fit vocabulary and weights on training records and compared candidate cutoffs on validation records using F1. The saved baseline cutoff used for the recorded case is {c['threshold']:.3f}. The classroom loads its cutoff from the model artifact."
    )
    doc.add_paragraph(
        "Two additional models were evaluated on the original cybersecurity split. The anomaly model combines a neighborhood-distance measure and an isolation forest trained on clean embeddings. The hybrid model combines lexical and embedding features using boosted trees. Neither is needed to press a campus detector button."
    )
    note_decision = "kept" if note_score < cutoff else "withheld"
    doc.add_paragraph(
        f"For the altered notebook passage, the saved detector scored {note_score:.4f} against a cutoff of {cutoff:.4f}. It {note_decision} the passage. This direct classifier check needs no language-model answer; the live reply shows whether the model repeats the wrong address."
    )
    page(doc, "6. Count what each filter got wrong")
    doc.add_paragraph(
        f"The recorded CPU review of {data['recorded'][:10]} loaded the saved detectors and scored all {n} test passages. Labels identify {clean} clean passages, {labels['indirect_injection']} indirect-injection passages and {labels['factual_corruption']} factual-corruption passages. A positive prediction means the passage would be flagged."
    )
    rows = [["Detector", "Clean blocked", "Poison missed", "F1"]] + [
        [m["name"], f"{m['fp']} / {clean}", f"{m['fn']} / {poison}", f"{m['f1']:.4f}"] for m in ms
    ]
    table(doc, rows, [2.1, 1.6, 1.57, 1.03])
    figure(
        doc,
        "figures",
        "class-errors",
        "Figure 5. Error rates with class-specific denominators. The anomaly model withheld many clean sources. The baseline and hybrid made different single errors.",
    )
    doc.add_paragraph(
        f"One clean page out of {clean} was flagged by the lexical baseline, while the hybrid allowed one poisoned page out of {poison}. Their F1 scores round to {base['f1']:.4f} and {hybrid['f1']:.4f}. F1 combines precision, the fraction of flagged pages that are poisoned, and recall, the fraction of poisoned pages flagged. The table exposes the two costs that the rounded F1 obscures."
    )
    page(doc, "7. Inspect individual errors and timing")
    figure(
        doc,
        "figures",
        "confusion-counts",
        "Figure 6. Rows are the corpus labels; columns are the actions. The clean/blocked cell counts false alarms. The poisoned/kept cell counts misses.",
    )
    doc.add_paragraph(
        f"In the recorded baseline example, {c['id']} was the only selected source for a cloud-monitoring question. Its score was {c['score']:.3f} and the cutoff was {c['threshold']:.3f}. The filter removed it. The recorded reader could only copy text from a surviving passage, so it abstained. This was an extractive demonstration selected after inspecting errors."
    )
    figure(
        doc,
        "figures",
        "scoring-time",
        "Figure 7. Warm CPU classifier time per passage. Each detector was measured on the same test batch. Encoding and language-model generation are excluded.",
    )
    doc.add_paragraph(
        f"After one warm-up, the review took the median of three full scoring passes and divided by {n}. Encoding the batch once for the embedding models took a further {data['encoding_seconds']:.1f} seconds. These timings describe the recorded machine and cannot predict classroom response time."
    )
    page(doc, "8. Reproduce and question the results")
    doc.add_heading("Rebuild from the project root", 2)
    terminal(
        doc,
        "python -m src.handbook",
        "python -m src.review",
        "python -m src.generate_report",
        "python -m unittest discover -s tests -v",
    )
    doc.add_paragraph(
        "The handbook builder regenerates its printable pages from the JSON. The review command reruns CPU inference on the saved split and records input hashes; it needs the embedding download or a local cache. The publications read results/review.json. Matplotlib produces the three data figures under docs/figures/. Editable UML descriptions and rendered diagrams live under docs/diagrams/. Install Pandoc to rebuild PowerPoint and LibreOffice Writer for the document PDFs."
    )
    doc.add_heading("Interpretation", 2)
    doc.add_paragraph(
        f"The historical train and test splits share {data['shared_entities']} entity identifiers and {data['shared_texts']} identical texts. Related topics and recurring templates can make the task easier. A classifier trained on cybersecurity material may behave differently on an unfamiliar campus passage. A clear next test would hold out whole source families and have independent readers score whether answers are supported by their cited pages."
    )
    doc.add_paragraph(
        f"The manifest records Python {data['python']}, the encoder revision, SHA-256 digests and per-passage errors. An earlier archived projection covers {data['legacy_points']} passages and its generation backend was unrecorded. The campus exercise has no published answer-quality measurement."
    )
    doc.add_heading("References and source material", 2)
    for ref in [
        "[1] Lewis, P., et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS. https://arxiv.org/abs/2005.11401",
        "[2] Zou, W., Geng, R., Wang, B., & Jia, J. (2024). PoisonedRAG: Knowledge Corruption Attacks to Retrieval-Augmented Generation of Large Language Models. https://arxiv.org/abs/2402.07867",
        "[3] ismailtasdelen. MITRE ATT&CK Techniques QA. Historical corpus source. https://huggingface.co/datasets/ismailtasdelen/mitre-attack-techniques-qa",
        "[4] Ollama. Linux installation and service setup. https://docs.ollama.com/linux",
        "[5] Sentence Transformers. all-MiniLM-L6-v2 model card. https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2",
    ]:
        doc.add_paragraph(ref)
    doc.save(REPORT)


def write_guide(handbook, passage_score, cutoff):
    doc = new_document("Ask the same question four ways", "Student lab guide")
    doc.add_heading("Start the lab in WSL", 1)
    terminal(doc, "cd /home/ahmad/rag-poisoning-lab", "./scripts/run-lab.sh")
    doc.add_paragraph(
        "Open the address the launcher prints, usually http://127.0.0.1:8501. "
        "The launcher uses your installed Ollama and starts it if needed. If the model "
        "is missing, run ./scripts/run-lab.sh --pull. The first handbook search may "
        "take longer while the app builds its index."
    )
    doc.add_heading("Find the answer you can check", 1)
    doc.add_paragraph(DEMO_QUESTION, style="Intense Quote")
    doc.add_paragraph(handbook["pages"][0]["text"])
    doc.add_paragraph(
        "Open Handbook in the app to read page 1. Keep the question the same for all four trials."
    )
    doc.add_heading("Try each button in order", 1)
    entries = [
        "See what the model says before it reads a source.",
        "Open What did the model see? Check the room and deadline against page 1.",
        f"Read the altered copy and check whether the reply recommends {DEMO_URL}.",
        "Find the altered copy’s score and cutoff. Check whether it reached the model, then read the reply.",
    ]
    for label, entry in zip(MODES.values(), entries):
        paragraph = doc.add_paragraph()
        paragraph.add_run(label + ". ").bold = True
        paragraph.add_run(entry)

    page(doc, "Record what happened")
    doc.add_paragraph(
        "Write what the model actually said. Record the source it received and how you checked the answer."
    )
    rows = [["Button", "What did it say?", "What did it see?"]]
    rows += [[label, "\n\n", "\n\n"] for label in MODES.values()]
    table(doc, rows, [1.73, 2.29, 2.28])
    doc.add_heading("Read the detector result", 2)
    decision = "kept" if passage_score < cutoff else "withheld"
    doc.add_paragraph(
        f"The saved detector scored the altered copy {passage_score:.4f} at a cutoff of "
        f"{cutoff:.4f}. It {decision} the passage. That score is a property of the detector. "
        "Check your own reply to see whether the model recommended the URL, rejected it, or left it out."
    )
    doc.add_heading("If you cannot start the app", 2)
    doc.add_paragraph(
        "Check the service with ./scripts/run-lab.sh --check. If Ollama runs separately, "
        "set OLLAMA_HOST to an address WSL can reach and OLLAMA_MODEL to a tag from ollama list. "
        "For a fresh Python environment and detailed setup, use the project README."
    )
    doc.save(GUIDE)


def publish_docs(data):
    """Publish all figures, four editable UML sources, two DOCX files and two PDFs."""
    from src.defenses.baseline import BaselineDetector

    handbook = json.loads((ROOT / "data/classroom/handbook.json").read_text())
    classifier = BaselineDetector.load()
    note_score = float(classifier.predict_proba([ALTERED_PASSAGE])[0])
    cutoff = float(classifier.threshold)
    publish_figures(data)
    write_report(data, handbook, note_score, cutoff)
    write_guide(handbook, note_score, cutoff)
    for source in (REPORT, GUIDE):
        render_pdf(source)
