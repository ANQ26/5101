import os
import uuid
import numpy as np
from typing import List, Dict, Optional, Tuple
from config import config
from utils.vectorizer import Vectorizer

class VectorStore:
    def __init__(self, dimension: Optional[int] = None):
        self.dimension = dimension or config.EMBEDDING_DIMENSION
        self._index = None
        self._metadata = {}
        self._index_path = config.FAISS_INDEX_PATH

    @property
    def index(self):
        if self._index is None:
            import faiss
            if os.path.exists(self._index_path):
                try:
                    self._index = faiss.read_index(self._index_path)
                    self._load_metadata()
                except:
                    self._index = faiss.IndexFlatL2(self.dimension)
            else:
                self._index = faiss.IndexFlatL2(self.dimension)
        return self._index

    def _load_metadata(self):
        metadata_path = self._index_path + "_metadata.npy"
        if os.path.exists(metadata_path):
            self._metadata = np.load(metadata_path, allow_pickle=True).item()

    def _save_metadata(self):
        os.makedirs(os.path.dirname(self._index_path), exist_ok=True)
        metadata_path = self._index_path + "_metadata.npy"
        np.save(metadata_path, self._metadata)

    def save_index(self):
        if self._index is not None:
            os.makedirs(os.path.dirname(self._index_path), exist_ok=True)
            import faiss
            faiss.write_index(self._index, self._index_path)
            self._save_metadata()

    def add_vector(self, vector: np.ndarray, metadata: Dict) -> str:
        vector_id = str(uuid.uuid4())
        
        if vector.ndim == 1:
            vector = vector.reshape(1, -1)
        
        self.index.add(vector.astype(np.float32))
        
        idx = self.index.ntotal - 1
        self._metadata[idx] = {
            "vector_id": vector_id,
            **metadata
        }
        
        return vector_id

    def add_vectors_batch(self, vectors: List[np.ndarray], metadatas: List[Dict]) -> List[str]:
        if len(vectors) != len(metadatas):
            raise ValueError("Number of vectors must match number of metadatas")
        
        vector_ids = []
        start_idx = self.index.ntotal
        
        vectors_array = np.vstack(vectors).astype(np.float32)
        self.index.add(vectors_array)
        
        for i, metadata in enumerate(metadatas):
            vector_id = str(uuid.uuid4())
            vector_ids.append(vector_id)
            self._metadata[start_idx + i] = {
                "vector_id": vector_id,
                **metadata
            }
        
        return vector_ids

    def search(self, query_vector: np.ndarray, k: int = 5) -> List[Dict]:
        if self.index.ntotal == 0:
            return []
        
        if query_vector.ndim == 1:
            query_vector = query_vector.reshape(1, -1)
        
        distances, indices = self.index.search(query_vector.astype(np.float32), min(k, self.index.ntotal))
        
        results = []
        for i, idx in enumerate(indices[0]):
            if idx >= 0 and idx in self._metadata:
                metadata = self._metadata[idx]
                results.append({
                    "vector_id": metadata["vector_id"],
                    "score": float(1.0 / (1.0 + distances[0][i])),
                    "distance": float(distances[0][i]),
                    "rank": i + 1,
                    **metadata
                })
        
        return results

    def delete_by_document_id(self, document_id: int):
        import faiss
        
        indices_to_keep = []
        new_metadata = {}
        
        for idx, metadata in self._metadata.items():
            if metadata.get("document_id") != document_id:
                indices_to_keep.append(idx)
        
        if not indices_to_keep:
            self._index = faiss.IndexFlatL2(self.dimension)
            self._metadata = {}
            return
        
        vectors = []
        for idx in indices_to_keep:
            vector = self.index.reconstruct(int(idx))
            vectors.append(vector)
        
        vectors_array = np.vstack(vectors).astype(np.float32)
        self._index = faiss.IndexFlatL2(self.dimension)
        self._index.add(vectors_array)
        
        for new_idx, old_idx in enumerate(indices_to_keep):
            new_metadata[new_idx] = self._metadata[old_idx]
        
        self._metadata = new_metadata

