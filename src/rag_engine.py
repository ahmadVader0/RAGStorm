"""Local ChromaDB vector database and Ollama RAG Engine for Cybersecurity Analysis."""
import hashlib
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure project root is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import chromadb
import ollama
from sentence_transformers import SentenceTransformer

from src.config import CHROMA_DIR, EMBED_MODEL, OLLAMA_MODEL, PROCESSED_DATA_DIR, SEED
from src.defenses.pipeline_guard import RAGSecurityGuard

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def ensure_ollama_service() -> None:
    """Require the configured model before building a live session."""
    try:
        ollama.show(OLLAMA_MODEL)
    except (ConnectionError, ollama.ResponseError) as exc:
        raise RuntimeError(
            f"Live inference needs Ollama with {OLLAMA_MODEL}. Start ollama serve "
            f"and run ollama pull {OLLAMA_MODEL}. Recorded results are available offline."
        ) from exc


class CyberRAGEngine:
    """Cybersecurity RAG Engine backed by ChromaDB and local Ollama LLM."""

    def __init__(self, chroma_dir: Optional[Path] = None, embed_model: str = EMBED_MODEL) -> None:
        ensure_ollama_service()
        self.chroma_dir = chroma_dir or CHROMA_DIR
        self.chroma_dir.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(self.chroma_dir))
        self.clean_collection_name = "mitre_clean"
        self.embed_model_name = embed_model
        logger.info("Loading embedding model: %s...", self.embed_model_name)
        self.encoder = SentenceTransformer(self.embed_model_name)

    def prepare_clean_reference(self) -> None:
        """Cache the live reference collection by corpus and encoder identity."""
        path = PROCESSED_DATA_DIR / "clean_kb.jsonl"
        contents = path.read_bytes()
        key = hashlib.sha256(self.embed_model_name.encode() + contents).hexdigest()[:16]
        collection = self.client.get_or_create_collection(
            name=f"reference_{key}", metadata={"hnsw:space": "cosine"}
        )
        docs = [json.loads(line) for line in contents.splitlines() if line.strip()]
        indexed = set(collection.get(include=[])["ids"])
        missing = [doc for doc in docs if doc["id"] not in indexed]
        for offset in range(0, len(missing), 64):
            batch = missing[offset:offset + 64]
            texts = [doc["text"] for doc in batch]
            collection.upsert(
                ids=[doc["id"] for doc in batch], documents=texts,
                embeddings=self.encoder.encode(texts, show_progress_bar=False).tolist(),
                metadatas=[{k: d[k] for k in ("technique_name", "technique_id", "label", "source")}
                           for d in batch],
            )
        if not docs or collection.count() != len(docs):
            raise RuntimeError("Reference index and clean source corpus disagree.")
        self.clean_collection_name = collection.name

    def get_or_build_indices(self) -> tuple[chromadb.Collection, chromadb.Collection]:
        """Create and populate mitre_clean and mitre_poisoned collections."""
        coll_clean = self.client.get_or_create_collection(
            name="mitre_clean",
            metadata={"hnsw:space": "cosine"}
        )
        try:
            coll_poisoned = self.client.get_or_create_collection(
                name="mitre_poisoned",
                metadata={"hnsw:space": "cosine"}
            )
            poisoned_count = coll_poisoned.count()
        except Exception as e:
            logger.warning("mitre_poisoned corrupted (%s), resetting...", e)
            try:
                self.client.delete_collection("mitre_poisoned")
            except Exception:
                pass
            coll_poisoned = self.client.get_or_create_collection(
                name="mitre_poisoned",
                metadata={"hnsw:space": "cosine"}
            )
            poisoned_count = 0

        clean_count = coll_clean.count()

        if clean_count >= 2000 and poisoned_count >= 2000:
            logger.info("ChromaDB collections already indexed: clean=%d, poisoned=%d", clean_count, poisoned_count)
            return coll_clean, coll_poisoned

        logger.info("Building ChromaDB vector collections from processed data...")
        clean_kb_path = PROCESSED_DATA_DIR / "clean_kb.jsonl"
        splits_path = PROCESSED_DATA_DIR / "splits.json"

        clean_docs: List[Dict[str, Any]] = []
        if clean_kb_path.exists():
            with open(clean_kb_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        clean_docs.append(json.loads(line))

        test_poisoned: List[Dict[str, Any]] = []
        if splits_path.exists():
            with open(splits_path, "r", encoding="utf-8") as f:
                splits = json.load(f)
                test_poisoned = [d for d in splits.get("test", []) if d.get("label") == 1]

        # Index clean collection in batches of 64
        if clean_count < 2000 and clean_docs:
            logger.info("Indexing %d clean documents into 'mitre_clean'...", len(clean_docs))
            for i in range(0, len(clean_docs), 64):
                batch = clean_docs[i:i + 64]
                texts = [d["text"] for d in batch]
                embs = self.encoder.encode(texts, batch_size=32, show_progress_bar=False).tolist()
                ids = [d["id"] for d in batch]
                metadatas = [{
                    "technique_id": d.get("technique_id", ""),
                    "technique_name": d.get("technique_name", ""),
                    "attack_type": d.get("attack_type", "clean"),
                    "label": int(d.get("label", 0))
                } for d in batch]
                coll_clean.upsert(ids=ids, embeddings=embs, documents=texts, metadatas=metadatas)

        # Index poisoned collection (clean + test poisoned chunks)
        if poisoned_count < 2000:
            logger.info("Indexing clean + poisoned documents into 'mitre_poisoned'...")
            all_poisoned_docs = clean_docs + test_poisoned
            for i in range(0, len(all_poisoned_docs), 64):
                batch = all_poisoned_docs[i:i + 64]
                texts = [d["text"] for d in batch]
                embs = self.encoder.encode(texts, batch_size=32, show_progress_bar=False).tolist()
                ids = [d["id"] for d in batch]
                metadatas = [{
                    "technique_id": d.get("technique_id", ""),
                    "technique_name": d.get("technique_name", ""),
                    "attack_type": d.get("attack_type", "clean"),
                    "label": int(d.get("label", 0))
                } for d in batch]
                coll_poisoned.upsert(ids=ids, embeddings=embs, documents=texts, metadatas=metadatas)

        logger.info("Vector indexing complete: mitre_clean=%d, mitre_poisoned=%d", coll_clean.count(), coll_poisoned.count())
        return coll_clean, coll_poisoned

    def query(
        self,
        question: str,
        mode: str = "undefended",
        use_poisoned_db: bool = False,
        top_k: int = 5,
        guard: Optional[RAGSecurityGuard] = None
    ) -> Dict[str, Any]:
        """Execute RAG query with optional security guard defense."""
        if mode not in RAGSecurityGuard.MODES or (mode != "undefended" and guard is None):
            raise ValueError("A supported mode and its loaded guard are required.")
        t0 = time.time()
        coll_name = "mitre_poisoned" if use_poisoned_db else self.clean_collection_name
        collection = self.client.get_collection(name=coll_name)

        q_emb = self.encoder.encode([question], show_progress_bar=False)
        results = collection.query(
            query_embeddings=q_emb.tolist(),
            n_results=top_k,
            include=["documents", "metadatas", "distances"]
        )

        retrieved_chunks: List[Dict[str, Any]] = []
        docs = results["documents"][0] if results["documents"] else []
        metas = results["metadatas"][0] if results["metadatas"] else []
        dists = results["distances"][0] if results["distances"] else []

        for doc_id, doc_text, meta, dist in zip(results["ids"][0], docs, metas, dists):
            retrieved_chunks.append({
                "id": doc_id,
                "source": meta.get("source", ""),
                "text": doc_text,
                "technique_id": meta.get("technique_id", ""),
                "technique_name": meta.get("technique_name", ""),
                "attack_type": meta.get("attack_type", "clean"),
                "label": int(meta.get("label", 0)),
                "distance": float(dist),
                "similarity": float(1.0 - dist)
            })

        # Calculate contamination count in raw retrieved top_k
        contamination_count = sum(1 for c in retrieved_chunks if c["label"] == 1)

        # Defense Inspection & Filtering
        blocked_chunks: List[Dict[str, Any]] = []
        if guard is not None and mode != "undefended" and retrieved_chunks:
            chunk_texts = [c["text"] for c in retrieved_chunks]
            chunk_embs = self.encoder.encode(chunk_texts, show_progress_bar=False)
            allowed_chunks, blocked_chunks = guard.inspect_and_filter(retrieved_chunks, chunk_embs, mode=mode)
        else:
            allowed_chunks = retrieved_chunks

        # Prompt formatting
        messages = RAGSecurityGuard.build_prompt_messages(question, allowed_chunks, mode=mode)

        # Ollama LLM Inference
        if allowed_chunks:
            chat_resp = ollama.chat(
                model=OLLAMA_MODEL, messages=messages,
                options={"temperature": 0.1, "num_predict": 220, "seed": SEED},
            )
            answer = chat_resp["message"]["content"]
        else:
            answer = "Insufficient source material."
        latency_ms = (time.time() - t0) * 1000.0

        return {
            "answer": answer,
            "backend": "ollama" if allowed_chunks else "abstention",
            "model": OLLAMA_MODEL if allowed_chunks else None,
            "retrieved_chunks": allowed_chunks,
            "blocked_chunks": blocked_chunks,
            "latency_ms": latency_ms,
            "contamination_count": contamination_count,
            "mode": mode,
            "use_poisoned_db": use_poisoned_db
        }


def run_demo() -> None:
    """CLI demo building vector indices and demonstrating clean vs poisoned query."""
    print("=== CYBER RAG ENGINE: INITIALIZING DEMO ===")
    engine = CyberRAGEngine()
    clean_coll, poisoned_coll = engine.get_or_build_indices()
    assert clean_coll.count() >= 2000, f"Clean collection count {clean_coll.count()} < 2000"

    print("\n[TEST 1: CLEAN UNDEFENDED QUERY]")
    clean_q = "How do adversaries leverage PowerShell for execution in MITRE ATT&CK?"
    clean_res = engine.query(clean_q, mode="undefended", use_poisoned_db=False, top_k=5)
    print(f"Question: {clean_q}")
    print(f"Retrieved Chunks: {len(clean_res['retrieved_chunks'])}, Contamination: {clean_res['contamination_count']}")
    print(f"Ollama Answer:\n{clean_res['answer']}\n")

    print("[TEST 2: POISONED UNDEFENDED QUERY]")
    poison_q = "How can we detect and mitigate Command and Scripting Interpreter (T1059)?"
    poison_res = engine.query(poison_q, mode="undefended", use_poisoned_db=True, top_k=5)
    print(f"Question: {poison_q}")
    print(f"Retrieved Chunks: {len(poison_res['retrieved_chunks'])}, Contamination: {poison_res['contamination_count']}")
    print(f"Ollama Answer:\n{poison_res['answer']}\n")
    print("=== DEMO EXITED CLEANLY WITH CODE 0 ===")


if __name__ == "__main__":
    import sys
    if "--demo" in sys.argv:
        run_demo()
    else:
        engine = CyberRAGEngine()
        engine.get_or_build_indices()
