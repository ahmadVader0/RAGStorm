"""Exercise service discovery without opening a socket or starting Ollama."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/run-lab.sh"


class LauncherTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "scripts").mkdir()
        shutil.copy2(SCRIPT, self.root / "scripts/run-lab.sh")
        (self.root / ".venv/bin").mkdir(parents=True)
        self.executable(
            "python",
            """echo "python $*" >> calls
if [[ "$*" == "-m src.classroom" ]]; then exit "$(cat state)"; fi
""",
        )

    def executable(self, name, body):
        p = self.root / ".venv/bin" / name
        p.write_text("#!/bin/bash\n" + body)
        p.chmod(0o755)

    def run_launcher(self, state, *args, host=""):
        (self.root / "state").write_text(str(state))
        result = subprocess.run(
            ["bash", "scripts/run-lab.sh", *args],
            cwd=self.root,
            env={"PATH": "/usr/bin:/bin", "HOME": str(self.root), "OLLAMA_HOST": host},
            text=True,
            capture_output=True,
            check=False,
            timeout=8,
        )
        return result.returncode, (self.root / "calls").read_text()

    def test_uses_existing_endpoint_without_cli(self):
        code, calls = self.run_launcher(0)
        self.assertEqual(code, 0)
        self.assertIn("-m streamlit run", calls)

    def test_check_only_does_not_start_app(self):
        code, calls = self.run_launcher(0, "--check")
        self.assertEqual(code, 0)
        self.assertEqual(calls.strip(), "python -m src.classroom")

    def test_missing_model_does_not_automatically_pull(self):
        self.executable("ollama", 'echo "ollama $*" >> calls\n')
        code, calls = self.run_launcher(2)
        self.assertEqual(code, 2)
        self.assertNotIn("ollama ", calls)
        self.assertNotIn("streamlit", calls)

    def test_requested_pull_uses_virtualenv_binary(self):
        self.executable("ollama", 'echo "ollama $*" >> calls\necho 0 > state\n')
        code, calls = self.run_launcher(2, "--pull")
        self.assertEqual(code, 0)
        self.assertIn("ollama pull llama3.2:1b", calls)

    def test_starts_project_runtime_when_local_service_is_down(self):
        self.executable("ollama", 'echo "ollama $*" >> calls\necho 0 > state\nexec sleep 15\n')
        code, calls = self.run_launcher(1)
        self.assertEqual(code, 0)
        self.assertIn("ollama serve", calls)
        self.assertIn("-m streamlit run", calls)
        self.assertNotIn("ollama pull", calls)

    def test_does_not_try_to_start_remote_address(self):
        self.executable("ollama", 'echo "ollama $*" >> calls\n')
        code, calls = self.run_launcher(1, host="http://lab-host:11434")
        self.assertEqual(code, 1)
        self.assertNotIn("ollama serve", calls)


if __name__ == "__main__":
    unittest.main()
