"""
Backend API Generation Service using Groq AI.
Generates FastAPI endpoints, models, and database schemas from requirements.
"""

import json
import re
import logging
from typing import List, Dict, Any
import groq
from app.core.config import settings

logger = logging.getLogger(__name__)

class APIGeneratorService:
    """Service for generating backend APIs from requirements."""
    
    def __init__(self):
        self.client = groq.Groq(api_key=settings.GROQ_API_KEY)
        self.model = settings.GROQ_MODEL
        self.temperature = 0.3
        self.max_tokens = 4000
    
    async def generate_api_endpoints(self, requirements: List[Dict]) -> Dict:
        """Generate FastAPI endpoints from requirements."""
        req_text = json.dumps(requirements, indent=2)
        
        prompt = f"""
        You are a Senior Backend Developer. Generate FastAPI endpoints based on these requirements:
        
        Requirements:
        {req_text}
        
        IMPORTANT: Return ONLY valid JSON. No markdown, no explanations, no code blocks.
        
        Generate the following:
        1. Pydantic models (Request/Response schemas)
        2. CRUD endpoints (GET, POST, PUT, DELETE)
        3. SQLAlchemy models
        
        Format:
        {{
            "entities": [
                {{
                    "entity_name": "User",
                    "pydantic_models": {{
                        "UserCreate": {{"email": "str", "password": "str", "name": "str"}},
                        "UserResponse": {{"id": "str", "email": "str", "name": "str", "created_at": "datetime"}}
                    }},
                    "endpoints": [
                        {{
                            "method": "GET",
                            "path": "/api/v1/users",
                            "description": "Get all users",
                            "response_model": "List[UserResponse]"
                        }},
                        {{
                            "method": "POST",
                            "path": "/api/v1/users",
                            "description": "Create a new user",
                            "request_model": "UserCreate",
                            "response_model": "UserResponse"
                        }}
                    ],
                    "sqlalchemy_model": {{
                        "table_name": "users",
                        "fields": {{
                            "id": "UUID",
                            "email": "String",
                            "password": "String",
                            "name": "String",
                            "created_at": "DateTime"
                        }}
                    }}
                }}
            ]
        }}
        
        Generate APIs for 2-3 entities based on the requirements. Keep it simple and focused.
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a Senior Backend Developer. Return only valid JSON. No markdown, no code blocks."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            result = self._parse_response(response.choices[0].message.content)
            return result
            
        except Exception as e:
            logger.error(f"Error generating API endpoints: {e}")
            return {"entities": []}
    
    async def generate_database_schema(self, requirements: List[Dict]) -> str:
        """Generate SQLAlchemy database schema from requirements."""
        req_text = json.dumps(requirements, indent=2)
        
        prompt = f"""
        You are a Senior Database Architect. Generate SQLAlchemy models based on these requirements:
        
        Requirements:
        {req_text}
        
        IMPORTANT: Return ONLY valid Python code. No markdown, no explanations.
        
        Generate SQLAlchemy models with:
        1. Table names
        2. Columns with types
        3. Relationships (foreign keys)
        4. Indexes
        
        Format:
        from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, UUID
        from sqlalchemy.orm import relationship
        from sqlalchemy.dialects.postgresql import UUID
        import uuid
        from sqlalchemy.sql import func
        
        class User(Base):
            __tablename__ = "users"
            id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
            email = Column(String, unique=True, nullable=False)
            password = Column(String, nullable=False)
            name = Column(String)
            created_at = Column(DateTime, server_default=func.now())
            orders = relationship("Order", back_populates="user")
        
        Generate models for 2-3 entities.
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a Senior Database Architect. Return only valid Python code."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Error generating database schema: {e}")
            return "# Error generating database schema"
    
    def _parse_response(self, response: str) -> Dict:
        """Parse AI response to extract valid JSON."""
        if not response or not response.strip():
            return {"entities": []}
        
        response = response.strip()
        
        # Remove markdown code blocks
        cleaned = re.sub(r'```(?:json)?\s*', '', response)
        cleaned = re.sub(r'```\s*', '', cleaned)
        cleaned = cleaned.strip()
        
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass
        
        # Try to find JSON object
        pattern = r'\{[\s\S]*\}'
        match = re.search(pattern, response, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
        
        # Try to fix common issues
        try:
            fixed = re.sub(r"'", '"', response)
            fixed = re.sub(r',\s*}', '}', fixed)
            fixed = re.sub(r',\s*]', ']', fixed)
            return json.loads(fixed)
        except json.JSONDecodeError:
            pass
        
        logger.warning("Could not parse JSON, using fallback")
        return {"entities": []}