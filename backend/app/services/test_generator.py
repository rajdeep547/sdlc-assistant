"""
Test Case Generation Service using Groq AI.
Generates unit tests, integration tests, and test cases.
"""

import json
import re
import logging
from typing import List, Dict
import groq
from app.core.config import settings

logger = logging.getLogger(__name__)

class TestGeneratorService:
    """Service for generating test cases."""
    
    def __init__(self):
        self.client = groq.Groq(api_key=settings.GROQ_API_KEY)
        self.model = settings.GROQ_MODEL
        self.temperature = 0.3
        self.max_tokens = 4000
    
    async def generate_unit_tests(self, code_data: Dict) -> str:
        """Generate unit tests for code."""
        prompt = f"""
        Generate unit tests for this code:
        
        Code: {code_data.get('code', 'No code provided')}
        Language: {code_data.get('language', 'Python')}
        
        Return ONLY Python/pytest code with:
        - Test class with proper setup
        - Test methods for each function
        - Edge cases
        - Assertions
        - Mocking where needed
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a QA Engineer. Return only test code."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Error generating tests: {e}")
            return "# Error generating tests"
    
    async def generate_test_cases(self, requirements: List[Dict]) -> List[Dict]:
        """Generate test cases from requirements."""
        req_text = json.dumps(requirements, indent=2)
        
        prompt = f"""
        Generate test cases from these requirements:
        
        {req_text}
        
        Return JSON array of test cases:
        [
            {{
                "id": "TC-001",
                "title": "Test title",
                "description": "Test description",
                "requirement_id": "REQ-001",
                "preconditions": ["precondition 1"],
                "steps": ["step 1", "step 2"],
                "expected_result": "Expected result",
                "priority": "high|medium|low"
            }}
        ]
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a QA Engineer. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            return self._parse_response(response.choices[0].message.content)
        except Exception as e:
            logger.error(f"Error generating test cases: {e}")
            return []
    
    def _parse_response(self, response: str) -> List[Dict]:
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pattern = r'\[[\s\S]*\]'
            match = re.search(pattern, response, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except:
                    pass
            return []