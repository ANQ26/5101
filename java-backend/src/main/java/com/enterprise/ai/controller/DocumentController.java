package com.enterprise.ai.controller;

import com.enterprise.ai.entity.Document;
import com.enterprise.ai.entity.DocumentChunk;
import com.enterprise.ai.entity.User;
import com.enterprise.ai.service.DocumentService;
import com.enterprise.ai.service.UserService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;
import java.io.IOException;
import java.util.List;

@RestController
@RequestMapping("/api/v1/documents")
@RequiredArgsConstructor
public class DocumentController {
    private final DocumentService documentService;
    private final UserService userService;

    @PostMapping("/upload")
    public ResponseEntity<Document> uploadDocument(
            @RequestParam("file") MultipartFile file,
            @RequestParam(value = "title", required = false) String title,
            @RequestParam(value = "description", required = false) String description,
            @RequestParam("department") String department,
            @RequestParam(value = "securityLevel", defaultValue = "INTERNAL") String securityLevel,
            @AuthenticationPrincipal UserDetails userDetails) throws IOException {
        
        User user = userService.findByUsername(userDetails.getUsername())
            .orElseThrow(() -> new RuntimeException("用户不存在"));

        Document document = documentService.uploadDocument(
            file, title, description, department, securityLevel, user
        );

        return ResponseEntity.ok(document);
    }

    @PostMapping("/{documentId}/process")
    public ResponseEntity<Document> processDocument(
            @PathVariable Long documentId,
            @AuthenticationPrincipal UserDetails userDetails) throws IOException {
        
        Document document = documentService.getDocumentById(documentId)
            .orElseThrow(() -> new RuntimeException("文档不存在"));

        User user = userService.findByUsername(userDetails.getUsername())
            .orElseThrow(() -> new RuntimeException("用户不存在"));

        if (!document.getUploadedBy().getId().equals(user.getId()) &&
            !document.getDepartment().equals(user.getDepartment())) {
            return ResponseEntity.status(403).build();
        }

        Document processedDocument = documentService.processDocument(documentId);
        return ResponseEntity.ok(processedDocument);
    }

    @GetMapping
    public ResponseEntity<List<Document>> getMyDocuments(
            @AuthenticationPrincipal UserDetails userDetails) {
        
        User user = userService.findByUsername(userDetails.getUsername())
            .orElseThrow(() -> new RuntimeException("用户不存在"));

        List<Document> documents = documentService.getDocumentsByUser(user);
        return ResponseEntity.ok(documents);
    }

    @GetMapping("/department")
    public ResponseEntity<List<Document>> getDepartmentDocuments(
            @AuthenticationPrincipal UserDetails userDetails) {
        
        User user = userService.findByUsername(userDetails.getUsername())
            .orElseThrow(() -> new RuntimeException("用户不存在"));

        List<Document> documents = documentService.getProcessedDocumentsByDepartment(
            user.getDepartment()
        );
        return ResponseEntity.ok(documents);
    }

    @GetMapping("/{documentId}")
    public ResponseEntity<Document> getDocument(
            @PathVariable Long documentId,
            @AuthenticationPrincipal UserDetails userDetails) {
        
        Document document = documentService.getDocumentById(documentId)
            .orElseThrow(() -> new RuntimeException("文档不存在"));

        User user = userService.findByUsername(userDetails.getUsername())
            .orElseThrow(() -> new RuntimeException("用户不存在"));

        if (!document.getUploadedBy().getId().equals(user.getId()) &&
            !document.getDepartment().equals(user.getDepartment())) {
            return ResponseEntity.status(403).build();
        }

        return ResponseEntity.ok(document);
    }

    @GetMapping("/{documentId}/chunks")
    public ResponseEntity<List<DocumentChunk>> getDocumentChunks(
            @PathVariable Long documentId,
            @AuthenticationPrincipal UserDetails userDetails) {
        
        Document document = documentService.getDocumentById(documentId)
            .orElseThrow(() -> new RuntimeException("文档不存在"));

        User user = userService.findByUsername(userDetails.getUsername())
            .orElseThrow(() -> new RuntimeException("用户不存在"));

        if (!document.getUploadedBy().getId().equals(user.getId()) &&
            !document.getDepartment().equals(user.getDepartment())) {
            return ResponseEntity.status(403).build();
        }

        List<DocumentChunk> chunks = documentService.getDocumentChunks(document);
        return ResponseEntity.ok(chunks);
    }

    @DeleteMapping("/{documentId}")
    public ResponseEntity<?> deleteDocument(
            @PathVariable Long documentId,
            @AuthenticationPrincipal UserDetails userDetails) throws IOException {
        
        Document document = documentService.getDocumentById(documentId)
            .orElseThrow(() -> new RuntimeException("文档不存在"));

        User user = userService.findByUsername(userDetails.getUsername())
            .orElseThrow(() -> new RuntimeException("用户不存在"));

        if (!document.getUploadedBy().getId().equals(user.getId())) {
            return ResponseEntity.status(403).build();
        }

        documentService.deleteDocument(documentId);
        return ResponseEntity.ok().build();
    }
}
