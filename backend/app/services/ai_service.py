"""
AI Service using Groq API directly.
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
    """AI Service for generating SDLC artifacts using Groq."""
    
    def __init__(self):
        self.client = groq.Groq(api_key=settings.GROQ_API_KEY)
        self.model = settings.GROQ_MODEL
        self.temperature = settings.GROQ_TEMPERATURE
        self.max_tokens = settings.GROQ_MAX_TOKENS
        logger.info(f"✅ AI Service initialized with Groq model: {self.model}")
    
    def _map_category(self, category: str) -> str:
        """Map AI-generated category to valid enum values."""
        valid_categories = {
            "functional": "functional",
            "non-functional": "non-functional",
            "security": "security",
            "performance": "performance",
            "user experience": "non-functional",
            "usability": "non-functional",
            "accessibility": "non-functional",
            "ui": "functional",
            "ux": "non-functional",
            "frontend": "functional",
            "backend": "functional",
        }
        
        category_lower = category.lower().strip()
        if category_lower in valid_categories:
            return valid_categories[category_lower]
        
        for valid in ["functional", "security", "performance"]:
            if valid in category_lower:
                return valid
        
        return "non-functional"
    
    async def generate_requirements(self, project_description: str) -> List[Dict]:
        """Generate requirements from project description."""
        
        prompt = f"""You are a Senior Software Requirements Engineer.

Generate comprehensive requirements from this project description:

{project_description}

IMPORTANT: Return ONLY valid JSON. No other text. No markdown.

Use ONLY these exact values for category: "functional", "non-functional", "security", "performance"

Format:
[
    {{
        "title": "Requirement Title",
        "description": "Detailed description",
        "category": "functional|non-functional|security|performance",
        "priority": "critical|high|medium|low",
        "acceptance_criteria": ["criterion 1", "criterion 2", "criterion 3"],
        "dependencies": [],
        "estimated_effort": "S|M|L|XL"
    }}
]

Generate 5-8 requirements.
"""
        
        try:
            logger.info("🔄 Generating requirements...")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            response_text = response.choices[0].message.content
            requirements = self._parse_response(response_text)
            
            enriched = []
            for idx, req in enumerate(requirements):
                category = self._map_category(req.get("category", "functional"))
                priority = req.get("priority", "medium").lower()
                if priority not in ["critical", "high", "medium", "low"]:
                    priority = "medium"
                    
                enriched.append({
                    "title": req.get("title", f"Requirement {idx + 1}"),
                    "description": req.get("description", ""),
                    "category": category,
                    "priority": priority,
                    "acceptance_criteria": req.get("acceptance_criteria", []),
                    "dependencies": req.get("dependencies", []),
                    "estimated_effort": req.get("estimated_effort", "M")
                })
            
            logger.info(f"✅ Generated {len(enriched)} requirements")
            return enriched
            
        except Exception as e:
            logger.error(f"❌ Error: {e}")
            raise
    
    async def generate_user_stories(self, requirements: List[Dict]) -> List[Dict]:
        """Generate user stories from requirements."""
        
        req_text = json.dumps(requirements, indent=2)
        
        prompt = f"""Convert these requirements to Agile user stories.

Requirements:
{req_text}

IMPORTANT: Return ONLY valid JSON. No other text. No markdown.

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
"""
        
        try:
            logger.info("🔄 Generating stories...")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            response_text = response.choices[0].message.content
            stories = self._parse_response(response_text)
            
            enriched = []
            for idx, story in enumerate(stories):
                priority = story.get("priority", "medium").lower()
                if priority not in ["critical", "high", "medium", "low"]:
                    priority = "medium"
                    
                enriched.append({
                    "title": story.get("title", f"Story {idx + 1}"),
                    "description": story.get("description", ""),
                    "acceptance_criteria": story.get("acceptance_criteria", []),
                    "story_points": story.get("story_points", 3),
                    "priority": priority
                })
            
            logger.info(f"✅ Generated {len(enriched)} user stories")
            return enriched
            
        except Exception as e:
            logger.error(f"❌ Error: {e}")
            raise
    
    def _parse_response(self, response: str) -> List[Dict]:
        """Parse AI response to extract valid JSON."""
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass
        
        pattern = r'```(?:json)?\s*([\s\S]*?)\s*```'
        matches = re.findall(pattern, response)
        if matches:
            try:
                return json.loads(matches[0])
            except:
                pass
        
        pattern = r'\[\s*\{[\s\S]*\}\s*\]'
        match = re.search(pattern, response, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except:
                pass
        
        cleaned = re.sub(r'```json\s*', '', response)
        cleaned = re.sub(r'```\s*', '', cleaned)
        cleaned = cleaned.strip()
        
        try:
            return json.loads(cleaned)
        except:
            logger.error(f"❌ Could not parse JSON from: {response[:200]}...")
            return []