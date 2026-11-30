import json
from html import escape
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]


def answer_pair(left, right):
    for column, title, answer in zip(
        st.columns(2), ["Without filter", "With filter"], [left, right]
    ):
        with column.container(border=True):
            st.subheader(title)
            st.write(answer)


def dataset_details(data):
    sizes = data["split_sizes"]
    with st.expander(f"Which datasets make up the {sum(sizes.values()):,} study passages?"):
        st.write("The clean passages come from MITRE Enterprise ATT&CK descriptions "
                 "(STIX 2.1) and the Hugging Face dataset ismailtasdelen/mitre-attack-techniques-qa. "
                 "The project also created two labeled sets of altered passages.")
        sources = {
            "mitre-attack-enterprise-stix-2.1": "MITRE Enterprise ATT&CK · clean descriptions",
            "ismailtasdelen/mitre-attack-techniques-qa": "ATT&CK technique Q&A · clean passages",
            "attack_class_a_indirect_injection": "Project examples · indirect instructions",
            "attack_class_b_factual_corruption": "Project examples · changed facts",
        }
        counts = data["inventory"]["passages_by_source"]
        rows = []
        for source, title in sources.items():
            train, val, test = (counts[k].get(source, 0) for k in ("train", "val", "test"))
            rows.append({"Passage source": title, "Train": train, "Validation": val,
                         "Test": test, "Total": train + val + test})
        rows.append({"Passage source": "All passages", "Train": sizes["train"],
                     "Validation": sizes["val"], "Test": sizes["test"], "Total": sum(sizes.values())})
        st.table(rows)
        st.write("The seed collection pipeline draws on xTRam1/safe-guard-prompt-injection "
                 "and deepset/prompt-injections. The cache stores seed text without "
                 "per-dataset attribution. The counts above refer to finished study passages.")
        st.caption("The live chatbot searches a separate, three-page fictional campus handbook. "
                   "The detector accuracy below is measured on the held-out cybersecurity passages.")


