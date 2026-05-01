import numpy as np
from typing import List, Optional
from config import config

class Vectorizer:
    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or config.EMBEDDING_MODEL
        self._model = None
        self._dimension = config.EMBEDDING_DIMENSION

    @property
    def model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.model_name)
        return self._model

    @property
    def dimension(self) -> int:
        return self._dimension

    def embed(self, text: str) -> np.ndarray:
        if not text or not text.strip():
            return np.zeros(self.dimension, dtype=np.float32)
        
        embedding = self.model.encode(text, convert_to_numpy=True)
        return embedding.astype(np.float32)

    def embed_batch(self, texts: List[str]) -> List[np.ndarray]:
        if not texts:
            return []
        
        embeddings = self.model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
        
        if isinstance(embeddings, np.ndarray) and embeddings.ndim == 2:
            return [embeddings[i].astype(np.float32) for i in range(embeddings.shape[0])]
        else:
            return [e.astype(np.float32) for e in embeddings]

    def embed_with_metadata(self, texts: List[str], chunk_indices: List[int]) -> List[dict]:
        if len(texts) != len(chunk_indices):
            raise ValueError("The number of texts must match the number of chunk indices")
        
        embeddings = self.embed_batch(texts)
        
        results = []
        for text, chunk_idx, embedding in zip(texts, chunk_indices, embeddings):
            results.append({
                "chunk_index": chunk_idx,
                "content": text,
                "embedding": embedding,
                "token_count": self._count_tokens(text)
            })
        
        return results

    def _count_tokens(self, text: str) -> int:
        try:
            import tiktoken
            encoding = tiktoken.encoding_for_model("gpt-3.5-turbo")
            return len(encoding.encode(text))
        except:
            words = text.split()
            return len(words)

    def cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        if np.linalg.norm(a) == 0 or np.linalg.norm(b) == 0:
            return 0.0
        
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

    def normalize(self, embedding: np.ndarray) -> np.ndarray:
        norm = np.linalg.norm(embedding)
        if norm == 0:
            return embedding
        return embedding / norm
