"""
RAG (Retrieval-Augmented Generation) Chatbot Service.
Answers questions about the project using AI and context.
"""

import json
import logging
from typing import List, Dict
import groq
from app.core.config import settings

logger = logging.getLogger(__name__)

class RAGService:
    """RAG chatbot service for project knowledge base."""
    
    def __init__(self):
        self.client = groq.Groq(api_key=settings.GROQ_API_KEY)
        self.model = settings.GROQ_MODEL
        self.temperature = 0.3
        self.max_tokens = 4000
        self.context = []
    
    async def add_to_context(self, data: Dict):
        """Add data to the knowledge base context."""
        self.context.append(data)
        logger.info(f"Added to context: {len(self.context)} items total")
    
    async def ask_question(self, question: str, context_data: str = None) -> str:
        """Answer a question using the project context."""
        context = context_data or json.dumps(self.context, indent=2)
        
        prompt = f"""
        You are a Project Assistant. Answer questions about this project.
        
        Project Context:
        {context}
        
        Question: {question}
        
        Answer concisely and accurately based on the context.
        If the answer is not in the context, say so.
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a Project Assistant. Answer based on context."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Error answering question: {e}")
            return "I'm sorry, I couldn't process your question."