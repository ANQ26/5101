package com.enterprise.ai.repository;

import com.enterprise.ai.entity.Document;
import com.enterprise.ai.entity.DocumentChunk;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;
import java.util.List;
import java.util.Optional;

@Repository
public interface DocumentChunkRepository extends JpaRepository<DocumentChunk, Long> {
    List<DocumentChunk> findByDocument(Document document);
    List<DocumentChunk> findByDocumentOrderByChunkIndexAsc(Document document);
    Optional<DocumentChunk> findByVectorId(String vectorId);
    
    @Query("SELECT dc FROM DocumentChunk dc WHERE dc.document.id IN :documentIds")
    List<DocumentChunk> findByDocumentIds(@Param("documentIds") List<Long> documentIds);
    
    @Query("SELECT COUNT(dc) FROM DocumentChunk dc WHERE dc.document.id = :documentId")
    long countByDocumentId(@Param("documentId") Long documentId);
}
