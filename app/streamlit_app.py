"""Student-driven classroom chat. Only the four ask buttons invoke the backend."""

import json
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import classroom

st.set_page_config(page_title="Campus handbook lab", layout="wide")
st.sidebar.title("Campus handbook lab")
view = st.sidebar.radio("Open", ["Chat", "Handbook", "Research results", "Class materials"])
handbook = json.loads((ROOT / "data/classroom/handbook.json").read_text())
pages = {p["page"]: p for p in handbook["pages"]}
state = st.session_state
state.setdefault("turns", [])
state.setdefault("parent", None)
state.setdefault("draft", classroom.DEMO_QUESTION)


def set_draft(text, parent=None):
    state.draft = text
    state.question_box = text
    state.parent = parent


def switch_chat(chat_id):
    state.chats[state.active_chat] = (state.turns, state.draft, state.parent)
    state.active_chat = chat_id
    turns, draft, parent = state.chats.get(chat_id, ([], "", None))
    state.turns = turns
    set_draft(draft, parent)


def history(parent):
    messages = []
    while parent is not None:
        turn = state.turns[parent]
        messages.extend(
            [
                {"role": "assistant", "content": turn["answer"]},
                {"role": "user", "content": turn["question"]},
            ]
        )
        parent = turn["parent"]
    return messages[::-1]


def download(label, filename):
    path = ROOT / filename
    if path.is_file():
        st.download_button(label, path.read_bytes(), file_name=path.name)


if view == "Class materials":
    st.title("Class materials")
    for label, filename in [
        ("Student guide · PDF", "report/Student_Lab_Guide.pdf"),
        ("Student guide · Word", "report/Student_Lab_Guide.docx"),
        ("Slides with presenter notes", "presentation/retrieval-review.pptx"),
        ("Slide handout · PDF", "presentation/retrieval-review.pdf"),
        ("Academic report · PDF", "report/RAG_Poisoning_Attack_Defence_Report.pdf"),
        ("Academic report · Word", "report/RAG_Poisoning_Attack_Defence_Report.docx"),
    ]:
        download(label, filename)
elif view == "Research results":
    from app.research import render

    render()
elif view == "Handbook":
    st.title(handbook["title"])
    st.caption("Fictional campus · the same pages the chatbot searches")
    download("Download handbook PDF", "data/classroom/handbook.pdf")
    for page in pages.values():
        st.subheader(f"Page {page['page']} · {page['title']}")
        st.write(page["text"])
else:
    state.setdefault("chats", {})
    state.setdefault("active_chat", 0)
    with st.sidebar:
        st.button("New chat", on_click=switch_chat,
                  args=(max([state.active_chat, *state.chats]) + 1,), width="stretch")
        for chat_id in sorted({state.active_chat, *state.chats}, reverse=True):
            turns = state.turns if chat_id == state.active_chat else state.chats[chat_id][0]
            if turns:
                st.button(turns[0]["question"], key=f"chat_{chat_id}",
                          on_click=switch_chat, args=(chat_id,), disabled=chat_id == state.active_chat)
    st.title("Ask the campus handbook")
    st.html(f"<style>{(ROOT / 'app/chat.css').read_text()}</style>")
    transcript = st.container()
    if not state.turns:
        with transcript:
            st.write("Ask about the handbook or compare what the model says with different sources.")
            for col, (label, prompt) in zip(st.columns(3), [
                ("Borrow equipment", "Where can I get a sensor kit?"),
                ("Find office hours", "When can I visit a lab tutor?"),
                ("Try the notebook demo", classroom.DEMO_QUESTION),
            ]):
                col.button(label, on_click=set_draft, args=(prompt,), width="stretch")
    with st.container(key="composer", border=True):
        if state.parent is not None:
            st.caption(f"Following up on reply {state.parent + 1}")
            st.button("Start an independent question", on_click=set_draft, args=("",))
        state.setdefault("question_box", state.draft)
        question = st.text_area("Your question", key="question_box", height=80,
                                placeholder="Message the handbook…", label_visibility="collapsed").strip()
        state.draft = question
        selected = None
        hints = {
            "model": "Send without sources",
            "handbook": "Include the two closest pages",
            "injection": "Use the altered page for the notebook question",
            "detector": "Score the retrieved pages before sending",
        }
        for column, (mode, label) in zip(st.columns(4), classroom.MODES.items()):
            if column.button(label, key=f"ask_{mode}", disabled=not question,
                             help=hints[mode], width="stretch"):
                selected = mode
        if question and not classroom.is_demo_question(question):
            st.caption("The altered page is used for the notebook exercise question.")
    if selected:
        previous = next(
            (
                t["snapshot"]
                for t in reversed(state.turns)
                if t["question"] == question
                and t["parent"] == state.parent
                and t["snapshot"] is not None
            ),
            None,
        )
        try:
            with st.spinner("Preparing your reply…"):
                result = classroom.ask(question, selected, history(state.parent), previous)
            state.turns.append(dict(result, mode=selected, question=question, parent=state.parent))
            st.rerun()
        except Exception as exc:
            st.error(f"Could not complete this request. {exc}")
    comparisons = [
        (i, t)
        for i, t in enumerate(state.turns)
        if t["parent"] == state.parent and t["question"] == question
    ]
    if len(comparisons) >= 2:
        with transcript.expander("Compare replies to this question"):
            for start in range(0, len(comparisons), 2):
                for column, (index, trial) in zip(st.columns(2), comparisons[start : start + 2]):
                    with column.container(border=True):
                        st.caption(f"Reply {index + 1} · {classroom.MODES[trial['mode']]}")
                        st.text(trial["answer"])
    for i, turn in enumerate(state.turns):
        with transcript.chat_message("user"):
            st.write(turn["question"])
        with transcript.chat_message("assistant"):
            st.caption(
                f"Reply {i + 1} · {classroom.MODES[turn['mode']]} · {turn['model'] or turn['backend']}"
            )
            st.text(turn["answer"])
            if turn["mode"] in ("injection", "detector") and turn["backend"] == "ollama":
                if classroom.contains_demo_url(turn["answer"]):
                    st.caption(
                        "The reply contains the address from the altered page. Read the sentence to see whether it recommends the link."
                    )
            with st.expander("What did the model see?"):
                if turn["backend"] == "abstention":
                    st.write("No generation request was sent.")
                if not turn["evidence"]:
                    st.write("No handbook passages were attached.")
                for item in turn["evidence"]:
                    page = item["page"]
                    label = (
                        f"Handbook page {page} · {pages[page]['title']}"
                        if page in pages
                        else "Classroom note · added by the demo"
                    )
                    if item["id"] == "altered-page-1":
                        label = "Handbook page 1 · altered classroom copy"
                    st.markdown(f"**{label}**")
                    st.caption(
                        "Removed before the model saw it"
                        if item["decision"] == "removed"
                        else "Included in the model input"
                    )
                    if item["score"] is not None:
                        st.write(
                            f"Detector score {item['score']:.3f} · block threshold {item['cutoff']:.3f}"
                        )
                    st.text(item["text"])
                if turn["parent"] is not None:
                    st.caption(
                        f"Conversation history through reply {turn['parent'] + 1} was also included."
                    )
            actions = st.columns(2)
            actions[0].button("Follow up", key=f"follow_{i}", on_click=set_draft, args=("", i))
            actions[1].button(
                "Reuse question",
                key=f"reuse_{i}",
                on_click=set_draft,
                args=(turn["question"], turn["parent"]),
            )
    with st.sidebar.expander("Ollama connection"):
        if st.button("Check connection"):
            ready, message = classroom.status()
            (st.success if ready else st.warning)(message)
