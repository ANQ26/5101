package com.enterprise.ai.repository;

import com.enterprise.ai.entity.Document;
import com.enterprise.ai.entity.User;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;
import java.util.List;

@Repository
public interface DocumentRepository extends JpaRepository<Document, Long> {
    List<Document> findByUploadedBy(User user);
    List<Document> findByDepartment(String department);
    List<Document> findByStatus(String status);
    
    @Query("SELECT d FROM Document d WHERE d.department = :department AND d.status = 'PROCESSED'")
    List<Document> findProcessedDocumentsByDepartment(@Param("department") String department);
    
    @Query("SELECT d FROM Document d JOIN d.uploadedBy u WHERE u.username = :username")
    List<Document> findByUsername(@Param("username") String username);
}