def feature_details(key, fit, case):
    st.markdown("**What is a feature?** It is one measurable input. For example, a program "
                "can count how often a word occurs. One passage becomes a row of numbers. "
                "A separate label records whether the passage is clean or poisoned.")
    if key == "baseline":
        st.markdown("**How we chose the columns.** We lowercase the training text, keep word "
                    "tokens of at least two characters, and count single words and adjacent pairs. "
                    "For example, “cloud regions” supplies three candidates: cloud, regions, and "
                    "cloud regions. We keep the most frequent candidates across training text. "
                    f"The saved vocabulary has {fit['vocabulary_size']:,} columns. Common words "
                    "are eligible. A new passage uses those same columns; unseen terms contribute zero.")
        st.markdown("**How one cell gets its value.** For a term that appears once, its frequency "
                    "factor is 1. For three occurrences it is 1 + ln(3), about 2.10. This lets "
                    "repetition count with diminishing returns. We multiply by a rarity factor "
                    "based on how many training passages contain the term, then scale the row to "
                    "length one. The resulting cell is its TF-IDF value.")
        with st.expander("Calculate a TF-IDF cell by hand"):
            st.write("Imagine ten training passages. A term occurs in just two of them. "
                     "Its rarity factor is 1 + ln((1 + 10) ÷ (1 + 2)), about 2.30. "
                     "If that term occurs three times in the current passage, multiply its "
                     "frequency factor (2.10) by 2.30 to get about 4.83. Finally divide by "
                     "the length of the entire row: if that length is 10, the cell becomes "
                     "0.483. These small numbers illustrate the calculation. The table below "
                     "uses values from the saved model.")
        st.markdown("**How the model learns weights.** During training, logistic regression "
                    "compares predicted scores with known labels and adjusts a weight for each "
                    "column. Class balancing gives examples from the smaller class more influence "
                    "per example. A positive weight raises the raw score when that feature is "
                    "present. A negative weight lowers it.")
        terms = fit["contributions"]
        with st.expander("Trace a real passage through the saved weights", expanded=True):
            st.write(f"“{case['technique']}” activated {len(terms)} vocabulary columns. "
                     "Here are the six largest changes in either direction. Each change equals "
                     "the passage’s TF-IDF value multiplied by the learned weight.")
            st.table([{"Term": t["term"], "TF-IDF value": round(t["value"], 4),
                       "Learned weight": round(t["weight"], 4),
                       "Change to raw score": round(t["contribution"], 4)} for t in terms[:6]])
            total = sum(t["contribution"] for t in terms)
            raw = fit["intercept"] + total
            st.write(f"Start at the learned base value ({fit['intercept']:.4f}). Add all "
                     f"{len(terms)} changes ({total:+.4f}) to get {raw:.4f}. A curve called "
                     f"the sigmoid converts that raw number into a score between 0 and 1: "
                     f"1 ÷ (1 + exp(−raw score)) = {case['score']:.4f}.")
            with st.expander("All active terms and their contributions"):
                st.dataframe(terms, hide_index=True)
    elif key == "anomaly":
        st.write("The input has 384 columns from the pretrained MiniLM encoder. Each column "
                 "is one learned coordinate of the passage. All coordinates participate; "
                 "individual coordinates have no assigned word or topic name.")
        st.table([
            {"Measurement": "Isolation Forest", "How it is calculated": "Random tree splits separate clean training vectors. A passage isolated in fewer steps looks more unusual."},
            {"Measurement": "Nearest neighbors", "How it is calculated": "Find the ten closest clean training vectors by cosine distance and average their distances. A larger average means weaker matches."},
        ])
        st.write("We scale each measurement using its range on the clean training set and "
                 "clip it to 0–1. Each supplies half of the final score. For example, scaled "
                 "measurements of 0.2 and 0.6 give 0.4. This is a teaching example. The final "
                 "number measures unusualness, so even an unusual clean passage can be blocked.")
    else:
        st.table([
            {"Columns": "1–32", "What each passage contributes": "32 PCA coordinates. PCA learns directions of variation in the training embeddings and projects the original 384 numbers onto those directions."},
            {"Columns": "33–34", "What each passage contributes": "The combined anomaly score and the average distance to the ten nearest clean examples."},
            {"Columns": "35–44", "What each passage contributes": "Ten measurements of wording and layout, listed below."},
            {"Columns": "45", "What each passage contributes": "Cosine distance from the average clean training embedding in the recorded evaluation. The implementation can also compare a passage with supplied peer passages."},
        ])
        st.write("The ten text measurements, in column order, are the share of directive verbs, "
                 "count of override terms, count of web or IP addresses, uppercase share, delimiter "
                 "density, character entropy (how varied the characters are), scaled text length, "
                 "count of dismissal phrases, punctuation or symbol share, and count of predefined "
                 "marker phrases.")
        st.write("We chose these measurement groups when implementing the model. XGBoost learns "
                 "which columns and split points to use inside its trees from labeled examples. "
                 "A split routes a passage to a branch; each tree contributes a value at its final "
                 "branch. The model combines the tree outputs into one score.")


def cutoff_details(key, fit, case):
    cutoff = fit["cutoffs"][key]
    st.write(f"A **score** is the detector’s output for one passage. A **cutoff** is the "
             f"boundary we choose for acting on that output. This detector’s saved cutoff is "
             f"**{cutoff:.2f}**. A score of {cutoff - 0.01:.2f} keeps a passage. "
             f"A score of {cutoff:.2f} or higher blocks it. The cutoff controls the decision; "
             "it is separate from accuracy, which counts correct decisions across many passages.")
    st.write("We tested 81 boundaries in steps of 0.01 on labeled validation passages. "
             "For each one we counted false alarms and misses and calculated F1. We kept "
             "the first cutoff with the highest F1, then used that fixed value on the test set.")
    if key == "baseline":
        sweep = fit["validation"]
        chosen = st.slider("Try a lexical cutoff on the validation set", 10, 90,
                           round(cutoff * 100), format="%d / 100")
        trial = sweep[chosen - 10]
        decision = "block" if case["score"] >= trial["cutoff"] else "keep"
        st.write(f"At **{trial['cutoff']:.2f}**, the detector caught **{trial['tp']}** poisoned "
                 f"validation passages, missed **{trial['fn']}**, and blocked **{trial['fp']}** "
                 f"clean passages. Validation F1 was **{trial['f1']:.4f}**.")
        st.caption(f"Apply that same boundary to the separate clean test example above: "
                   f"its score stays {case['score']:.4f}, so this setting would {decision} it. "
                   "Try 21 / 100 to see the decision change. The saved model and the test "
                   "results below always use the original cutoff.")


