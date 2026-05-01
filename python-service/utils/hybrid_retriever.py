import os
import uuid
import re
import numpy as np
from typing import List, Dict, Optional, Tuple, Set
from collections import defaultdict
from config import config
from utils.vectorizer import Vectorizer


class VectorStore:
    def __init__(self, dimension: Optional[int] = None, use_id_map: bool = True):
        self.dimension = dimension or config.EMBEDDING_DIMENSION
        self._index = None
        self._metadata = {}
        self._index_path = config.FAISS_INDEX_PATH
        self._use_id_map = use_id_map
        self._id_to_index: Dict[str, int] = {}
        self._deleted_ids: Set[str] = set()
        self._delete_threshold = 0.2
        self._total_added = 0

    @property
    def index(self):
        if self._index is None:
            import faiss
            if os.path.exists(self._index_path):
                try:
                    self._index = faiss.read_index(self._index_path)
                    self._load_metadata()
                except:
                    self._index = self._create_new_index()
            else:
                self._index = self._create_new_index()
        return self._index

    def _create_new_index(self):
        import faiss
        if self._use_id_map:
            base_index = faiss.IndexFlatL2(self.dimension)
            return faiss.IndexIDMap2(base_index)
        return faiss.IndexFlatL2(self.dimension)

    def _load_metadata(self):
        metadata_path = self._index_path + "_metadata.npy"
        if os.path.exists(metadata_path):
            saved_data = np.load(metadata_path, allow_pickle=True).item()
            self._metadata = saved_data.get("metadata", {})
            self._id_to_index = saved_data.get("id_to_index", {})
            self._deleted_ids = set(saved_data.get("deleted_ids", []))
            self._total_added = saved_data.get("total_added", len(self._metadata))

    def _save_metadata(self):
        os.makedirs(os.path.dirname(self._index_path), exist_ok=True)
        metadata_path = self._index_path + "_metadata.npy"
        saved_data = {
            "metadata": self._metadata,
            "id_to_index": self._id_to_index,
            "deleted_ids": list(self._deleted_ids),
            "total_added": self._total_added
        }
        np.save(metadata_path, saved_data)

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
        
        vector = vector.astype(np.float32)
        
        if self._use_id_map and hasattr(self.index, 'add_with_ids'):
            import faiss
            faiss_id = np.array([hash(vector_id) % (2**63 - 1)], dtype=np.int64)
            self.index.add_with_ids(vector, faiss_id)
            self._id_to_index[vector_id] = int(faiss_id[0])
        else:
            self.index.add(vector)
        
        idx = self.index.ntotal - 1
        self._metadata[idx] = {
            "vector_id": vector_id,
            **metadata
        }
        self._total_added += 1
        
        return vector_id

    def add_vectors_batch(self, vectors: List[np.ndarray], metadatas: List[Dict]) -> List[str]:
        if len(vectors) != len(metadatas):
            raise ValueError("Number of vectors must match number of metadatas")
        
        vector_ids = []
        start_idx = self.index.ntotal
        
        vectors_array = np.vstack(vectors).astype(np.float32)
        
        if self._use_id_map and hasattr(self.index, 'add_with_ids'):
            import faiss
            faiss_ids = []
            temp_ids = []
            for i, metadata in enumerate(metadatas):
                vector_id = str(uuid.uuid4())
                vector_ids.append(vector_id)
                temp_ids.append(vector_id)
                faiss_id = hash(vector_id) % (2**63 - 1)
                faiss_ids.append(faiss_id)
                self._id_to_index[vector_id] = faiss_id
            
            faiss_ids_array = np.array(faiss_ids, dtype=np.int64)
            self.index.add_with_ids(vectors_array, faiss_ids_array)
            
            for i, (vector_id, metadata) in enumerate(zip(temp_ids, metadatas)):
                self._metadata[start_idx + i] = {
                    "vector_id": vector_id,
                    **metadata
                }
        else:
            self.index.add(vectors_array)
            
            for i, metadata in enumerate(metadatas):
                vector_id = str(uuid.uuid4())
                vector_ids.append(vector_id)
                self._metadata[start_idx + i] = {
                    "vector_id": vector_id,
                    **metadata
                }
        
        self._total_added += len(vectors)
        
        return vector_ids

    def search(self, query_vector: np.ndarray, k: int = 5) -> List[Dict]:
        if self.index.ntotal == 0:
            return []
        
        if query_vector.ndim == 1:
            query_vector = query_vector.reshape(1, -1)
        
        search_k = min(k * 2, self.index.ntotal)
        
        if hasattr(self.index, 'search'):
            distances, indices = self.index.search(
                query_vector.astype(np.float32), 
                search_k
            )
        else:
            return []
        
        results = []
        for i, idx in enumerate(indices[0]):
            if idx < 0:
                continue
            
            metadata = None
            if idx in self._metadata:
                metadata = self._metadata[idx]
            elif hasattr(self.index, 'reconstruct'):
                for meta_idx, meta in self._metadata.items():
                    if self._id_to_index.get(meta.get("vector_id")) == idx:
                        metadata = meta
                        break
            
            if metadata is None:
                continue
            
            vector_id = metadata.get("vector_id")
            if vector_id in self._deleted_ids:
                continue
            
            results.append({
                "vector_id": vector_id,
                "score": float(1.0 / (1.0 + distances[0][i])),
                "distance": float(distances[0][i]),
                "rank": len(results) + 1,
                **metadata
            })
            
            if len(results) >= k:
                break
        
        return results

    def delete_by_vector_id(self, vector_id: str) -> bool:
        if self._use_id_map and hasattr(self.index, 'remove_ids'):
            import faiss
            if vector_id in self._id_to_index:
                faiss_id = self._id_to_index[vector_id]
                ids_to_remove = np.array([faiss_id], dtype=np.int64)
                self.index.remove_ids(faiss.IDSelectorBatch(ids_to_remove))
                self._id_to_index.pop(vector_id, None)
                self._deleted_ids.discard(vector_id)
                
                keys_to_remove = []
                for idx, meta in self._metadata.items():
                    if meta.get("vector_id") == vector_id:
                        keys_to_remove.append(idx)
                for key in keys_to_remove:
                    del self._metadata[key]
                
                return True
            return False
        else:
            self._deleted_ids.add(vector_id)
            
            delete_ratio = len(self._deleted_ids) / max(self._total_added, 1)
            if delete_ratio >= self._delete_threshold:
                self._compact_index()
            
            return True

    def delete_by_document_id(self, document_id: int) -> int:
        deleted_count = 0
        
        vector_ids_to_delete = []
        for idx, metadata in list(self._metadata.items()):
            if metadata.get("document_id") == document_id:
                vector_ids_to_delete.append(metadata.get("vector_id"))
        
        for vector_id in vector_ids_to_delete:
            if self.delete_by_vector_id(vector_id):
                deleted_count += 1
        
        return deleted_count

    def _compact_index(self):
        if not self._deleted_ids:
            return
        
        import faiss
        
        remaining_vectors = []
        remaining_metadata = {}
        remaining_id_to_index = {}
        
        for idx, metadata in list(self._metadata.items()):
            vector_id = metadata.get("vector_id")
            if vector_id not in self._deleted_ids:
                try:
                    if hasattr(self.index, 'reconstruct'):
                        if self._use_id_map:
                            faiss_id = self._id_to_index.get(vector_id)
                            if faiss_id is not None:
                                vector = self.index.reconstruct(faiss_id)
                                remaining_vectors.append(vector)
                                remaining_metadata[len(remaining_vectors) - 1] = metadata
                                remaining_id_to_index[vector_id] = hash(vector_id) % (2**63 - 1)
                        else:
                            vector = self.index.reconstruct(int(idx))
                            remaining_vectors.append(vector)
                            remaining_metadata[len(remaining_vectors) - 1] = metadata
                except:
                    continue
        
        if remaining_vectors:
            if self._use_id_map:
                base_index = faiss.IndexFlatL2(self.dimension)
                new_index = faiss.IndexIDMap2(base_index)
                vectors_array = np.vstack(remaining_vectors).astype(np.float32)
                faiss_ids = np.array(
                    [remaining_id_to_index[meta.get("vector_id")] 
                     for meta in remaining_metadata.values()],
                    dtype=np.int64
                )
                new_index.add_with_ids(vectors_array, faiss_ids)
            else:
                new_index = faiss.IndexFlatL2(self.dimension)
                vectors_array = np.vstack(remaining_vectors).astype(np.float32)
                new_index.add(vectors_array)
            
            self._index = new_index
            self._metadata = remaining_metadata
            self._id_to_index = remaining_id_to_index
            self._deleted_ids = set()
            self._total_added = len(remaining_vectors)

    def get_deleted_count(self) -> int:
        return len(self._deleted_ids)

    def needs_compaction(self) -> bool:
        if self._total_added == 0:
            return False
        return len(self._deleted_ids) / self._total_added >= self._delete_threshold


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


