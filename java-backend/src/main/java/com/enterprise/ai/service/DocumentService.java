package com.enterprise.ai.service;

import com.enterprise.ai.entity.Document;
import com.enterprise.ai.entity.DocumentChunk;
import com.enterprise.ai.entity.User;
import com.enterprise.ai.repository.DocumentChunkRepository;
import com.enterprise.ai.repository.DocumentRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import okhttp3.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

@Service
@RequiredArgsConstructor
public class DocumentService {
    private final DocumentRepository documentRepository;
    private final DocumentChunkRepository documentChunkRepository;
    private final OkHttpClient okHttpClient;
    private final ObjectMapper objectMapper;

    @Value("${file.storage.path}")
    private String storagePath;

    @Value("${python.service.url}")
    private String pythonServiceUrl;

    @Value("${file.storage.allowed-types}")
    private String allowedTypes;

    @Transactional
    public Document uploadDocument(MultipartFile file, String title, String description, 
                                   String department, String securityLevel, User uploadedBy) 
                                   throws IOException {
        String originalFilename = file.getOriginalFilename();
        String fileType = getFileExtension(originalFilename).toLowerCase();
        
        if (!isAllowedType(fileType)) {
            throw new RuntimeException("不支持的文件类型: " + fileType);
        }

        Path storageDir = Paths.get(storagePath, department);
        if (!Files.exists(storageDir)) {
            Files.createDirectories(storageDir);
        }

        String uniqueFilename = UUID.randomUUID().toString() + "." + fileType;
        Path filePath = storageDir.resolve(uniqueFilename);
        Files.copy(file.getInputStream(), filePath);

        Document document = new Document();
        document.setTitle(title != null ? title : originalFilename);
        document.setDescription(description);
        document.setFileName(originalFilename);
        document.setFilePath(filePath.toString());
        document.setFileType(fileType);
        document.setFileSize(file.getSize());
        document.setDepartment(department);
        document.setSecurityLevel(securityLevel);
        document.setUploadedBy(uploadedBy);

        return documentRepository.save(document);
    }

    @Transactional
    public Document processDocument(Long documentId) throws IOException {
        Document document = documentRepository.findById(documentId)
            .orElseThrow(() -> new RuntimeException("文档不存在: " + documentId));

        document.setStatus("PROCESSING");
        document = documentRepository.save(document);

        RequestBody requestBody = new MultipartBody.Builder()
            .setType(MultipartBody.FORM)
            .addFormDataPart("file_path", document.getFilePath())
            .addFormDataPart("document_id", documentId.toString())
            .addFormDataPart("file_type", document.getFileType())
            .build();

        Request request = new Request.Builder()
            .url(pythonServiceUrl + "/api/v1/document/process")
            .post(requestBody)
            .build();

        try (Response response = okHttpClient.newCall(request).execute()) {
            if (!response.isSuccessful()) {
                document.setStatus("FAILED");
                documentRepository.save(document);
                throw new RuntimeException("文档处理失败: " + response.message());
            }

            String responseBody = response.body().string();
            Map<String, Object> result = objectMapper.readValue(responseBody, Map.class);

            @SuppressWarnings("unchecked")
            List<Map<String, Object>> chunks = (List<Map<String, Object>>) result.get("chunks");
            
            for (Map<String, Object> chunkData : chunks) {
                DocumentChunk chunk = new DocumentChunk();
                chunk.setDocument(document);
                chunk.setChunkIndex((Integer) chunkData.get("chunk_index"));
                chunk.setContent((String) chunkData.get("content"));
                chunk.setVectorId((String) chunkData.get("vector_id"));
                chunk.setTokenCount((Integer) chunkData.get("token_count"));
                documentChunkRepository.save(chunk);
            }

            document.setStatus("PROCESSED");
            document.setProcessedAt(LocalDateTime.now());
            return documentRepository.save(document);
        }
    }

    @Transactional(readOnly = true)
    public List<Document> getDocumentsByUser(User user) {
        return documentRepository.findByUploadedBy(user);
    }

    @Transactional(readOnly = true)
    public List<Document> getProcessedDocumentsByDepartment(String department) {
        return documentRepository.findProcessedDocumentsByDepartment(department);
    }

    @Transactional(readOnly = true)
    public Optional<Document> getDocumentById(Long id) {
        return documentRepository.findById(id);
    }

    @Transactional(readOnly = true)
    public List<DocumentChunk> getDocumentChunks(Document document) {
        return documentChunkRepository.findByDocumentOrderByChunkIndexAsc(document);
    }

    @Transactional
    public void deleteDocument(Long documentId) throws IOException {
        Document document = documentRepository.findById(documentId)
            .orElseThrow(() -> new RuntimeException("文档不存在: " + documentId));

        Path filePath = Paths.get(document.getFilePath());
        if (Files.exists(filePath)) {
            Files.delete(filePath);
        }

        documentRepository.delete(document);
    }

    private String getFileExtension(String filename) {
        if (filename == null || filename.lastIndexOf('.') == -1) {
            return "";
        }
        return filename.substring(filename.lastIndexOf('.') + 1);
    }

    private boolean isAllowedType(String fileType) {
        String[] allowed = allowedTypes.split(",");
        for (String type : allowed) {
            if (type.trim().equalsIgnoreCase(fileType)) {
                return true;
            }
        }
        return false;
    }
}
