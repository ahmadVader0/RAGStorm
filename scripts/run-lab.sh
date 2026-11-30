#!/usr/bin/env bash
# Read metadata, start a local Ollama service if necessary, then open the workbench.
set -euo pipefail
cd "$(dirname "$0")/.."
python_bin=${PYTHON_BIN:-.venv/bin/python}
export OLLAMA_MODEL=${OLLAMA_MODEL:-llama3.2:1b}
custom_host=${OLLAMA_HOST:-}
export OLLAMA_HOST=${OLLAMA_HOST:-http://127.0.0.1:11434}
case "${1:-}" in
    ""|--check|--pull) ;;
    *) echo "Usage: scripts/run-lab.sh [--check | --pull]" >&2; exit 2 ;;
esac
if [[ ! -x "$python_bin" ]]; then
    echo "Create the Python environment using the README or set PYTHON_BIN to its executable." >&2
    exit 1
fi
if [[ "${1:-}" == "--check" ]]; then exec "$python_bin" -m src.classroom; fi

state=0
"$python_bin" -m src.classroom || state=$?
ollama_bin=${OLLAMA_BIN:-.venv/bin/ollama}
if [[ ! -x "$ollama_bin" ]]; then ollama_bin=$(command -v ollama || true); fi
service_pid=""
cleanup() {
    if [[ -n "$service_pid" ]]; then kill "$service_pid" 2>/dev/null || true; fi
}
trap cleanup EXIT

if [[ "$state" == 1 ]]; then
    if [[ -n "$custom_host" && "$custom_host" != "http://127.0.0.1:11434" && "$custom_host" != "127.0.0.1:11434" && "$custom_host" != "http://localhost:11434" && "$custom_host" != "localhost:11434" ]]; then
        echo "Start the configured Ollama service there or update OLLAMA_HOST." >&2
        exit 1
    fi
    if [[ -z "$ollama_bin" ]]; then
        echo "Start Ollama or set OLLAMA_BIN to its local executable." >&2
        exit 1
    fi
    "$ollama_bin" serve &
    service_pid=$!
    for attempt in {1..30}; do
        if ! kill -0 "$service_pid" 2>/dev/null; then echo "Ollama could not start." >&2; exit 1; fi
        state=0
        "$python_bin" -m src.classroom >/dev/null 2>&1 || state=$?
        if [[ "$state" != 1 ]]; then break; fi
        sleep 1
    done
fi

if [[ "$state" == 2 && "${1:-}" == "--pull" && -n "$ollama_bin" ]]; then
    "$ollama_bin" pull "$OLLAMA_MODEL"
    state=0
    "$python_bin" -m src.classroom || state=$?
fi
if [[ "$state" != 0 ]]; then
    if [[ "$state" == 2 ]]; then
        echo "Choose an installed OLLAMA_MODEL or rerun with --pull to download $OLLAMA_MODEL." >&2
    else
        echo "Ollama metadata is unavailable. Check the service and OLLAMA_HOST." >&2
    fi
    exit "$state"
fi
"$python_bin" -m streamlit run app/streamlit_app.py --server.address 127.0.0.1
