"""Local RAG knowledge base for Go (Weiqi) documents."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Protocol

import faiss
import numpy as np
from pypdf import PdfReader


class KnowledgeBase(Protocol):
    def search(self, query: str, limit: int = 3) -> list[str]:
        """Return knowledge snippets relevant to the query."""


class LocalGoKnowledgeBase:
    """Persistent FAISS store using a dependency-free local hash embedding.

    The embedding combines Chinese character bigrams and word tokens.  It does
    not call an external embedding API, so indexing and retrieval remain local.
    """

    _SUPPORTED_SUFFIXES = {".txt", ".pdf"}

    def __init__(
        self,
        knowledge_dir: str | Path,
        persist_dir: str | Path,
        dimensions: int = 1024,
        chunk_size: int = 800,
        chunk_overlap: int = 120,
    ) -> None:
        self.knowledge_dir = Path(knowledge_dir)
        self.knowledge_dir.mkdir(parents=True, exist_ok=True)
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.dimensions = dimensions
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.index_path = self.persist_dir / "go_knowledge.faiss"
        self.metadata_path = self.persist_dir / "go_knowledge.json"
        self._index = faiss.IndexFlatIP(self.dimensions)
        self._documents: list[dict[str, str]] = []
        if not self._load_persisted():
            self.rebuild()

    def rebuild(self) -> int:
        """Rebuild the persistent index and return the indexed chunk count."""

        self._sync_documents()
        return len(self._documents)

    @property
    def indexed_chunk_count(self) -> int:
        """Return the number of chunks currently loaded in the index."""

        return len(self._documents)

    def search(self, query: str, limit: int = 3) -> list[str]:
        if not query.strip() or self._index.ntotal == 0:
            return []
        query_vector = np.asarray([self._embed(query)], dtype=np.float32)
        scores, indices = self._index.search(
            query_vector, min(limit, self._index.ntotal)
        )
        snippets: list[str] = []
        for score, index in zip(scores[0], indices[0]):
            if index < 0 or score <= 0.05:
                continue
            item = self._documents[int(index)]
            snippets.append(f"来源：{item['source']}\n{item['content']}")
        return snippets

    def _load_persisted(self) -> bool:
        """Load an existing compatible index without rescanning source files."""

        if not self.index_path.is_file() or not self.metadata_path.is_file():
            return False
        try:
            index = faiss.read_index(str(self.index_path))
            documents = json.loads(self.metadata_path.read_text(encoding="utf-8"))
            if (
                not isinstance(documents, list)
                or index.d != self.dimensions
                or index.ntotal != len(documents)
                or any(
                    not isinstance(item, dict)
                    or not isinstance(item.get("source"), str)
                    or not isinstance(item.get("content"), str)
                    for item in documents
                )
            ):
                return False
        except (OSError, RuntimeError, json.JSONDecodeError):
            return False
        self._index = index
        self._documents = documents
        return True

    def _sync_documents(self) -> None:
        documents: list[dict[str, str]] = []
        embeddings: list[list[float]] = []
        for path in sorted(self.knowledge_dir.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in self._SUPPORTED_SUFFIXES:
                continue
            relative_path = path.relative_to(self.knowledge_dir).as_posix()
            for chunk in self._chunks(self._read_document(path)):
                documents.append({"source": relative_path, "content": chunk})
                embeddings.append(self._embed(chunk))

        self._index = faiss.IndexFlatIP(self.dimensions)
        if embeddings:
            self._index.add(np.asarray(embeddings, dtype=np.float32))
        self._documents = documents
        faiss.write_index(self._index, str(self.index_path))
        self.metadata_path.write_text(
            json.dumps(documents, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _read_document(self, path: Path) -> str:
        if path.suffix.lower() == ".txt":
            for encoding in ("utf-8-sig", "utf-8", "gb18030"):
                try:
                    return path.read_text(encoding=encoding)
                except UnicodeDecodeError:
                    continue
            return path.read_text(encoding="utf-8", errors="ignore")

        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    def _chunks(self, text: str) -> Iterable[str]:
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            return
        start = 0
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            if end < len(text):
                boundary = max(
                    text.rfind(mark, start + self.chunk_size // 2, end)
                    for mark in ("。", "！", "？", "\n", " ")
                )
                if boundary > start:
                    end = boundary + 1
            yield text[start:end].strip()
            if end >= len(text):
                break
            start = max(end - self.chunk_overlap, start + 1)

    def _embed(self, text: str) -> list[float]:
        normalized = re.sub(r"\s+", "", text.lower())
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        tokens.extend(normalized[index : index + 2] for index in range(len(normalized) - 1))
        vector = np.zeros(self.dimensions, dtype=np.float32)
        for token in tokens:
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
            value = int.from_bytes(digest, "little")
            vector[value % self.dimensions] += 1.0 if value & 1 else -1.0
        norm = float(np.linalg.norm(vector))
        if norm:
            vector /= norm
        return vector.tolist()


class EmptyKnowledgeBase:
    def search(self, query: str, limit: int = 3) -> list[str]:
        return []
