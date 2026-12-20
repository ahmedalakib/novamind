"""Local Knowledge Base and lightweight RAG retrieval foundation."""

from __future__ import annotations

import re

from myai.core.database import Database
from myai.core.models import KnowledgeDocSummary, KnowledgeSearchResult

_WORD_RE = re.compile(r"[A-Za-z0-9_]{2,}")


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> list[str]:
    """Split text into overlapping character chunks suitable for local RAG."""
    cleaned = text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]
    chunks: list[str] = []
    start = 0
    step = max(1, chunk_size - overlap)
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        chunks.append(cleaned[start:end].strip())
        if end >= len(cleaned):
            break
        start += step
    return chunks


class KnowledgeService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def add_document(
        self,
        title: str,
        content: str,
        source_path: str | None = None,
    ) -> KnowledgeDocSummary:
        chunks = chunk_text(content)
        return self.db.add_knowledge_doc(
            title=title,
            content=content,
            source_path=source_path,
            chunk_count=max(1, len(chunks)),
        )

    def list_documents(self) -> list[KnowledgeDocSummary]:
        return self.db.list_knowledge_docs()

    def delete_document(self, doc_id: str) -> bool:
        return self.db.delete_knowledge_doc(doc_id)

    def search(self, query: str, limit: int = 5) -> list[KnowledgeSearchResult]:
        """Lightweight offline keyword retrieval over indexed document chunks."""
        terms = {t.lower() for t in _WORD_RE.findall(query)}
        if not terms:
            return []

        results: list[KnowledgeSearchResult] = []
        for doc_id, title, content in self.db.list_knowledge_contents():
            best_score = 0
            best_snippet = ""
            for chunk in chunk_text(content):
                lower = chunk.lower()
                score = sum(lower.count(term) for term in terms)
                if score > best_score:
                    best_score = score
                    best_snippet = chunk[:260].replace("\n", " ").strip()
            if best_score > 0:
                results.append(
                    KnowledgeSearchResult(
                        doc_id=doc_id,
                        title=title,
                        snippet=best_snippet + ("..." if len(best_snippet) >= 260 else ""),
                        score=best_score,
                    )
                )

        results.sort(key=lambda r: r.score, reverse=True)
        return results[:limit]
