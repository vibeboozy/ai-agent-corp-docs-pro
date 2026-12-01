# ANCHOR: services.document.text_chunker
# PURPOSE: Split documents into chunks with overlap
# Dependencies: None
# CRITICAL: Use fixed chunk_size=512, overlap=128
# DO: Preserve metadata (title, section, page)
# DONT: Change chunk parameters without reindexing

from app.core.config import get_settings

settings = get_settings()

CHUNK_SIZE = settings.chunk_size
CHUNK_OVERLAP = settings.chunk_overlap


class TextChunker:
    def chunk_text(self, text: str, metadata: dict | None = None) -> list[dict]:
        if not text or not text.strip():
            return []

        chunks = []
        words = text.split()
        current_chunk = []
        current_size = 0

        for i, word in enumerate(words):
            word_len = len(word)
            if current_size + word_len + len(current_chunk) > CHUNK_SIZE:
                chunk_text = " ".join(current_chunk)
                chunks.append(
                    {
                        "text": chunk_text,
                        "chunk_index": len(chunks),
                        "metadata": metadata or {},
                    }
                )

                overlap_words = current_chunk[-CHUNK_OVERLAP:] if len(current_chunk) > CHUNK_OVERLAP else current_chunk
                current_chunk = overlap_words + [word]
                current_size = sum(len(w) for w in current_chunk)
            else:
                current_chunk.append(word)
                current_size += word_len

        if current_chunk:
            chunks.append(
                {
                    "text": " ".join(current_chunk),
                    "chunk_index": len(chunks),
                    "metadata": metadata or {},
                }
            )

        return chunks

    def chunk_document(self, content: str, document_metadata: dict) -> list[dict]:
        paragraphs = content.split("\n\n")
        all_chunks = []
        current_position = 0

        for para in paragraphs:
            para = para.strip()
            if not para:
                current_position += 2
                continue

            chunks = self.chunk_text(para, document_metadata)

            for chunk in chunks:
                chunk["metadata"]["position"] = current_position
                all_chunks.append(chunk)

            current_position += len(para) + 2

        return all_chunks


text_chunker = TextChunker()