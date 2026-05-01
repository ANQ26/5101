from typing import List, Dict, Optional
from utils.document_parser import DocumentParser
from utils.text_chunker import TextChunker
from utils.hybrid_retriever import HybridRetriever

class DocumentProcessor:
    def __init__(self):
        self.parser = DocumentParser()
        self.chunker = TextChunker()
        self.retriever = HybridRetriever()

    def process_document(
        self,
        file_path: str,
        file_type: Optional[str] = None,
        document_id: Optional[int] = None
    ) -> Dict:
        text = self.parser.parse(file_path, file_type)
        
        if not text or not text.strip():
            return {
                "success": False,
                "error": "文档解析后内容为空",
                "chunks": []
            }
        
        chunks = self.chunker.chunk_with_metadata(text, document_id)
        
        if not chunks:
            return {
                "success": False,
                "error": "文档分块失败",
                "chunks": []
            }
        
        contents = [chunk["content"] for chunk in chunks]
        chunk_indices = [chunk["chunk_index"] for chunk in chunks]
        
        vector_ids = self.retriever.add_chunks_batch(
            contents,
            document_id or 0,
            chunk_indices
        )
        
        for chunk, vector_id in zip(chunks, vector_ids):
            chunk["vector_id"] = vector_id
        
        self.retriever.save_index()
        
        return {
            "success": True,
            "document_id": document_id,
            "total_chunks": len(chunks),
            "chunks": chunks
        }

    def process_documents_batch(
        self,
        documents: List[Dict]
    ) -> List[Dict]:
        results = []
        for doc in documents:
            try:
                result = self.process_document(
                    file_path=doc["file_path"],
                    file_type=doc.get("file_type"),
                    document_id=doc.get("document_id")
                )
                results.append(result)
            except Exception as e:
                results.append({
                    "success": False,
                    "error": str(e),
                    "document_id": doc.get("document_id"),
                    "chunks": []
                })
        
        return results

    def delete_document(self, document_id: int) -> Dict:
        try:
            self.retriever.delete_by_document_id(document_id)
            self.retriever.save_index()
            return {
                "success": True,
                "document_id": document_id
            }
        except Exception as e:
            return {
                "success": False,
                "document_id": document_id,
                "error": str(e)
            }
