import json
from pathlib import Path
from typing import Any, Dict, List

import faiss
import numpy as np

from app.rag.chunker import chunk_text


class VectorIndex:
    def __init__(self, settings, embedder):
        self.settings = settings
        self.embedder = embedder
        self.index_path = settings.storage_dir / "faiss.index"
        self.docstore_path = settings.storage_dir / "docstore.json"
        self.index = None
        self.docstore: List[Dict[str, Any]] = []
        self.dimension = None

    def load(self) -> None:
        if self.index_path.exists() and self.docstore_path.exists():
            self.index = faiss.read_index(str(self.index_path))
            self.dimension = self.index.d
            self.docstore = json.loads(self.docstore_path.read_text(encoding="utf-8"))
        else:
            self.index = None
            self.docstore = []
            self.dimension = None

    def save(self) -> None:
        if self.index is None:
            return
        faiss.write_index(self.index, str(self.index_path))
        self.docstore_path.write_text(
            json.dumps(self.docstore, ensure_ascii=True, indent=2),
            encoding="utf-8",
        )

    def is_ready(self) -> bool:
        return self.index is not None and self.index.ntotal > 0

    def _ensure_index(self, dimension: int) -> None:
        if self.index is None:
            self.index = faiss.IndexFlatIP(dimension)
            self.dimension = dimension

    def _embed(self, texts: List[str]) -> np.ndarray:
        if self.embedder is None:
            raise ValueError("Embedding client not configured")
        embeddings = self.embedder.embed(texts)
        vectors = np.array(embeddings, dtype="float32")
        faiss.normalize_L2(vectors)
        return vectors

    def add_documents(self, docs: List[Dict[str, Any]]) -> int:
        if not docs:
            return 0
        vectors = self._embed([doc["text"] for doc in docs])
        self._ensure_index(vectors.shape[1])
        self.index.add(vectors)

        for doc in docs:
            if not doc.get("id"):
                doc["id"] = f"doc-{len(self.docstore) + 1}"
            doc.setdefault("metadata", {})
            self.docstore.append(doc)

        self.save()
        return len(docs)

    def search(self, query: str, top_k: int = 4) -> List[Dict[str, Any]]:
        if self.index is None or self.index.ntotal == 0:
            return []
        vector = self._embed([query])
        scores, indices = self.index.search(vector, top_k)
        results: List[Dict[str, Any]] = []
        for idx, score in zip(indices[0], scores[0]):
            if idx < 0:
                continue
            doc = self.docstore[idx]
            results.append(
                {
                    "id": doc.get("id", ""),
                    "text": doc.get("text", ""),
                    "metadata": doc.get("metadata", {}),
                    "score": float(score),
                }
            )
        return results


def load_documents_from_dir(data_dir: Path) -> List[Dict[str, Any]]:
    docs: List[Dict[str, Any]] = []
    if not data_dir.exists():
        return docs

    for path in sorted(data_dir.rglob("*")):
        if path.is_dir():
            continue
        suffix = path.suffix.lower()
        if suffix in {".md", ".txt"}:
            text = path.read_text(encoding="utf-8")
            docs.extend(_docs_from_text(text, path))
        elif suffix == ".json":
            docs.extend(_docs_from_json(path))

    return docs


def _docs_from_text(text: str, path: Path) -> List[Dict[str, Any]]:
    chunks = chunk_text(text)
    docs: List[Dict[str, Any]] = []
    for i, chunk in enumerate(chunks, start=1):
        docs.append(
            {
                "id": f"{path.stem}-{i}",
                "text": chunk,
                "metadata": {"source": path.name},
            }
        )
    return docs


def _docs_from_json(path: Path) -> List[Dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    items = raw if isinstance(raw, list) else [raw]
    docs: List[Dict[str, Any]] = []

    for i, item in enumerate(items, start=1):
        text = _json_item_to_text(item)
        for j, chunk in enumerate(chunk_text(text), start=1):
            docs.append(
                {
                    "id": f"{path.stem}-{i}-{j}",
                    "text": chunk,
                    "metadata": {"source": path.name},
                }
            )

    return docs


def _json_item_to_text(item: Any) -> str:
    if isinstance(item, dict):
        lines = []
        for key, value in item.items():
            if isinstance(value, (dict, list)):
                value_text = json.dumps(value, ensure_ascii=True)
            else:
                value_text = str(value)
            lines.append(f"{key}: {value_text}")
        return "\n".join(lines)

    if isinstance(item, list):
        return "\n".join(str(value) for value in item)

    return str(item)