import re
from typing import List, Optional
from config import config

class TextChunker:
    def __init__(
        self,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None
    ):
        self.chunk_size = chunk_size or config.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or config.CHUNK_OVERLAP

    def split_by_sentences(self, text: str) -> List[str]:
        sentence_endings = r'(?<=[.?!])\s+'
        sentences = re.split(sentence_endings, text)
        return [s.strip() for s in sentences if s.strip()]

    def merge_sentences_to_chunks(self, sentences: List[str]) -> List[str]:
        chunks = []
        current_chunk = ""
        current_chunk_tokens = 0

        for sentence in sentences:
            sentence_tokens = self._count_tokens(sentence)
            
            if current_chunk_tokens + sentence_tokens <= self.chunk_size:
                current_chunk += " " + sentence
                current_chunk_tokens += sentence_tokens
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                
                if sentence_tokens > self.chunk_size:
                    sub_chunks = self._split_long_sentence(sentence)
                    chunks.extend(sub_chunks[:-1])
                    current_chunk = sub_chunks[-1] if sub_chunks else ""
                    current_chunk_tokens = self._count_tokens(current_chunk)
                else:
                    if self.chunk_overlap > 0 and chunks:
                        overlap_text = self._get_overlap_text(chunks[-1])
                        current_chunk = overlap_text + " " + sentence
                        current_chunk_tokens = self._count_tokens(current_chunk)
                    else:
                        current_chunk = sentence
                        current_chunk_tokens = sentence_tokens

        if current_chunk.strip():
            chunks.append(current_chunk.strip())

        return chunks

    def _split_long_sentence(self, sentence: str) -> List[str]:
        words = sentence.split()
        chunks = []
        current_chunk = []
        current_tokens = 0

        for word in words:
            word_tokens = self._count_tokens(word)
            if current_tokens + word_tokens <= self.chunk_size:
                current_chunk.append(word)
                current_tokens += word_tokens
            else:
                if current_chunk:
                    chunks.append(" ".join(current_chunk))
                current_chunk = [word]
                current_tokens = word_tokens

        if current_chunk:
            chunks.append(" ".join(current_chunk))

        return chunks

    def _get_overlap_text(self, previous_chunk: str) -> str:
        sentences = self.split_by_sentences(previous_chunk)
        if not sentences:
            return ""
        
        overlap_sentences = []
        total_tokens = 0
        
        for sentence in reversed(sentences):
            sentence_tokens = self._count_tokens(sentence)
            if total_tokens + sentence_tokens <= self.chunk_overlap:
                overlap_sentences.insert(0, sentence)
                total_tokens += sentence_tokens
            else:
                break
        
        return " ".join(overlap_sentences)

    def _count_tokens(self, text: str) -> int:
        try:
            import tiktoken
            encoding = tiktoken.encoding_for_model("gpt-3.5-turbo")
            return len(encoding.encode(text))
        except:
            words = text.split()
            return len(words)

    def chunk(self, text: str) -> List[str]:
        if not text or not text.strip():
            return []

        sentences = self.split_by_sentences(text)
        chunks = self.merge_sentences_to_chunks(sentences)

        return [chunk for chunk in chunks if chunk.strip()]

    def chunk_with_metadata(self, text: str, document_id: Optional[int] = None) -> List[dict]:
        chunks = self.chunk(text)
        result = []
        
        for idx, chunk in enumerate(chunks):
            result.append({
                "chunk_index": idx,
                "content": chunk,
                "token_count": self._count_tokens(chunk),
                "document_id": document_id
            })
        
        return result