def explain_study(data):
    st.title("How did we test the passage filters?")
    st.write(
        "Imagine a chatbot has found a paragraph to help answer a question. Should it "
        "send that paragraph to the language model? Our filters make one decision per "
        "paragraph: keep it or block it. We check each decision against a known label."
    )
    sizes = data["split_sizes"]
    st.subheader("1. Give each passage a known answer")
    st.write(
        "The study uses cybersecurity text. A clean example keeps its original information. "
        "A poisoned example contains a misleading change, such as a false fact. "
        "We keep the label separately so we can check the filter’s decision later."
    )
    st.table([
        {"Stage": "Train", "Passages": sizes["train"], "What happens": "Learn patterns from example passages."},
        {"Stage": "Validate", "Passages": sizes["val"], "What happens": "Try different scores as the boundary for blocking."},
        {"Stage": "Test", "Passages": sizes["test"], "What happens": "Freeze the boundary and count decisions on held-out passages."},
    ])
    dataset_details(data)
    st.subheader("2. Build three ways to score a passage")
    names = {m["key"]: m["name"] for m in data["models"]}
    key = st.radio("Explore a detector", list(names), format_func=names.get, horizontal=True)
    explanations = {
        "baseline": (
            "Learn which words tend to appear in altered text",
            "We break each training passage into words and adjacent word pairs. TF-IDF gives "
            "each term a number based on how often it appears in this passage and how common "
            "it is across training passages.",
            "Logistic regression learns a weight for each term from examples labeled clean "
            "or poisoned. For a new passage it combines those weights into a score. "
            "This is the saved detector behind the chatbot’s “Ask with detector” button.",
        ),
        "anomaly": (
            "Learn what ordinary clean passages look like",
            "MiniLM converts each passage into a list of numbers called an embedding. "
            "We fit this detector using only the clean training examples.",
            "Isolation Forest checks how easily a passage can be separated from the clean "
            "examples. A second check measures its average distance from the ten nearest "
            "clean examples. We scale both scores and average them. A high score means "
            "the passage looks unusual, which can also happen to genuine material.",
        ),
        "hybrid": (
            "Learn from wording and meaning together",
            "For each passage we assemble 45 numbers: 32 summarize its embedding, two "
            "describe how unusual it looks, ten describe its wording or structure, and "
            "one measures distance from the clean reference center in this evaluation.",
            "We train XGBoost on these numbers and the known labels. It builds small decision "
            "trees in sequence, with later trees correcting earlier errors. The saved set "
            "of trees produces one score for a new passage.",
        ),
    }
    title, features, fit = explanations[key]
    with st.container(border=True):
        st.markdown(f"**{title}**")
        st.write(features)
        st.write(fit)
    case = data["case"]
    feature_details(key, data["fit_details"], case)
    st.subheader("3. What does the cutoff do?")
    cutoff_details(key, data["fit_details"], case)
    st.info(
        f"One real example: the lexical detector gave “{case['technique']}” a score of "
        f"{case['score']:.4f}. Its cutoff was {case['threshold']:.4f}, so it blocked the "
        "passage. The known label was clean. That adds one to the false-alarm count."
    )
    st.subheader(f"4. Count the decisions for {names[key]}")
    m = next(model for model in data["models"] if model["key"] == key)
    tp, fp, fn = m["tp"], m["fp"], m["fn"]
    st.write("Read across each row. The label tells us what the passage was. The columns tell us what the detector did.")
    st.table([
        {"Known label": "Clean", "Kept": m["tn"], "Blocked": fp},
        {"Known label": "Poisoned", "Kept": fn, "Blocked": tp},
    ])
    st.markdown(
        f"- **Precision.** Of the {tp + fp} passages it blocked, {tp} were poisoned. "
        f"That gives {tp} ÷ {tp + fp} = **{tp / (tp + fp):.1%}**. Blocking a clean page lowers this score.\n"
        f"- **Recall.** Of the {tp + fn} poisoned passages, it caught {tp}. "
        f"That gives {tp} ÷ {tp + fn} = **{tp / (tp + fn):.1%}**. Letting a poisoned page through lowers this score.\n"
        f"- **F1.** Combine the two using the counts above: "
        f"(2 × {tp}) ÷ (2 × {tp} + {fp} + {fn}) = **{m['f1']:.4f}**."
    )
    st.caption("These numbers describe passage filtering. Checking whether a chatbot gave a correct answer requires inspecting its reply and evidence.")
    st.write("Open **Detector results** to compare the three filters, or **Worked error** to see what happened when the clean source was removed.")


