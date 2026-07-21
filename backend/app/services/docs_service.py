"""
Documentation Generation Service using Groq AI.
Generates README, API docs, and user guides.
"""

import json
import logging
from typing import List, Dict
import groq
from app.core.config import settings

logger = logging.getLogger(__name__)

class DocsService:
    """Service for generating documentation."""
    
    def __init__(self):
        self.client = groq.Groq(api_key=settings.GROQ_API_KEY)
        self.model = settings.GROQ_MODEL
        self.temperature = 0.3
        self.max_tokens = 4000
    
    async def generate_readme(self, project_data: Dict) -> str:
        """Generate README.md for the project."""
        prompt = f"""
        Generate a professional README.md for this project:
        
        Project Name: {project_data.get('name', 'My Project')}
        Description: {project_data.get('description', '')}
        Features: {project_data.get('features', [])}
        Tech Stack: {project_data.get('tech_stack', [])}
        
        Include:
        - Project title and description
        - Features list
        - Tech stack
        - Installation instructions
        - Usage examples
        - API documentation
        - Contributing guidelines
        - License
        
        Return ONLY the README markdown content.
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a Technical Writer. Return only markdown."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Error generating README: {e}")
            return "# Error generating documentation"
    
    async def generate_api_docs(self, api_endpoints: List[Dict]) -> str:
        """Generate API documentation."""
        endpoints_text = json.dumps(api_endpoints, indent=2)
        prompt = f"""
        Generate API documentation for these endpoints:
        
        {endpoints_text}
        
        Include:
        - Base URL
        - Authentication
        - Endpoint descriptions
        - Request/Response examples
        - Error codes
        
        Return ONLY markdown.
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a Technical Writer. Return only markdown."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Error generating API docs: {e}")
            return "# Error generating API documentation"