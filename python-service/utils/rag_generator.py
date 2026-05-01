from typing import List, Dict, Optional
from config import config

class RAGGenerator:
    def __init__(self):
        self.model = config.OPENAI_MODEL
        self._client = None
        self.max_context_length = 4000
        self.temperature = 0.7

    @property
    def client(self):
        if self._client is None:
            from openai import OpenAI
            self._client = OpenAI(api_key=config.OPENAI_API_KEY)
        return self._client

    def build_context(self, contexts: List[Dict]) -> str:
        if not contexts:
            return ""
        
        context_parts = []
        for i, ctx in enumerate(contexts, 1):
            content = ctx.get("content", "")
            doc_title = ctx.get("document_title", f"Document {i}")
            chunk_idx = ctx.get("chunk_index", 0)
            score = ctx.get("score", 0.0)
            
            context_parts.append(
                f"[参考资料 {i}]\n"
                f"来源: {doc_title} (第{chunk_idx + 1}段, 相关度: {score:.2f})\n"
                f"内容: {content}\n"
            )
        
        return "\n".join(context_parts)

    def build_system_prompt(self) -> str:
        return """你是一个专业的企业知识库助手，你的任务是基于提供的参考资料来回答用户的问题。

重要规则：
1. 只使用参考资料中明确提到的信息来回答问题
2. 如果参考资料中没有足够的信息来回答问题，请明确说明"根据现有资料无法回答这个问题"
3. 不要编造或猜测任何不在参考资料中的信息
4. 如果不同参考资料中有矛盾的信息，请指出这些矛盾
5. 回答要准确、简洁、专业
6. 在回答的末尾，请列出你引用的参考资料来源

请严格遵守这些规则，确保回答的准确性和可追溯性。"""

    def build_conversation_history(self, history: List[Dict]) -> List[Dict]:
        messages = []
        for msg in history:
            role = msg.get("role", "")
            content = msg.get("content", "")
            if role in ["user", "assistant"]:
                messages.append({"role": role, "content": content})
        return messages

    def generate(
        self,
        query: str,
        contexts: List[Dict],
        conversation_history: Optional[List[Dict]] = None
    ) -> Dict:
        system_prompt = self.build_system_prompt()
        context_str = self.build_context(contexts)
        
        user_message = query
        if context_str:
            user_message = (
                f"参考资料:\n{context_str}\n\n"
                f"用户问题: {query}"
            )
        
        messages = [
            {"role": "system", "content": system_prompt}
        ]
        
        if conversation_history:
            history_messages = self.build_conversation_history(conversation_history)
            messages.extend(history_messages)
        
        messages.append({"role": "user", "content": user_message})
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=1000
            )
            
            answer = response.choices[0].message.content
            total_tokens = response.usage.total_tokens
            
            sources = []
            for i, ctx in enumerate(contexts, 1):
                sources.append({
                    "reference_number": i,
                    "document_title": ctx.get("document_title"),
                    "chunk_index": ctx.get("chunk_index"),
                    "score": ctx.get("score")
                })
            
            return {
                "answer": answer,
                "model": self.model,
                "total_tokens": total_tokens,
                "sources": sources,
                "context_used": len(contexts) > 0
            }
            
        except Exception as e:
            return {
                "answer": f"生成回答时出错: {str(e)}",
                "model": self.model,
                "total_tokens": 0,
                "sources": [],
                "context_used": False,
                "error": str(e)
            }

    def generate_without_context(
        self,
        query: str,
        conversation_history: Optional[List[Dict]] = None
    ) -> Dict:
        system_prompt = """你是一个专业的企业知识库助手。

注意：目前没有可用的参考资料来回答这个问题。
请直接告诉用户："根据现有资料无法回答这个问题"。
不要提供任何没有依据的信息。"""

        messages = [
            {"role": "system", "content": system_prompt}
        ]
        
        if conversation_history:
            history_messages = self.build_conversation_history(conversation_history)
            messages.extend(history_messages)
        
        messages.append({"role": "user", "content": query})
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.1,
                max_tokens=500
            )
            
            answer = response.choices[0].message.content
            total_tokens = response.usage.total_tokens
            
            return {
                "answer": answer,
                "model": self.model,
                "total_tokens": total_tokens,
                "sources": [],
                "context_used": False
            }
            
        except Exception as e:
            return {
                "answer": f"生成回答时出错: {str(e)}",
                "model": self.model,
                "total_tokens": 0,
                "sources": [],
                "context_used": False,
                "error": str(e)
            }
