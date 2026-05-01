package com.enterprise.ai.service;

import com.enterprise.ai.entity.Document;
import com.enterprise.ai.entity.DocumentChunk;
import com.enterprise.ai.entity.Message;
import com.enterprise.ai.entity.User;
import com.enterprise.ai.repository.DocumentChunkRepository;
import com.enterprise.ai.repository.DocumentRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import okhttp3.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

@Service
@RequiredArgsConstructor
public class RAGService {
    private final DocumentRepository documentRepository;
    private final DocumentChunkRepository documentChunkRepository;
    private final OkHttpClient okHttpClient;
    private final ObjectMapper objectMapper;

    @Value("${python.service.url}")
    private String pythonServiceUrl;

    public List<RetrievedChunk> retrieveRelevantChunks(String query, User user, int topK) 
                                                        throws IOException {
        List<Document> accessibleDocs = getAccessibleDocuments(user);
        if (accessibleDocs.isEmpty()) {
            return new ArrayList<>();
        }

        List<Long> documentIds = accessibleDocs.stream()
            .map(Document::getId)
            .toList();

        Map<String, Object> requestData = new HashMap<>();
        requestData.put("query", query);
        requestData.put("document_ids", documentIds);
        requestData.put("top_k", topK);

        String jsonBody = objectMapper.writeValueAsString(requestData);
        
        RequestBody requestBody = RequestBody.create(
            jsonBody,
            MediaType.parse("application/json; charset=utf-8")
        );

        Request request = new Request.Builder()
            .url(pythonServiceUrl + "/api/v1/retrieve")
            .post(requestBody)
            .build();

        try (Response response = okHttpClient.newCall(request).execute()) {
            if (!response.isSuccessful()) {
                throw new RuntimeException("检索失败: " + response.message());
            }

            String responseBody = response.body().string();
            @SuppressWarnings("unchecked")
            Map<String, Object> result = objectMapper.readValue(responseBody, Map.class);
            
            @SuppressWarnings("unchecked")
            List<Map<String, Object>> results = (List<Map<String, Object>>) result.get("results");
            
            List<RetrievedChunk> retrievedChunks = new ArrayList<>();
            for (Map<String, Object> item : results) {
                String vectorId = (String) item.get("vector_id");
                DocumentChunk chunk = documentChunkRepository.findByVectorId(vectorId)
                    .orElse(null);
                
                if (chunk != null && canAccessDocument(chunk.getDocument(), user)) {
                    RetrievedChunk rc = new RetrievedChunk();
                    rc.setChunk(chunk);
                    rc.setScore(((Number) item.get("score")).doubleValue());
                    rc.setRank((Integer) item.get("rank"));
                    retrievedChunks.add(rc);
                }
            }
            
            return retrievedChunks;
        }
    }

    public Map<String, Object> generateAnswer(String query, List<RetrievedChunk> retrievedChunks,
                                               List<Message> conversationHistory) throws IOException {
        List<Map<String, Object>> contexts = new ArrayList<>();
        for (RetrievedChunk rc : retrievedChunks) {
            Map<String, Object> context = new HashMap<>();
            context.put("content", rc.getChunk().getContent());
            context.put("document_title", rc.getChunk().getDocument().getTitle());
            context.put("chunk_index", rc.getChunk().getChunkIndex());
            context.put("score", rc.getScore());
            contexts.add(context);
        }

        List<Map<String, Object>> history = new ArrayList<>();
        for (Message msg : conversationHistory) {
            Map<String, Object> msgMap = new HashMap<>();
            msgMap.put("role", msg.getRole());
            msgMap.put("content", msg.getContent());
            history.add(msgMap);
        }

        Map<String, Object> requestData = new HashMap<>();
        requestData.put("query", query);
        requestData.put("contexts", contexts);
        requestData.put("conversation_history", history);

        String jsonBody = objectMapper.writeValueAsString(requestData);
        
        RequestBody requestBody = RequestBody.create(
            jsonBody,
            MediaType.parse("application/json; charset=utf-8")
        );

        Request request = new Request.Builder()
            .url(pythonServiceUrl + "/api/v1/generate")
            .post(requestBody)
            .build();

        try (Response response = okHttpClient.newCall(request).execute()) {
            if (!response.isSuccessful()) {
                throw new RuntimeException("生成回答失败: " + response.message());
            }

            String responseBody = response.body().string();
            @SuppressWarnings("unchecked")
            Map<String, Object> result = objectMapper.readValue(responseBody, Map.class);
            return result;
        }
    }

    private List<Document> getAccessibleDocuments(User user) {
        List<Document> departmentDocs = documentRepository.findProcessedDocumentsByDepartment(
            user.getDepartment()
        );
        
        List<Document> accessibleDocs = new ArrayList<>(user.getAccessibleDocuments());
        accessibleDocs.addAll(departmentDocs);
        
        return accessibleDocs.stream().distinct().toList();
    }

    private boolean canAccessDocument(Document document, User user) {
        if (document.getUploadedBy().getId().equals(user.getId())) {
            return true;
        }
        
        if (document.getDepartment().equals(user.getDepartment())) {
            return true;
        }
        
        return user.getAccessibleDocuments().contains(document);
    }

    public static class RetrievedChunk {
        private DocumentChunk chunk;
        private double score;
        private int rank;

        public DocumentChunk getChunk() { return chunk; }
        public void setChunk(DocumentChunk chunk) { this.chunk = chunk; }
        public double getScore() { return score; }
        public void setScore(double score) { this.score = score; }
        public int getRank() { return rank; }
        public void setRank(int rank) { this.rank = rank; }
    }
}