class ContentOverlapCalculator:
    @staticmethod
    def get_word_set(text: str) -> Set[str]:
        text = text.lower()
        words = re.findall(r'\b\w+\b', text)
        return set(words)

    @staticmethod
    def jaccard_similarity(set1: Set[str], set2: Set[str]) -> float:
        if not set1 and not set2:
            return 0.0
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        return intersection / union if union > 0 else 0.0

    @staticmethod
    def ngram_similarity(text1: str, text2: str, n: int = 3) -> float:
        def get_ngrams(text: str, n: int) -> Set[str]:
            text = text.lower()
            ngrams = set()
            for i in range(len(text) - n + 1):
                ngrams.add(text[i:i+n])
            return ngrams
        
        ngrams1 = get_ngrams(text1, n)
        ngrams2 = get_ngrams(text2, n)
        
        if not ngrams1 and not ngrams2:
            return 0.0
        
        return ContentOverlapCalculator.jaccard_similarity(ngrams1, ngrams2)

    @staticmethod
    def combined_overlap(text1: str, text2: str) -> float:
        if not text1 or not text2:
            return 0.0
        
        word_set1 = ContentOverlapCalculator.get_word_set(text1)
        word_set2 = ContentOverlapCalculator.get_word_set(text2)
        word_sim = ContentOverlapCalculator.jaccard_similarity(word_set1, word_set2)
        
        ngram_sim = ContentOverlapCalculator.ngram_similarity(text1, text2, n=3)
        
        return (word_sim * 0.6 + ngram_sim * 0.4)


