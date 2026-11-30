"""Illustrate the classroom architecture and reproduce charts from the detector manifest."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle

INK, BLUE, LIGHT, AMBER = "#243444", "#20597b", "#e9f2f7", "#944b1c"
ROOT = Path(__file__).resolve().parents[1]


def canvas(height):
    fig, ax = plt.subplots(figsize=(8.5, height))
    fig.subplots_adjust(left=0.025, right=0.975, top=0.97, bottom=0.03)
    ax.set(xlim=(0, 10), ylim=(0, 6))
    ax.axis("off")
    return fig, ax


def label(ax, x, y, text, size=10, **style):
    ax.text(x, y, text, ha="center", va="center", fontsize=size, color=INK, **style)


def box(ax, x, y, w, h, text, *, rounded=True):
    cls = FancyBboxPatch if rounded else Rectangle
    extra = {"boxstyle": "round,pad=0.025,rounding_size=0.12"} if rounded else {}
    ax.add_patch(
        cls((x - w / 2, y - h / 2), w, h, **extra, facecolor=LIGHT, edgecolor=BLUE, linewidth=1.2)
    )
    label(ax, x, y, text)


def arrow(ax, start, end, dashed=False):
    ax.annotate(
        "",
        xy=end,
        xytext=start,
        arrowprops=dict(
            arrowstyle="-|>",
            color=INK,
            lw=1.35,
            linestyle="--" if dashed else "-",
            shrinkA=0,
            shrinkB=0,
        ),
    )


def terminal(ax, xy, final=False):
    ax.add_patch(Circle(xy, 0.105, color=INK))
    if final:
        ax.add_patch(Circle(xy, 0.17, fill=False, edgecolor=INK))


def diamond(ax, x, y, text):
    ax.add_patch(
        Polygon(
            [(x - 1.48, y), (x, y + 0.64), (x + 1.48, y), (x, y - 0.64)],
            facecolor="#fff3df",
            edgecolor=AMBER,
        )
    )
    label(ax, x, y, text, size=9)


def save_image(fig, folder, name):
    folder.mkdir(parents=True, exist_ok=True)
    for extension in ("svg", "png"):
        fig.savefig(folder / f"{name}.{extension}", dpi=170, facecolor="white")
    plt.close(fig)


def deployment():
    fig, ax = canvas(3.0)
    for x, y, w, h, txt in [
        (1.22, 3.75, 2.05, 1.03, "«device»\nStudent browser"),
        (4.70, 3.75, 2.60, 1.03, "«process»\nStreamlit app"),
        (8.60, 5.12, 2.55, 0.94, "«service»\nOllama + model"),
        (8.60, 3.27, 2.55, 0.94, "«store»\nChroma index"),
        (4.70, 1.25, 2.6, 1.02, "«artifact»\nLexical detector"),
        (4.70, 5.33, 2.60, 0.83, "«encoder» MiniLM"),
        (8.60, 1.25, 2.55, 1.02, "«artifact»\nHandbook pages"),
    ]:
        box(ax, x, y, w, h, txt, rounded=False)
    arrow(ax, (2.25, 3.75), (3.4, 3.75))
    label(ax, 2.83, 4.13, "opens", size=8)
    arrow(ax, (6.0, 4.05), (7.32, 5.12))
    arrow(ax, (6.0, 3.55), (7.32, 3.27))
    arrow(ax, (4.70, 4.28), (4.70, 4.89))
    arrow(ax, (4.70, 3.22), (4.70, 1.78))
    arrow(ax, (7.30, 1.55), (5.91, 3.20))
    label(ax, 5.12, 2.52, "loads", size=8)
    label(ax, 7.15, 2.02, "reads", size=8)
    return (
        fig,
        """node "Student browser" as browser
node "Streamlit app" as app
node "Ollama + model" as ollama
node "MiniLM encoder" as encoder
database "Chroma index" as db
artifact "Lexical detector" as guard
artifact "Handbook pages" as handbook
browser --> app : opens
app --> ollama : generate
app --> db : retrieve
app --> guard : loads
app --> encoder : encode
app --> handbook : read pages""",
    )


def preparation():
    fig, ax = canvas(3.0)
    terminal(ax, (0.45, 4.42))
    for x, w, text in [
        (2.17, 2.28, "Read handbook\npage records"),
        (5.01, 2.35, "Keep page ID, title\nand source text"),
        (8.17, 2.65, "Encode page titles + text\nwith MiniLM"),
    ]:
        box(ax, x, 4.42, w, 1.08, text)
    for x1, x2 in [(0.56, 1.03), (3.34, 3.84), (6.20, 6.84)]:
        arrow(ax, (x1, 4.42), (x2, 4.42))
    box(ax, 8.17, 1.72, 2.65, 1.10, "Store vectors and\npage references")
    box(ax, 4.45, 1.72, 3.0, 1.10, "Index available for\nhandbook questions")
    arrow(ax, (8.17, 3.86), (8.17, 2.29))
    arrow(ax, (6.83, 1.72), (5.95, 1.72))
    arrow(ax, (2.94, 1.72), (1.77, 1.72))
    terminal(ax, (1.58, 1.72), True)
    return (
        fig,
        """start