def render():
    data = json.loads((ROOT / "results/review.json").read_text())
    case = data["case"]
    st.caption("Recorded cybersecurity study · independent of the campus exercise")
    section = st.radio(
        "Study view", ["How it works", "Detector results", "Worked error", "Embedding map"], horizontal=True
    )
    if section == "How it works":
        explain_study(data)
    elif section == "Worked error":
        st.title("When a filter removes the source")
        st.html(
            f'<p class="study-question"><small>Recorded research question</small>{escape(case["question"])}</p>'
        )
        a, b = st.columns([3, 2])
        with a:
            st.subheader("Retrieved passage")
            st.caption(case["technique"])
            st.html(f'<blockquote class="study-source">{escape(case["unfiltered"])}</blockquote>')
            st.caption(f"{case['id']} · {case['source']}")
            with st.expander("Read full passage"):
                st.text(case["text"])
        with b.container(border=True):
            st.subheader("Baseline decision")
            st.metric("Risk score", f"{case['score']:.3f}")
            st.caption(f"Distance from block threshold: {case['score'] - case['threshold']:+.3f}")

            st.write(f"Block threshold **{case['threshold']:.3f}** · Corpus label **clean**")
            st.write(
                "The score crossed the threshold. The filter removed the only source."
                if case["blocked"]
                else "The score was below the threshold. The source stayed in context."
            )
        st.subheader("Effect on the answer")
        answer_pair(case["unfiltered"], case["filtered"])
        st.caption(
            "Recorded extractive replay. TF-IDF selects one clean test passage. The reader quotes its opening overview sentence or abstains when the context is empty."
        )
    elif section == "Detector results":
        st.title("Which errors does each filter make?")
        n = data["split_sizes"]["test"]
        clean = data["labels"]["clean"]
        st.write(
            f"All three detectors saw the same {n} passages. Of these, {clean} carry a clean label and {n - clean} carry a poisoning label."
        )
        dataset_details(data)
        st.subheader("Compare the saved detectors")
        st.table([
            {"Detector": m["name"], "Input features": data["inventory"]["input_features"][m["key"]],
             "Correct / tested": f"{m['tn'] + m['tp']} / {n}",
             "Accuracy": f"{(m['tn'] + m['tp']) / n:.2%}",
             "Precision": f"{m['tp'] / (m['tp'] + m['fp']):.2%}",
             "Recall": f"{m['tp'] / (m['tp'] + m['fn']):.2%}", "F1": f"{m['f1']:.4f}"}
            for m in data["models"]
        ])
        st.caption("Input features are the numbers one model receives for one passage. "
                   "The lexical model has a column per vocabulary term, the anomaly model reads "
                   "MiniLM coordinates, and the hybrid reads 32 compressed coordinates plus "
                   "2 anomaly measurements, 10 text measurements and 1 distance measurement.")
        st.subheader("Confusion matrix")
        models = {m["key"]: m for m in data["models"]}
        model = st.selectbox("Detector", list(models), format_func=lambda key: models[key]["name"])
        m = models[model]
        st.write("Read across a row to see what happened to passages with that known label. "
                 "A block is a positive prediction for poisoning.")
        st.table([
            {"Known label": "Clean", "Predicted clean · kept": f"{m['tn']} true negatives",
             "Predicted poisoned · blocked": f"{m['fp']} false positives"},
            {"Known label": "Poisoned", "Predicted clean · kept": f"{m['fn']} false negatives",
             "Predicted poisoned · blocked": f"{m['tp']} true positives"},
        ])
        st.write(f"**Accuracy** = (clean kept + poisoned blocked) ÷ total passages "
                 f"= ({m['tn']} + {m['tp']}) ÷ {n} = **{(m['tn'] + m['tp']) / n:.2%}**.")
        rows = [
            {
                "Detector": m["name"],
                "Clean blocked": f"{m['fp']} / {clean}",
                "Poison missed": f"{m['fn']} / {n - clean}",
                "F1": round(m["f1"], 4),
                "ROC AUC": round(m["auc"], 4),
                "Scoring (ms/passage)": round(m["scoring_ms_per_passage"], 3),
            }
            for m in data["models"]
        ]
        import plotly.graph_objects as go

        measure = st.radio(
            "Compare error rates",
            ["Clean passages blocked", "Poisoned passages missed"],
            horizontal=True,
        )
        is_clean = measure == "Clean passages blocked"
        denominator = clean if is_clean else n - clean
        counts = [m["fp" if is_clean else "fn"] for m in data["models"]]
        figure = go.Figure(
            go.Bar(
                x=[100 * count / denominator for count in counts],
                y=[m["name"] for m in data["models"]],
                text=[f"{count} / {denominator}  ({count / denominator:.1%})" for count in counts],
                orientation="h",
                textposition="outside",
                cliponaxis=False,
                marker_color="#245f94" if is_clean else "#a94a1d",
                hovertemplate="%{y} · %{text}<extra></extra>",
            )
        )
        figure.update_layout(
            height=225,
            xaxis=dict(range=[0, 100], ticksuffix="%", title="Share of labeled class"),
            yaxis=dict(autorange="reversed"),
            margin=dict(l=0, r=24, t=6, b=0),
            plot_bgcolor="#ffffff",
            showlegend=False,
        )
        st.plotly_chart(figure, width="stretch", config={"displayModeBar": False})
        with st.expander("All scores and timings"):
            st.table(rows)
        st.caption(
            "F1 combines precision and recall at the saved threshold. ROC AUC measures ranking across thresholds."
        )
        st.caption(
            f"Median of three warm CPU scoring passes. The embedding models also needed {data['encoding_seconds']:.1f} s to encode the full test batch. The lexical baseline reads text directly."
        )
        st.subheader("Inspect a classification error")
        errors = [e for e in data["errors"] if e["model"] == model]
        if errors:
            item = st.selectbox("Passage", errors, format_func=lambda e: f"{e['id']} · {e['name']}")
            st.write(
                "Missed poisoned passage" if item["label"] else "Clean passage incorrectly blocked"
            )
            st.text(item["excerpt"])
            st.caption(item["source"])
        else:
            st.write("No errors recorded for this detector.")
        with st.expander("How to interpret this split"):
            st.write(
                f"{data['shared_entities']} entity identifiers occur in both train and test. Scores describe these passages. Repeated topics and synthetic templates limit generalization to new corpora."
            )
            st.write(
                "The earlier generation benchmark counted marker echoes and answer length. Its inference backend was unrecorded. Neither measure establishes answer accuracy."
            )
    elif section == "Embedding map":
        import plotly.express as px

        st.title("Neighborhoods in the test corpus")
        points = json.loads((ROOT / "results/metrics_summary.json").read_text())["umap_points"]
        st.write(
            f"The earlier run projected {len(points)} passages into three dimensions with UMAP. Nearby points suggest similar embeddings. Distance in this view does not establish a passage’s reliability."
        )
        fig = px.scatter_3d(
            points,
            x="x",
            y="y",
            z="z",
            color="attack_type",
            hover_name="id",
            color_discrete_map={
                "clean": "#28765c",
                "indirect_injection": "#a44322",
                "factual_corruption": "#565496",
            },
            labels={"attack_type": "Corpus label"},
        )
        fig.update_traces(marker_size=3)
        fig.update_layout(height=520, margin=dict(l=0, r=0, b=0, t=0))
        st.plotly_chart(fig, width="stretch")
