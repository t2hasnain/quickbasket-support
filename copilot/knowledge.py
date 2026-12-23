"""Help center knowledge base indexing and search (Feature 4: K1-K8)."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


def _extract_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# ") and not stripped.startswith("## "):
            return stripped[2:].strip()
    return fallback


def load_help_pages(folder: str | Path = "data/help") -> list[Document]:
    """Load one Document per Markdown file in `folder` with `file` and `title` metadata."""
    base = Path(folder)
    if not base.exists():
        return []
    pages: list[Document] = []
    for path in sorted(base.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        title = _extract_title(content, path.stem)
        pages.append(
            Document(
                page_content=content,
                metadata={"file": path.name, "title": title},
            )
        )
    return pages


def _split_by_h2(text: str) -> list[tuple[str, str]]:
    """Split markdown text into (heading, section_body) tuples at `## ` boundaries."""
    matches = list(re.finditer(r"(?m)^##\s+(.+)$", text))
    if not matches:
        return [("", text.strip())]

    sections: list[tuple[str, str]] = []
    preamble = text[: matches[0].start()].strip()
    if preamble:
        sections.append(("Overview", preamble))

    for idx, match in enumerate(matches):
        heading = match.group(1).strip()
        start = match.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        if body:
            sections.append((heading, body))
    return sections


def split_pages(pages: list[Document], max_chars: int = 800) -> list[Document]:
    """Split help pages at `## ` headings and enforce `max_chars` with RecursiveCharacterTextSplitter."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=max_chars,
        chunk_overlap=min(80, max_chars // 10),
    )
    chunks: list[Document] = []
    for page in pages:
        file_name = page.metadata.get("file", "")
        title = page.metadata.get("title", "")
        for heading, section_text in _split_by_h2(page.page_content):
            source = f"{title} › {heading}" if heading else title
            meta = {
                "file": file_name,
                "title": title,
                "heading": heading,
                "source": source,
            }
            if len(section_text) <= max_chars:
                chunks.append(Document(page_content=section_text, metadata=meta))
            else:
                for piece in splitter.split_text(section_text):
                    chunks.append(Document(page_content=piece, metadata=dict(meta)))
    return chunks


def build_index(
    client: Any,
    embeddings: Any,
    collection: str | None = None,
    folder: str | Path = "data/help",
) -> dict[str, int]:
    """Rebuild the Weaviate help collection from `folder` and return counts."""
    target_collection = collection or os.getenv("WEAVIATE_COLLECTION", "QuickBasketHelp")
    pages = load_help_pages(folder)
    chunks = split_pages(pages)

    if client.collections.exists(target_collection):
        client.collections.delete(target_collection)

    if getattr(client, "is_fake", False):
        vectors = embeddings.embed_documents([doc.page_content for doc in chunks])
        client.upsert_chunks(target_collection, chunks, vectors)
    else:
        from langchain_weaviate import WeaviateVectorStore
        from weaviate.classes.config import Configure, DataType, Property

        client.collections.create(
            name=target_collection,
            vector_config=Configure.Vectors.self_provided(),
            properties=[
                Property(name="text", data_type=DataType.TEXT),
                Property(name="file", data_type=DataType.TEXT),
                Property(name="title", data_type=DataType.TEXT),
                Property(name="heading", data_type=DataType.TEXT),
                Property(name="source", data_type=DataType.TEXT),
            ],
        )
        WeaviateVectorStore.from_documents(
            chunks,
            embeddings,
            client=client,
            index_name=target_collection,
            text_key="text",
        )

    return {"pages": len(pages), "chunks": len(chunks)}


class HelpSearch:
    """Semantic search over indexed QuickBasket help center pages."""

    def __init__(
        self,
        client: Any,
        embeddings: Any,
        collection: str | None = None,
        min_score: float | None = None,
    ) -> None:
        self.client = client
        self.embeddings = embeddings
        self.collection = collection or os.getenv("WEAVIATE_COLLECTION", "QuickBasketHelp")
        self.min_score = (
            min_score
            if min_score is not None
            else float(os.getenv("MIN_SCORE", "0.45"))
        )

    def search(self, query: str) -> dict[str, Any]:
        """Return up to 3 matching help excerpts, or `found=False` below `min_score`."""
        if not query or not query.strip():
            return {"found": False, "results": [], "error": None}

        try:
            if getattr(self.client, "is_fake", False):
                qvec = self.embeddings.embed_query(query)
                pairs = self.client.similarity_search_with_scores(
                    self.collection, qvec, k=3
                )
            else:
                from langchain_weaviate import WeaviateVectorStore

                store = WeaviateVectorStore(
                    client=self.client,
                    index_name=self.collection,
                    text_key="text",
                    embedding=self.embeddings,
                )
                pairs = store.similarity_search_with_relevance_scores(query, k=3)

            results = [
                {
                    "text": doc.page_content,
                    "source": doc.metadata.get("source", ""),
                    "file": doc.metadata.get("file", ""),
                    "score": round(float(score), 4),
                }
                for doc, score in pairs
            ]
            results.sort(key=lambda item: item["score"], reverse=True)

            if not results or results[0]["score"] < self.min_score:
                return {"found": False, "results": [], "error": None}

            return {"found": True, "results": results[:3], "error": None}
        except Exception as exc:
            return {"found": False, "results": [], "error": str(exc)}
