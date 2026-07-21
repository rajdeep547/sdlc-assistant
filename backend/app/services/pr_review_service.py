"""
Pull Request Review Service using Groq AI.
Analyzes code changes and provides feedback.
"""

import json
import re
import logging
from typing import List, Dict, Any
import groq
from app.core.config import settings

logger = logging.getLogger(__name__)

class PRReviewService:
    """Service for AI-powered pull request review."""
    
    def __init__(self):
        self.client = groq.Groq(api_key=settings.GROQ_API_KEY)
        self.model = settings.GROQ_MODEL
        self.temperature = 0.3
        self.max_tokens = 4000
    
    async def review_pr(self, pr_data: Dict) -> Dict:
        """Review a pull request and provide feedback."""
        prompt = f"""
        You are a Senior Software Engineer. Review this pull request:
        
        Title: {pr_data.get('title', 'No title')}
        Description: {pr_data.get('description', 'No description')}
        Changes: {pr_data.get('changes', 'No changes provided')}
        
        Provide feedback in JSON format:
        {{
            "overall_assessment": "Summary of the PR",
            "code_quality": {{
                "score": 1-10,
                "issues": ["issue 1", "issue 2"],
                "suggestions": ["suggestion 1", "suggestion 2"]
            }},
            "security_concerns": ["concern 1", "concern 2"],
            "performance_issues": ["issue 1", "issue 2"],
            "best_practices": {{
                "followed": ["practice 1", "practice 2"],
                "violated": ["violation 1", "violation 2"]
            }},
            "recommendation": "approve|request_changes|comment",
            "comments": ["comment 1", "comment 2"]
        }}
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a Senior Software Engineer. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            return self._parse_response(response.choices[0].message.content)
        except Exception as e:
            logger.error(f"Error reviewing PR: {e}")
            return {"error": str(e)}
    
    def _parse_response(self, response: str) -> Dict:
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pattern = r'\{[\s\S]*\}'
            match = re.search(pattern, response, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except:
                    pass
            return {"error": "Could not parse response"}