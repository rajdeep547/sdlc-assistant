"""
Frontend Component Generation Service using Groq AI.
Generates React components, TypeScript interfaces, and API integration.
"""

import json
import re
import logging
from typing import List, Dict, Any
import groq
from app.core.config import settings

logger = logging.getLogger(__name__)

class FrontendGeneratorService:
    """Service for generating frontend components from requirements."""
    
    def __init__(self):
        self.client = groq.Groq(api_key=settings.GROQ_API_KEY)
        self.model = settings.GROQ_MODEL
        self.temperature = 0.3
        self.max_tokens = 4000
    
    async def generate_react_component(self, requirements: List[Dict]) -> Dict:
        """Generate React components from requirements."""
        req_text = json.dumps(requirements, indent=2)
        
        prompt = f"""
        You are a Senior Frontend Developer. Generate React components based on these requirements:
        
        Requirements:
        {req_text}
        
        IMPORTANT: Return ONLY valid JSON. No markdown, no explanations.
        
        Generate the following for each feature:
        1. Component name and purpose
        2. TypeScript interfaces
        3. Component structure with useState, useEffect
        4. API integration (axios/fetch)
        5. Tailwind CSS styling
        
        Format:
        {{
            "components": [
                {{
                    "name": "UserRegistration",
                    "description": "User registration form component",
                    "props": ["onSuccess", "onError"],
                    "state": {{
                        "email": "string",
                        "password": "string",
                        "name": "string",
                        "loading": "boolean"
                    }},
                    "api_calls": [
                        {{
                            "method": "POST",
                            "endpoint": "/api/v1/users",
                            "data": "UserCreate"
                        }}
                    ],
                    "code": "import React, {{ useState }} from 'react';\\n...\\nexport default UserRegistration;"
                }}
            ],
            "typescript_interfaces": {{
                "UserCreate": "{{ email: string; password: string; name: string }}",
                "UserResponse": "{{ id: string; email: string; name: string; created_at: string }}"
            }},
            "api_service": "import axios from 'axios';\\n...\\nexport const api = {{ ... }};"
        }}
        
        Generate 3-5 components based on the requirements.
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a Senior Frontend Developer. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            return self._parse_response(response.choices[0].message.content)
            
        except Exception as e:
            logger.error(f"Error generating frontend components: {e}")
            raise
    
    async def generate_typescript_types(self, requirements: List[Dict]) -> str:
        """Generate TypeScript type definitions from requirements."""
        req_text = json.dumps(requirements, indent=2)
        
        prompt = f"""
        You are a Senior Frontend Developer. Generate TypeScript type definitions based on these requirements:
        
        Requirements:
        {req_text}
        
        IMPORTANT: Return ONLY valid TypeScript code. No markdown, no explanations.
        
        Generate:
        1. Interface definitions for all entities
        2. API request/response types
        3. Component prop types
        
        Format:
        // User types
        export interface User {{
            id: string;
            email: string;
            name: string;
            created_at: string;
        }}
        
        export interface UserCreate {{
            email: string;
            password: string;
            name: string;
        }}
        
        export interface ApiResponse<T> {{
            data: T;
            message: string;
            status: number;
        }}
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a Senior Frontend Developer. Return only valid TypeScript code."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Error generating TypeScript types: {e}")
            raise
    
    async def generate_api_service(self, requirements: List[Dict]) -> str:
        """Generate API service file for frontend."""
        req_text = json.dumps(requirements, indent=2)
        
        prompt = f"""
        You are a Senior Frontend Developer. Generate an API service file based on these requirements:
        
        Requirements:
        {req_text}
        
        IMPORTANT: Return ONLY valid TypeScript code. No markdown, no explanations.
        
        Generate:
        1. API client configuration (axios/fetch)
        2. API endpoints for each entity
        3. Request/response types
        
        Format:
        import axios from 'axios';
        
        const api = axios.create({{
            baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000',
            headers: {{
                'Content-Type': 'application/json',
            }},
        }});
        
        export const userApi = {{
            getAll: () => api.get('/api/v1/users'),
            create: (data: UserCreate) => api.post('/api/v1/users', data),
            getById: (id: string) => api.get(`/api/v1/users/${{id}}`),
            update: (id: string, data: UserUpdate) => api.put(`/api/v1/users/${{id}}`, data),
            delete: (id: string) => api.delete(`/api/v1/users/${{id}}`),
        }};
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a Senior Frontend Developer. Return only valid TypeScript code."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Error generating API service: {e}")
            raise
    
    def _parse_response(self, response: str) -> Dict:
        """Parse AI response to extract valid JSON."""
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pattern = r'```(?:json)?\s*([\s\S]*?)\s*```'
            matches = re.findall(pattern, response)
            if matches:
                try:
                    return json.loads(matches[0])
                except:
                    pass
            
            pattern = r'\{[\s\S]*\}'
            match = re.search(pattern, response, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except:
                    pass
            
            raise ValueError("Could not parse JSON response")