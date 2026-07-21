"""
Sprint Planning Service.
Creates sprints and manages backlog items.
"""

import json
import logging
from typing import List, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.requirement import UserStory
from app.models.sprint import Sprint, SprintBacklogItem

logger = logging.getLogger(__name__)

class SprintService:
    """Service for sprint planning and management."""
    
    @staticmethod
    def create_sprint(
        db: Session,
        name: str,
        start_date: str,
        end_date: str,
        goal: str = None
    ) -> Sprint:
        """Create a new sprint."""
        sprint = Sprint(
            name=name,
            start_date=datetime.fromisoformat(start_date),
            end_date=datetime.fromisoformat(end_date),
            goal=goal,
            status="planned",
            created_at=datetime.utcnow()
        )
        db.add(sprint)
        db.commit()
        db.refresh(sprint)
        return sprint
    
    @staticmethod
    def add_to_sprint_backlog(
        db: Session,
        sprint_id: str,
        story_ids: List[str],
        priority_order: List[int] = None
    ) -> List[SprintBacklogItem]:
        """Add user stories to sprint backlog."""
        items = []
        for idx, story_id in enumerate(story_ids):
            story = db.query(UserStory).filter(UserStory.id == story_id).first()
            if not story:
                continue
            
            backlog_item = SprintBacklogItem(
                sprint_id=sprint_id,
                story_id=story_id,
                priority_order=priority_order[idx] if priority_order else idx,
                status="backlog"
            )
            db.add(backlog_item)
            items.append(backlog_item)
        
        db.commit()
        return items
    
    @staticmethod
    def calculate_velocity(stories: List[Dict]) -> Dict:
        """Calculate sprint velocity from completed stories."""
        total_points = sum(story.get('story_points', 0) for story in stories)
        completed_points = sum(
            story.get('story_points', 0) 
            for story in stories 
            if story.get('status') == 'implemented'
        )
        
        return {
            "total_points": total_points,
            "completed_points": completed_points,
            "velocity": completed_points / len(stories) if stories else 0,
            "stories_count": len(stories)
        }
    
    @staticmethod
    def generate_burndown_data(sprint: Sprint, items: List[SprintBacklogItem]) -> List[Dict]:
        """Generate burndown chart data for a sprint."""
        total_points = sum(item.story.story_points for item in items)
        days = (sprint.end_date - sprint.start_date).days + 1
        
        burndown = []
        for day in range(days):
            date = sprint.start_date + timedelta(days=day)
            completed_points = sum(
                item.story.story_points 
                for item in items 
                if item.status == 'implemented' 
                and item.updated_at.date() <= date.date()
            )
            burndown.append({
                "date": date.isoformat(),
                "remaining_points": total_points - completed_points,
                "completed_points": completed_points,
                "total_points": total_points
            })
        
        return burndown