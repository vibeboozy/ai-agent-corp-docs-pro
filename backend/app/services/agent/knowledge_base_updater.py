# ANCHOR: services.agent.knowledge_base_updater
# PURPOSE: Update KB when expert answers escalation
# Dependencies: TextChunker, EmbeddingGenerator, QdrantIndexer
# CRITICAL: Process expert answers and add to Qdrant
# DO: Chunk and embed new knowledge
# DONT: Skip KB update after expert answer

from datetime import datetime, timezone

from app.services.document.embedding_generator import embedding_generator
from app.services.document.qdrant_indexer import qdrant_indexer
from app.services.document.text_chunker import text_chunker
from app.utils.logging import get_logger

logger = get_logger(__name__)

_expert_knowledge_cache: list[dict] = []


def check_expert_knowledge(query: str) -> bool:
    query_lower = query.lower()
    for item in _expert_knowledge_cache:
        if any(keyword.lower() in query_lower for keyword in item.get("keywords", [])):
            return True
    return False


async def add_to_knowledge_base(
    question: str,
    answer: str,
    source_name: str,
    keywords: list[str] | None = None,
) -> None:
    full_text = f"Вопрос: {question}\n\nОтвет: {answer}"

    chunks = text_chunker.chunk_text(
        full_text,
        {
            "source_type": "expert_answer",
            "source_name": source_name,
            "indexed_at": datetime.now(timezone.utc).isoformat(),
        },
    )

    if not chunks:
        logger.warning("no_chunks_generated", source=source_name)
        return

    chunks_with_embeddings = await embedding_generator.generate_chunk_embeddings(chunks)

    await qdrant_indexer.index_chunks(chunks_with_embeddings, f"expert_{datetime.now(timezone.utc).timestamp()}")

    _expert_knowledge_cache.append({
        "question": question,
        "answer": answer,
        "source": source_name,
        "keywords": keywords or [],
    })

    logger.info("expert_knowledge_indexed", source=source_name, chunk_count=len(chunks))


class KnowledgeBaseUpdater:
    async def add_expert_answer(
        self,
        question: str,
        answer: str,
        source_name: str,
    ) -> None:
        await add_to_knowledge_base(question, answer, source_name)

    async def reindex_all(self) -> None:
        logger.info("reindex_requested")
        pass


knowledge_base_updater = KnowledgeBaseUpdater()