class HybridRetriever:
    def __init__(
        self,
        vectorizer: Optional[Vectorizer] = None,
        vector_store: Optional[VectorStore] = None,
        keyword_searcher: Optional[KeywordSearcher] = None,
        vector_weight: float = 0.6,
        keyword_weight: float = 0.4,
        min_score: float = None,
        overlap_threshold: float = 0.7
    ):
        self.vectorizer = vectorizer if vectorizer is not None else Vectorizer()
        self.vector_store = vector_store if vector_store is not None else VectorStore()
        self.keyword_searcher = keyword_searcher if keyword_searcher is not None else KeywordSearcher()
        self.vector_weight = vector_weight
        self.keyword_weight = keyword_weight
        self.min_score = min_score if min_score is not None else config.MIN_SCORE_THRESHOLD
        self.overlap_threshold = overlap_threshold
        self.overlap_calculator = ContentOverlapCalculator()

    def normalize_score(self, score: float, max_score: float) -> float:
        if max_score == 0:
            return 0.0
        return score / max_score

    def _build_result_map(self, results: List[Dict]) -> Dict[str, Dict]:
        result_map = {}
        for r in results:
            vector_id = r.get("vector_id")
            if vector_id:
                result_map[vector_id] = r
        return result_map

    def _find_overlapping_results(
        self,
        source_result: Dict,
        target_results: Dict[str, Dict],
        threshold: float
    ) -> List[Tuple[str, float]]:
        source_content = source_result.get("content", "")
        source_vector_id = source_result.get("vector_id")
        
        overlaps = []
        for vector_id, target_result in target_results.items():
            if vector_id == source_vector_id:
                continue
            
            target_content = target_result.get("content", "")
            overlap = self.overlap_calculator.combined_overlap(source_content, target_content)
            
            if overlap >= threshold:
                overlaps.append((vector_id, overlap))
        
        overlaps.sort(key=lambda x: x[1], reverse=True)
        return overlaps

    def merge_results(
        self,
        vector_results: List[Dict],
        keyword_results: List[Dict],
        top_k: int
    ) -> List[Dict]:
        merged = {}
        
        vector_map = self._build_result_map(vector_results)
        keyword_map = self._build_result_map(keyword_results)
        
        all_vector_ids = set(vector_map.keys()) | set(keyword_map.keys())
        
        for vector_id in all_vector_ids:
            vector_result = vector_map.get(vector_id)
            keyword_result = keyword_map.get(vector_id)
            
            if vector_result and keyword_result:
                max_vector_score = max(r["score"] for r in vector_results) if vector_results else 0
                max_keyword_score = max(r["score"] for r in keyword_results) if keyword_results else 0
                
                norm_vector = self.normalize_score(vector_result["score"], max_vector_score)
                norm_keyword = self.normalize_score(keyword_result["score"], max_keyword_score)
                
                final_score = (
                    norm_vector * self.vector_weight + 
                    norm_keyword * self.keyword_weight
                )
                
                merged[vector_id] = {
                    "vector_id": vector_id,
                    "vector_score": vector_result["score"],
                    "normalized_vector_score": norm_vector,
                    "keyword_score": keyword_result["score"],
                    "normalized_keyword_score": norm_keyword,
                    "final_score": final_score,
                    "content": vector_result.get("content", keyword_result.get("content", "")),
                    "document_id": vector_result.get("document_id", keyword_result.get("document_id")),
                    "chunk_index": vector_result.get("chunk_index", keyword_result.get("chunk_index")),
                    "source": "hybrid",
                    "match_type": "exact_id_match"
                }
            
            elif vector_result:
                max_vector_score = max(r["score"] for r in vector_results) if vector_results else 0
                norm_vector = self.normalize_score(vector_result["score"], max_vector_score)
                
                overlaps = self._find_overlapping_results(
                    vector_result, keyword_map, self.overlap_threshold
                )
                
                bonus_score = 0.0
                overlap_info = []
                for overlap_id, overlap_score in overlaps[:2]:
                    keyword_r = keyword_map[overlap_id]
                    max_keyword_score = max(r["score"] for r in keyword_results) if keyword_results else 0
                    norm_keyword = self.normalize_score(keyword_r["score"], max_keyword_score)
                    bonus_score += norm_keyword * overlap_score * 0.5
                    overlap_info.append({
                        "overlap_id": overlap_id,
                        "overlap_score": overlap_score,
                        "keyword_score": keyword_r["score"]
                    })
                
                final_score = norm_vector * self.vector_weight + bonus_score
                
                merged[vector_id] = {
                    "vector_id": vector_id,
                    "vector_score": vector_result["score"],
                    "normalized_vector_score": norm_vector,
                    "keyword_score": 0.0,
                    "normalized_keyword_score": 0.0,
                    "keyword_bonus": bonus_score,
                    "final_score": final_score,
                    "content": vector_result.get("content", ""),
                    "document_id": vector_result.get("document_id"),
                    "chunk_index": vector_result.get("chunk_index"),
                    "source": "vector",
                    "match_type": "semantic_only",
                    "keyword_overlaps": overlap_info
                }
            
            elif keyword_result:
                max_keyword_score = max(r["score"] for r in keyword_results) if keyword_results else 0
                norm_keyword = self.normalize_score(keyword_result["score"], max_keyword_score)
                
                overlaps = self._find_overlapping_results(
                    keyword_result, vector_map, self.overlap_threshold
                )
                
                bonus_score = 0.0
                overlap_info = []
                for overlap_id, overlap_score in overlaps[:2]:
                    vector_r = vector_map[overlap_id]
                    max_vector_score = max(r["score"] for r in vector_results) if vector_results else 0
                    norm_vector = self.normalize_score(vector_r["score"], max_vector_score)
                    bonus_score += norm_vector * overlap_score * 0.5
                    overlap_info.append({
                        "overlap_id": overlap_id,
                        "overlap_score": overlap_score,
                        "vector_score": vector_r["score"]
                    })
                
                final_score = norm_keyword * self.keyword_weight + bonus_score
                
                merged[vector_id] = {
                    "vector_id": vector_id,
                    "vector_score": 0.0,
                    "normalized_vector_score": 0.0,
                    "keyword_score": keyword_result["score"],
                    "normalized_keyword_score": norm_keyword,
                    "vector_bonus": bonus_score,
                    "final_score": final_score,
                    "content": keyword_result.get("content", ""),
                    "document_id": keyword_result.get("document_id"),
                    "chunk_index": keyword_result.get("chunk_index"),
                    "source": "keyword",
                    "match_type": "keyword_only",
                    "vector_overlaps": overlap_info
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
        
        vector_results = self.vector_store.search(query_embedding, k=top_k * 3)
        
        if document_ids:
            vector_results = [
                r for r in vector_results 
                if r.get("document_id") in document_ids
            ]
        
        try:
            keyword_results = self.keyword_searcher.search(query, document_ids, k=top_k * 3)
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

    def delete_by_document_id(self, document_id: int) -> int:
        deleted_count = self.vector_store.delete_by_document_id(document_id)
        self.keyword_searcher.delete_by_document_id(document_id)
        return deleted_count

    def save_index(self):
        self.vector_store.save_index()

    def compact_index_if_needed(self) -> bool:
        if self.vector_store.needs_compaction():
            self.vector_store._compact_index()
            self.save_index()
            return True
        return False
