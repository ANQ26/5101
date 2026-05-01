package com.enterprise.ai.repository;

import com.enterprise.ai.entity.Conversation;
import com.enterprise.ai.entity.User;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import java.util.List;

@Repository
public interface ConversationRepository extends JpaRepository<Conversation, Long> {
    List<Conversation> findByUserOrderByCreatedAtDesc(User user);
    List<Conversation> findByUser(User user);
}
