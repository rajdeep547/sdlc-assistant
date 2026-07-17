"""
AI Service using Groq API directly (no LangChain dependency).
"""

import json
import re
import logging
from typing import List, Dict
from datetime import datetime
import groq
from app.core.config import settings

logger = logging.getLogger(__name__)

class AIService:
    """AI Service for generating SDLC artifacts using Groq directly."""
    
    def __init__(self):
        """Initialize Groq client."""
        self.client = groq.Groq(api_key=settings.GROQ_API_KEY)
        self.model = settings.GROQ_MODEL
        self.temperature = settings.GROQ_TEMPERATURE
        self.max_tokens = settings.GROQ_MAX_TOKENS
        logger.info(f"✅ AI Service initialized with Groq model: {self.model}")
    
    async def generate_requirements(self, project_description: str) -> List[Dict]:
        """Generate requirements from project description."""
        
        prompt = f"""You are a Senior Software Requirements Engineer with 15+ years of experience.

Generate comprehensive requirements from this project description:

{project_description}

IMPORTANT: Return ONLY valid JSON. No other text. No markdown.

Format:
[
    {{
        "title": "Requirement Title",
        "description": "Detailed description of what the system should do",
        "category": "functional|non-functional|security|performance",
        "priority": "critical|high|medium|low",
        "acceptance_criteria": ["criterion 1", "criterion 2", "criterion 3"],
        "dependencies": [],
        "estimated_effort": "S|M|L|XL"
    }}
]

Generate 5-8 requirements covering:
- Core functionality (2-3)
- Security (1-2)
- Performance (1)
- User experience (1)
"""
        
        try:
            logger.info("🔄 Generating requirements with Groq...")
            
            # Call Groq API directly
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a Senior Software Requirements Engineer. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            response_text = response.choices[0].message.content
            requirements = self._parse_response(response_text)
            
            # Enrich with metadata
            enriched = []
            for idx, req in enumerate(requirements):
                enriched.append({
                    **req,
                    "id": f"REQ-{idx + 1:03d}",
                    "status": "draft",
                    "created_at": datetime.utcnow().isoformat()
                })
            
            logger.info(f"✅ Generated {len(enriched)} requirements")
            return enriched
            
        except Exception as e:
            logger.error(f"❌ Error generating requirements: {e}")
            raise
    
    async def generate_user_stories(self, requirements: List[Dict]) -> List[Dict]:
        """Generate user stories from requirements."""
        
        req_text = json.dumps(requirements, indent=2)
        
        prompt = f"""Convert these requirements to Agile user stories following INVEST principles.

Requirements:
{req_text}

IMPORTANT: Return ONLY valid JSON. No other text. No markdown.

For each requirement, generate 1-2 user stories.

Format:
[
    {{
        "title": "Story Title",
        "description": "As a [role], I want [action], so that [benefit]",
        "acceptance_criteria": ["criterion 1", "criterion 2", "criterion 3"],
        "story_points": 1|2|3|5|8|13,
        "priority": "critical|high|medium|low"
    }}
]

Story Points Guide:
1 = Simple change, minimal logic
2 = Basic feature, straightforward
3 = Moderate complexity, multiple steps
5 = Complex feature, several integrations
8 = Very complex, many dependencies
"""
        
        try:
            logger.info("🔄 Generating user stories with Groq...")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an Agile Coach. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            response_text = response.choices[0].message.content
            stories = self._parse_response(response_text)
            
            enriched = []
            for idx, story in enumerate(stories):
                enriched.append({
                    **story,
                    "id": f"US-{idx + 1:03d}",
                    "status": "draft",
                    "created_at": datetime.utcnow().isoformat()
                })
            
            logger.info(f"✅ Generated {len(enriched)} user stories")
            return enriched
            
        except Exception as e:
            logger.error(f"❌ Error generating stories: {e}")
            raise
    
    def _parse_response(self, response: str) -> List[Dict]:
        """Parse AI response to extract valid JSON."""
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass
        
        # Try to extract from markdown code blocks
        pattern = r'```(?:json)?\s*([\s\S]*?)\s*```'
        matches = re.findall(pattern, response)
        if matches:
            try:
                return json.loads(matches[0])
            except json.JSONDecodeError:
                pass
        
        # Try to find array pattern
        pattern = r'\[\s*\{[\s\S]*\}\s*\]'
        match = re.search(pattern, response, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
        
        # Try cleaning the response
        cleaned = re.sub(r'```json\s*', '', response)
        cleaned = re.sub(r'```\s*', '', cleaned)
        cleaned = cleaned.strip()
        
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            logger.error(f"❌ Could not parse JSON from: {response[:200]}...")
            raise ValueError("Invalid JSON response from AI")