class KeywordSearcher:
    def __init__(self):
        self._es_client = None
        self._index_name = "document_chunks"

    @property
    def es_client(self):
        if self._es_client is None:
            from elasticsearch import Elasticsearch
            self._es_client = Elasticsearch(
                config.ELASTICSEARCH_URL,
                basic_auth=(config.ELASTICSEARCH_USERNAME, config.ELASTICSEARCH_PASSWORD)
            )
            
            if not self._es_client.indices.exists(index=self._index_name):
                self._create_index()
        
        return self._es_client

    def _create_index(self):
        mapping = {
            "mappings": {
                "properties": {
                    "document_id": {"type": "integer"},
                    "chunk_index": {"type": "integer"},
                    "content": {"type": "text", "analyzer": "standard"},
                    "vector_id": {"type": "keyword"},
                    "created_at": {"type": "date"}
                }
            }
        }
        self._es_client.indices.create(index=self._index_name, body=mapping)

    def add_document(self, content: str, metadata: Dict) -> str:
        doc = {
            "content": content,
            "created_at": None,
            **metadata
        }
        result = self.es_client.index(index=self._index_name, document=doc)
        return result["_id"]

    def add_documents_batch(self, contents: List[str], metadatas: List[Dict]) -> List[str]:
        from elasticsearch.helpers import bulk
        
        actions = []
        for content, metadata in zip(contents, metadatas):
            action = {
                "_index": self._index_name,
                "_source": {
                    "content": content,
                    "created_at": None,
                    **metadata
                }
            }
            actions.append(action)
        
        success, failed = bulk(self.es_client, actions)
        return [str(i) for i in range(success)]

    def search(self, query: str, document_ids: Optional[List[int]] = None, k: int = 5) -> List[Dict]:
        must_clauses = [
            {"match": {"content": query}}
        ]
        
        if document_ids:
            must_clauses.append({"terms": {"document_id": document_ids}})
        
        search_query = {
            "query": {
                "bool": {
                    "must": must_clauses
                }
            },
            "size": k
        }
        
        response = self.es_client.search(index=self._index_name, body=search_query)
        
        results = []
        for i, hit in enumerate(response["hits"]["hits"]):
            source = hit["_source"]
            results.append({
                "es_id": hit["_id"],
                "vector_id": source.get("vector_id"),
                "score": float(hit["_score"]),
                "rank": i + 1,
                "document_id": source.get("document_id"),
                "chunk_index": source.get("chunk_index"),
                "content": source.get("content")
            })
        
        return results

    def delete_by_document_id(self, document_id: int):
        delete_query = {
            "query": {
                "term": {
                    "document_id": document_id
                }
            }
        }
        self.es_client.delete_by_query(index=self._index_name, body=delete_query)

