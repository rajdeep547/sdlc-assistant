"""
GitHub and Slack Integration Service.
Handles webhooks, notifications, and CI/CD triggers.
"""

import json
import logging
import httpx
from typing import Dict, Any
from app.core.config import settings

logger = logging.getLogger(__name__)

class IntegrationService:
    """Service for GitHub and Slack integrations."""
    
    def __init__(self):
        self.github_token = settings.GITHUB_TOKEN
        self.slack_webhook = settings.SLACK_WEBHOOK_URL
    
    async def notify_slack(self, message: str, channel: str = None) -> bool:
        """Send a notification to Slack."""
        if not self.slack_webhook:
            logger.warning("Slack webhook URL not configured")
            return False
        
        try:
            payload = {
                "text": message,
                "channel": channel
            }
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.slack_webhook,
                    json=payload,
                    timeout=10.0
                )
                return response.status_code == 200
        except Exception as e:
            logger.error(f"Error sending Slack notification: {e}")
            return False
    
    async def create_github_pr_comment(self, repo: str, pr_number: int, comment: str) -> bool:
        """Create a comment on a GitHub PR."""
        if not self.github_token:
            logger.warning("GitHub token not configured")
            return False
        
        try:
            url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
            headers = {
                "Authorization": f"Bearer {self.github_token}",
                "Accept": "application/vnd.github.v3+json"
            }
            payload = {"body": comment}
            
            async with httpx.AsyncClient() as client:
                response = await client.post(url, headers=headers, json=payload, timeout=10.0)
                return response.status_code == 201
        except Exception as e:
            logger.error(f"Error creating PR comment: {e}")
            return False
    
    async def trigger_ci_cd(self, repo: str, event: str, data: Dict) -> bool:
        """Trigger CI/CD pipeline."""
        # This would integrate with GitHub Actions, Jenkins, etc.
        logger.info(f"CI/CD trigger: {event} for {repo}")
        return True