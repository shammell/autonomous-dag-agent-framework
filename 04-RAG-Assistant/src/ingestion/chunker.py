import re
from typing import List
from pathlib import Path
from src.models import Chunk


class TextChunker:
    def __init__(self, chunk_size: int = 500, overlap: int = 50):
        self.chunk_size = chunk_size
        self.overlap = overlap
        self._sentence_pattern = re.compile(r'(?<=[.!?])\s+')

    def chunk_text(self, text: str, doc_id: str, filename: str) -> List[Chunk]:
        if not text or len(text) == 0:
            return []

        chunks = []

        if len(text) <= self.chunk_size:
            chunk = Chunk(
                text=text,
                start_char=0,
                end_char=len(text),
                source_document=filename,
            )
            chunks.append(chunk)
            return chunks

        sentences = self._sentence_pattern.split(text)

        if len(sentences) <= 1 or all(len(s.strip()) < 10 for s in sentences):
            for i in range(0, len(text), self.chunk_size - self.overlap):
                end = min(i + self.chunk_size, len(text))
                chunk_text = text[i:end]

                if chunk_text.strip():
                    chunk = Chunk(
                        text=chunk_text,
                        start_char=i,
                        end_char=end,
                        source_document=filename,
                    )
                    chunks.append(chunk)

                if end == len(text):
                    break

            return chunks

        current_chunk = ""
        current_start = 0

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            if not current_chunk:
                current_chunk = sentence
                current_start = text.find(sentence, current_start)
                continue

            test_chunk = current_chunk + " " + sentence

            if len(test_chunk) <= self.chunk_size:
                current_chunk = test_chunk
            else:
                chunk_end = current_start + len(current_chunk)
                chunk = Chunk(
                    text=current_chunk,
                    start_char=current_start,
                    end_char=chunk_end,
                    source_document=filename,
                )
                chunks.append(chunk)

                overlap_text = current_chunk[-self.overlap:] if len(current_chunk) > self.overlap else current_chunk
                current_chunk = overlap_text + " " + sentence
                current_start = chunk_end - len(overlap_text)

        if current_chunk.strip():
            chunk_end = current_start + len(current_chunk)
            chunk = Chunk(
                text=current_chunk,
                start_char=current_start,
                end_char=chunk_end,
                source_document=filename,
            )
            chunks.append(chunk)

        return chunks