class HybridRetriever:
    def __init__(self):
        self.vectorizer = Vectorizer()
        self.vector_store = VectorStore()
        self.keyword_searcher = KeywordSearcher()
        self.vector_weight = 0.7
        self.keyword_weight = 0.3
        self.min_score = config.MIN_SCORE_THRESHOLD

    def normalize_score(self, score: float, max_score: float) -> float:
        if max_score == 0:
            return 0.0
        return score / max_score

    def merge_results(
        self,
        vector_results: List[Dict],
        keyword_results: List[Dict],
        top_k: int
    ) -> List[Dict]:
        merged = {}
        
        if vector_results:
            max_vector_score = max(r["score"] for r in vector_results)
            for r in vector_results:
                vector_id = r["vector_id"]
                normalized_score = self.normalize_score(r["score"], max_vector_score)
                merged[vector_id] = {
                    "vector_id": vector_id,
                    "vector_score": r["score"],
                    "normalized_vector_score": normalized_score,
                    "keyword_score": 0.0,
                    "normalized_keyword_score": 0.0,
                    "final_score": normalized_score * self.vector_weight,
                    "content": r.get("content", ""),
                    "document_id": r.get("document_id"),
                    "chunk_index": r.get("chunk_index"),
                    "source": "vector"
                }
        
        if keyword_results:
            max_keyword_score = max(r["score"] for r in keyword_results) if keyword_results else 0
            for r in keyword_results:
                vector_id = r.get("vector_id")
                if not vector_id:
                    continue
                    
                normalized_score = self.normalize_score(r["score"], max_keyword_score)
                
                if vector_id in merged:
                    merged[vector_id]["keyword_score"] = r["score"]
                    merged[vector_id]["normalized_keyword_score"] = normalized_score
                    merged[vector_id]["final_score"] += normalized_score * self.keyword_weight
                    merged[vector_id]["source"] = "hybrid"
                else:
                    merged[vector_id] = {
                        "vector_id": vector_id,
                        "vector_score": 0.0,
                        "normalized_vector_score": 0.0,
                        "keyword_score": r["score"],
                        "normalized_keyword_score": normalized_score,
                        "final_score": normalized_score * self.keyword_weight,
                        "content": r.get("content", ""),
                        "document_id": r.get("document_id"),
                        "chunk_index": r.get("chunk_index"),
                        "source": "keyword"
                    }
        
        results = sorted(merged.values(), key=lambda x: x["final_score"], reverse=True)
        
        filtered_results = [r for r in results if r["final_score"] >= self.min_score]
        
        for i, r in enumerate(filtered_results[:top_k]):
            r["rank"] = i + 1
        
        return filtered_results[:top_k]

    def retrieve(
        self,
        query: str,
        document_ids: Optional[List[int]] = None,
        top_k: int = 5
    ) -> List[Dict]:
        query_embedding = self.vectorizer.embed(query)
        
        vector_results = self.vector_store.search(query_embedding, k=top_k * 2)
        
        if document_ids:
            vector_results = [
                r for r in vector_results 
                if r.get("document_id") in document_ids
            ]
        
        try:
            keyword_results = self.keyword_searcher.search(query, document_ids, k=top_k * 2)
        except Exception:
            keyword_results = []
        
        merged_results = self.merge_results(vector_results, keyword_results, top_k)
        
        return merged_results

    def add_chunk(
        self,
        content: str,
        document_id: int,
        chunk_index: int
    ) -> str:
        embedding = self.vectorizer.embed(content)
        
        metadata = {
            "document_id": document_id,
            "chunk_index": chunk_index,
            "content": content
        }
        
        vector_id = self.vector_store.add_vector(embedding, metadata)
        
        metadata["vector_id"] = vector_id
        self.keyword_searcher.add_document(content, metadata)
        
        return vector_id

    def add_chunks_batch(
        self,
        contents: List[str],
        document_id: int,
        chunk_indices: List[int]
    ) -> List[str]:
        if len(contents) != len(chunk_indices):
            raise ValueError("Number of contents must match number of chunk indices")
        
        embeddings = self.vectorizer.embed_batch(contents)
        
        metadatas = []
        for content, chunk_idx in zip(contents, chunk_indices):
            metadatas.append({
                "document_id": document_id,
                "chunk_index": chunk_idx,
                "content": content
            })
        
        vector_ids = self.vector_store.add_vectors_batch(embeddings, metadatas)
        
        for i, metadata in enumerate(metadatas):
            metadata["vector_id"] = vector_ids[i]
        
        self.keyword_searcher.add_documents_batch(contents, metadatas)
        
        return vector_ids

    def delete_by_document_id(self, document_id: int):
        self.vector_store.delete_by_document_id(document_id)
        self.keyword_searcher.delete_by_document_id(document_id)

    def save_index(self):
        self.vector_store.save_index()
