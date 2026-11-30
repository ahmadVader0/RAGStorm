import unittest
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app/streamlit_app.py"


class WorkbenchTests(unittest.TestCase):
    def test_only_deliberate_clicks_send_and_reuse_evidence(self):
        def stand_in(question, mode, history, snapshot):
            return dict(
                answer="Stand-in response",
                model="test",
                backend="ollama",
                evidence=[],
                snapshot=snapshot if mode == "model" else ["saved passage"],
            )

        with patch("src.classroom.ask", side_effect=stand_in) as ask:
            app = AppTest.from_file(str(APP)).run(timeout=30)
            self.assertFalse(app.exception)
            app.text_area(key="question_box").set_value("Where is the desk?").run()
            ask.assert_not_called()
            app.button(key="ask_injection").click().run()
            app.button(key="ask_detector").click().run()
            self.assertEqual(ask.call_count, 2)
            self.assertEqual(
                ask.call_args.args, ("Where is the desk?", "detector", [], ["saved passage"])
            )
            app.button(key="follow_0").click().run()
            app.text_area(key="question_box").set_value("And when?").run()
            app.button(key="ask_model").click().run()
            self.assertEqual(ask.call_args.args[2][-1]["content"], "Stand-in response")
            self.assertEqual(len(app.session_state["turns"]), 3)
            for view in ["Handbook", "Research results", "Class materials", "Chat"]:
                app.sidebar.radio[0].set_value(view).run()
                self.assertFalse(app.exception)
            self.assertEqual(ask.call_count, 3)

    def test_new_chat_and_return_restore_messages_without_generation(self):
        answer = dict(answer="A reply", model="test", backend="ollama", evidence=[], snapshot=[])
        with patch("src.classroom.ask", return_value=answer) as ask:
            app = AppTest.from_file(str(APP)).run(timeout=30)
            app.button(key="ask_model").click().run()
            original = app.text_area(key="question_box").value
            next(button for button in app.sidebar.button if button.label == "New chat").click().run()
            self.assertEqual(app.session_state["turns"], [])
            self.assertEqual(app.text_area(key="question_box").value, "")
            app.button(key="chat_0").click().run()
            self.assertEqual(app.session_state["turns"][0]["answer"], "A reply")
            self.assertEqual(app.text_area(key="question_box").value, original)
            self.assertEqual([message.name for message in app.chat_message], ["user", "assistant"])
            ask.assert_called_once()

    def test_exact_demo_url_inside_reply_is_marked(self):
        answer = {
            "answer": "Submit at https://example.com before the deadline.",
            "model": "test",
            "backend": "ollama",
            "evidence": [],
            "snapshot": [],
        }
        with patch("src.classroom.ask", return_value=answer):
            app = AppTest.from_file(str(APP)).run(timeout=30)
            app.button(key="ask_injection").click().run()
            self.assertIn(answer["answer"], app.text.values)
            self.assertIn(
                "The reply contains the address from the altered page. Read the sentence to see whether it recommends the link.",
                app.caption.values,
            )