:Read handbook page records;
:Keep page ID, title and source text;
:Encode page titles and text with MiniLM;
:Store vectors and page references;
:Index available for handbook questions;
stop""",
    )


def sequence():
    fig, ax = canvas(3.95)
    names = ["Student", "Streamlit", "MiniLM", "ChromaDB", "Detector", "Ollama"]
    xs = [0.73, 2.44, 4.15, 5.86, 7.57, 9.28]
    for x, name in zip(xs, names):
        box(ax, x, 5.55, 1.40, 0.52, name, rounded=False)
        ax.plot([x, x], [0.27, 5.27], color="#8797a2", lw=0.9, ls="--")
    events = [
        (0, 1, "Click one mode", False),
        (1, 2, "Encode question", False),
        (2, 1, "Question vector", True),
        (1, 3, "Find up to two matches", False),
        (3, 1, "Original text and source metadata", True),
        (1, 4, "Score each passage (detector mode)", False),
        (4, 1, "Keep / withhold", True),
        (1, 5, "Assemble prompt and send surviving text + question", False),
        (5, 1, "Live reply", True),
        (1, 0, "Show reply and evidence", True),
    ]
    lines = [f'participant "{name}" as p{i}' for i, name in enumerate(names)]
    for i, (a, b, title, dashed) in enumerate(events):
        y = 4.90 - i * 0.49
        arrow(ax, (xs[a], y), (xs[b], y), dashed)
        label(
            ax,
            (xs[a] + xs[b]) / 2,
            y + 0.16,
            title,
            size=8.3,
            bbox=dict(facecolor="white", edgecolor="none", pad=0.4),
        )
        lines.append(f"p{a} {'-->' if dashed else '->'} p{b} : {title}")
    return fig, "\n".join(lines)


def decision():
    fig, ax = canvas(3.5)
    terminal(ax, (0.46, 4.46))
    box(ax, 2.2, 4.46, 2.56, 0.98, "Score one passage")
    diamond(ax, 5.2, 4.46, "Score ≥ 0.190?")
    box(ax, 8.28, 4.46, 2.54, 0.98, "Withhold passage")
    box(ax, 5.2, 2.62, 2.52, 0.88, "Keep passage")
    box(ax, 7.56, 1.15, 3.34, 0.94, "Repeat for remaining passages")
    arrow(ax, (0.59, 4.46), (0.90, 4.46))
    arrow(ax, (3.51, 4.46), (3.70, 4.46))
    arrow(ax, (6.68, 4.46), (7.0, 4.46))
    label(ax, 6.86, 4.79, "yes", size=8)
    arrow(ax, (5.2, 3.80), (5.2, 3.09))
    label(ax, 5.43, 3.44, "no", size=8)
    arrow(ax, (5.2, 2.16), (6.20, 1.66))
    arrow(ax, (8.28, 3.95), (8.28, 1.64))
    arrow(ax, (5.88, 1.15), (4.51, 1.15))
    terminal(ax, (4.33, 1.15), True)
    return (
        fig,
        """start
:Score one passage;
if (Score ≥ 0.190?) then (yes)
:Withhold passage;
else (no)
:Keep passage;
endif
:Repeat for remaining passages;
stop""",
    )


def publish_figures(data):
    diagrams = ROOT / "docs/diagrams"
    for name, build in [
        ("deployment", deployment),
        ("index-activity", preparation),
        ("question-sequence", sequence),
        ("filter-decision", decision),
    ]:
        fig, body = build()
        save_image(fig, diagrams, name)
        (diagrams / f"{name}.puml").write_text(f"@startuml\n{body}\n@enduml\n")
    charts = ROOT / "docs/figures"
    models = data["models"]
    names = ["Lexical", "Anomaly", "Hybrid"]
    fig, axes = plt.subplots(1, 2, figsize=(8.3, 2.65), layout="constrained")
    for ax, title, k, den, color in zip(
        axes,
        ["Clean pages blocked", "Poisoned pages missed"],
        ["fp", "fn"],
        [data["labels"]["clean"], data["split_sizes"]["test"] - data["labels"]["clean"]],
        [BLUE, AMBER],
    ):
        vals = [m[k] for m in models]
        bars = ax.barh(names, [100 * v / den for v in vals], color=color, height=0.48)
        ax.bar_label(bars, labels=[f"{v}/{den}" for v in vals], padding=4, fontsize=9)
        ax.set(xlim=(0, 55), xlabel="Percent of that class", title=title)
        ax.invert_yaxis()
        ax.spines[["top", "right"]].set_visible(False)
    save_image(fig, charts, "class-errors")
    fig, axes = plt.subplots(1, 3, figsize=(8.3, 2.65), layout="constrained")
    for ax, m, name in zip(axes, models, names):
        values = [[m["tn"], m["fp"]], [m["fn"], m["tp"]]]
        ax.imshow(values, cmap="Blues", vmin=0, vmax=data["labels"]["clean"])
        ax.set(
            xticks=[0, 1],
            xticklabels=["Kept", "Blocked"],
            yticks=[0, 1],
            yticklabels=["Clean", "Poisoned"],
            title=name,
        )
        for r in range(2):
            for col in range(2):
                n = values[r][col]
                ax.text(
                    col,
                    r,
                    str(n),
                    ha="center",
                    va="center",
                    fontsize=13,
                    color="white" if n > data["labels"]["clean"] * 0.52 else INK,
                )
    save_image(fig, charts, "confusion-counts")
    fig, ax = plt.subplots(figsize=(8.3, 2.4), layout="constrained")
    values = [m["scoring_ms_per_passage"] for m in models]
    bars = ax.barh(names, values, color=[BLUE, "#627689", AMBER], height=0.5)
    ax.bar_label(bars, labels=[f"{v:.3f} ms" for v in values], padding=4)
    ax.set(
        xlabel="Milliseconds per passage, median of three warm passes", xlim=(0, max(values) * 1.28)
    )
    ax.spines[["top", "right"]].set_visible(False)
    ax.invert_yaxis()
    save_image(fig, charts, "scoring-time")
