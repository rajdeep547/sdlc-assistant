"""
Project Progress Tracking Service.
Tracks requirements, stories, sprints, and overall progress.
"""

import logging
from typing import List, Dict
from sqlalchemy.orm import Session
from app.models.requirement import Requirement, UserStory
from app.models.sprint import Sprint, SprintBacklogItem

logger = logging.getLogger(__name__)

class TrackingService:
    """Service for tracking project progress."""
    
    @staticmethod
    def get_project_overview(db: Session) -> Dict:
        """Get overall project progress."""
        total_reqs = db.query(Requirement).count()
        completed_reqs = db.query(Requirement).filter(Requirement.status == "implemented").count()
        
        total_stories = db.query(UserStory).count()
        completed_stories = db.query(UserStory).filter(UserStory.status == "implemented").count()
        
        total_sprints = db.query(Sprint).count()
        active_sprints = db.query(Sprint).filter(Sprint.status == "active").count()
        completed_sprints = db.query(Sprint).filter(Sprint.status == "completed").count()
        
        return {
            "requirements": {
                "total": total_reqs,
                "completed": completed_reqs,
                "in_progress": total_reqs - completed_reqs,
                "completion_rate": (completed_reqs / total_reqs * 100) if total_reqs > 0 else 0
            },
            "stories": {
                "total": total_stories,
                "completed": completed_stories,
                "in_progress": total_stories - completed_stories,
                "completion_rate": (completed_stories / total_stories * 100) if total_stories > 0 else 0
            },
            "sprints": {
                "total": total_sprints,
                "active": active_sprints,
                "completed": completed_sprints,
                "completion_rate": (completed_sprints / total_sprints * 100) if total_sprints > 0 else 0
            },
            "overall_progress": 0  # Calculate based on weighted average
        }
    
    @staticmethod
    def get_sprint_velocity(db: Session) -> List[Dict]:
        """Calculate velocity per sprint."""
        sprints = db.query(Sprint).all()
        velocity_data = []
        
        for sprint in sprints:
            if sprint.status == "completed":
                total_points = sum(
                    item.story.story_points 
                    for item in sprint.backlog_items 
                    if item.story
                )
                velocity_data.append({
                    "sprint_id": str(sprint.id),
                    "sprint_name": sprint.name,
                    "total_points": total_points,
                    "completed_points": total_points,  # All completed if sprint is done
                    "velocity": total_points
                })
            elif sprint.status == "active":
                total_points = sum(
                    item.story.story_points 
                    for item in sprint.backlog_items 
                    if item.story
                )
                completed_points = sum(
                    item.story.story_points 
                    for item in sprint.backlog_items 
                    if item.story and item.status == "implemented"
                )
                velocity_data.append({
                    "sprint_id": str(sprint.id),
                    "sprint_name": sprint.name,
                    "total_points": total_points,
                    "completed_points": completed_points,
                    "velocity": completed_points
                })
        
        return velocity_data