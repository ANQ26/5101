package com.enterprise.ai.service;

import com.enterprise.ai.entity.Conversation;
import com.enterprise.ai.entity.DocumentChunk;
import com.enterprise.ai.entity.Message;
import com.enterprise.ai.entity.User;
import com.enterprise.ai.repository.ConversationRepository;
import com.enterprise.ai.repository.MessageRepository;
import com.enterprise.ai.service.RAGService.RetrievedChunk;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;

@Service
@RequiredArgsConstructor
public class ConversationService {
    private final ConversationRepository conversationRepository;
    private final MessageRepository messageRepository;
    private final RAGService ragService;

    @Transactional
    public Conversation createConversation(User user, String title) {
        Conversation conversation = new Conversation();
        conversation.setUser(user);
        conversation.setTitle(title != null ? title : "新对话");
        return conversationRepository.save(conversation);
    }

    @Transactional
    public Message sendMessage(Long conversationId, String content, User user) throws IOException {
        Conversation conversation = conversationRepository.findById(conversationId)
            .orElseThrow(() -> new RuntimeException("对话不存在: " + conversationId));

        if (!conversation.getUser().getId().equals(user.getId())) {
            throw new RuntimeException("无权访问此对话");
        }

        Message userMessage = new Message();
        userMessage.setConversation(conversation);
        userMessage.setRole("user");
        userMessage.setContent(content);
        userMessage = messageRepository.save(userMessage);

        List<Message> history = messageRepository.findByConversationOrderByCreatedAtAsc(conversation);
        history = history.subList(0, history.size() - 1);

        List<RetrievedChunk> retrievedChunks = ragService.retrieveRelevantChunks(content, user, 5);

        Map<String, Object> generationResult = ragService.generateAnswer(content, retrievedChunks, history);

        Message assistantMessage = new Message();
        assistantMessage.setConversation(conversation);
        assistantMessage.setRole("assistant");
        assistantMessage.setContent((String) generationResult.get("answer"));
        assistantMessage.setModel((String) generationResult.get("model"));
        assistantMessage.setTotalTokens((Integer) generationResult.get("total_tokens"));
        
        List<DocumentChunk> chunkReferences = new ArrayList<>();
        for (RetrievedChunk rc : retrievedChunks) {
            chunkReferences.add(rc.getChunk());
        }
        assistantMessage.setRetrievedChunks(chunkReferences);

        assistantMessage = messageRepository.save(assistantMessage);

        conversation.setTitle(generateTitle(conversation, content));
        conversationRepository.save(conversation);

        return assistantMessage;
    }

    @Transactional(readOnly = true)
    public List<Conversation> getUserConversations(User user) {
        return conversationRepository.findByUserOrderByCreatedAtDesc(user);
    }

    @Transactional(readOnly = true)
    public Optional<Conversation> getConversationById(Long id, User user) {
        Optional<Conversation> opt = conversationRepository.findById(id);
        if (opt.isPresent() && opt.get().getUser().getId().equals(user.getId())) {
            return opt;
        }
        return Optional.empty();
    }

    @Transactional(readOnly = true)
    public List<Message> getConversationMessages(Long conversationId, User user) {
        Conversation conversation = conversationRepository.findById(conversationId)
            .orElseThrow(() -> new RuntimeException("对话不存在"));

        if (!conversation.getUser().getId().equals(user.getId())) {
            throw new RuntimeException("无权访问此对话");
        }

        return messageRepository.findByConversationOrderByCreatedAtAsc(conversation);
    }

    @Transactional
    public void deleteConversation(Long conversationId, User user) {
        Conversation conversation = conversationRepository.findById(conversationId)
            .orElseThrow(() -> new RuntimeException("对话不存在"));

        if (!conversation.getUser().getId().equals(user.getId())) {
            throw new RuntimeException("无权删除此对话");
        }

        conversationRepository.delete(conversation);
    }

    private String generateTitle(Conversation conversation, String firstMessage) {
        if (firstMessage.length() > 30) {
            return firstMessage.substring(0, 30) + "...";
        }
        return firstMessage;
    }
}
