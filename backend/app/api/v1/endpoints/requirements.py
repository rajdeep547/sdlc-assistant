"""
API endpoints for requirements and user stories.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Optional
from pydantic import BaseModel
from app.core.database import get_db
from app.models.requirement import Requirement, UserStory, StatusEnum, PriorityEnum
from app.services.ai_service import AIService
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

# ===== Request/Response Models =====

class RequirementGenerateRequest(BaseModel):
    project_description: str

class RequirementResponse(BaseModel):
    id: str
    title: str
    description: str
    category: str
    priority: str
    status: str
    acceptance_criteria: List[str]
    estimated_effort: str

class UserStoryResponse(BaseModel):
    id: str
    title: str
    description: str
    acceptance_criteria: List[str]
    story_points: int
    priority: str
    status: str

class RequirementUpdateRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    acceptance_criteria: Optional[List[str]] = None
    estimated_effort: Optional[str] = None

class StoryUpdateRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    acceptance_criteria: Optional[List[str]] = None
    story_points: Optional[int] = None
    priority: Optional[str] = None
    status: Optional[str] = None

class StatusUpdateRequest(BaseModel):
    status: str  # draft, review, approved, implemented, rejected

class BulkStatusUpdateRequest(BaseModel):
    requirement_ids: List[str]
    status: str

# ===== GENERATE ENDPOINTS =====

@router.post("/generate", response_model=List[RequirementResponse])
async def generate_requirements(
    request: RequirementGenerateRequest,
    db: Session = Depends(get_db)
):
    """Generate AI-powered requirements from project description."""
    try:
        # Initialize AI service
        ai_service = AIService()
        
        # Generate requirements
        requirements_data = await ai_service.generate_requirements(
            request.project_description
        )
        
        # Save to database
        saved_requirements = []
        for req_data in requirements_data:
            requirement = Requirement(
                title=req_data["title"],
                description=req_data["description"],
                category=req_data["category"],
                priority=req_data["priority"],
                status="draft",
                acceptance_criteria=req_data.get("acceptance_criteria", []),
                dependencies=req_data.get("dependencies", []),
                estimated_effort=req_data.get("estimated_effort", "M")
            )
            db.add(requirement)
            db.flush()
            saved_requirements.append(requirement)
        
        db.commit()
        
        # Return response
        return [
            {
                "id": str(req.id),
                "title": req.title,
                "description": req.description,
                "category": req.category.value,
                "priority": req.priority.value,
                "status": req.status.value,
                "acceptance_criteria": req.acceptance_criteria,
                "estimated_effort": req.estimated_effort
            }
            for req in saved_requirements
        ]
        
    except Exception as e:
        logger.error(f"Error generating requirements: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate requirements: {str(e)}"
        )

@router.post("/stories/generate", response_model=List[UserStoryResponse])
async def generate_user_stories(
    requirement_ids: List[str],
    db: Session = Depends(get_db)
):
    """Generate user stories from requirements."""
    try:
        # Fetch requirements
        requirements = db.query(Requirement).filter(
            Requirement.id.in_(requirement_ids)
        ).all()
        
        if not requirements:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No requirements found"
            )
        
        # Convert to dict
        requirements_data = [
            {
                "title": req.title,
                "description": req.description,
                "acceptance_criteria": req.acceptance_criteria,
                "priority": req.priority.value
            }
            for req in requirements
        ]
        
        # Generate stories
        ai_service = AIService()
        stories_data = await ai_service.generate_user_stories(requirements_data)
        
        # Save to database
        saved_stories = []
        for story_data in stories_data:
            story = UserStory(
                requirement_id=requirements[0].id,
                title=story_data["title"],
                description=story_data["description"],
                acceptance_criteria=story_data.get("acceptance_criteria", []),
                story_points=story_data.get("story_points", 3),
                priority=story_data.get("priority", "medium"),
                status="draft"
            )
            db.add(story)
            db.flush()
            saved_stories.append(story)
        
        db.commit()
        
        return [
            {
                "id": str(story.id),
                "title": story.title,
                "description": story.description,
                "acceptance_criteria": story.acceptance_criteria,
                "story_points": story.story_points,
                "priority": story.priority.value,
                "status": story.status.value
            }
            for story in saved_stories
        ]
        
    except Exception as e:
        logger.error(f"Error generating stories: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate stories: {str(e)}"
        )

# ===== GET ENDPOINTS =====

@router.get("/", response_model=List[RequirementResponse])
async def get_requirements(
    db: Session = Depends(get_db)
):
    """Get all requirements."""
    requirements = db.query(Requirement).all()
    return [
        {
            "id": str(req.id),
            "title": req.title,
            "description": req.description,
            "category": req.category.value,
            "priority": req.priority.value,
            "status": req.status.value,
            "acceptance_criteria": req.acceptance_criteria,
            "estimated_effort": req.estimated_effort
        }
        for req in requirements
    ]

@router.get("/{requirement_id}")
async def get_requirement(
    requirement_id: str,
    db: Session = Depends(get_db)
):
    """Get a specific requirement by ID."""
    requirement = db.query(Requirement).filter(Requirement.id == requirement_id).first()
    
    if not requirement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Requirement not found"
        )
    
    return {
        "id": str(requirement.id),
        "title": requirement.title,
        "description": requirement.description,
        "category": requirement.category.value,
        "priority": requirement.priority.value,
        "status": requirement.status.value,
        "acceptance_criteria": requirement.acceptance_criteria,
        "estimated_effort": requirement.estimated_effort,
        "created_at": requirement.created_at,
        "updated_at": requirement.updated_at
    }

@router.get("/stories/")
async def get_all_stories(
    db: Session = Depends(get_db)
):
    """Get all user stories."""
    stories = db.query(UserStory).all()
    return [
        {
            "id": str(story.id),
            "requirement_id": str(story.requirement_id),
            "title": story.title,
            "description": story.description,
            "acceptance_criteria": story.acceptance_criteria,
            "story_points": story.story_points,
            "priority": story.priority.value,
            "status": story.status.value,
            "created_at": story.created_at
        }
        for story in stories
    ]

# ===== UPDATE ENDPOINTS =====

@router.patch("/{requirement_id}/status")
async def update_requirement_status(
    requirement_id: str,
    request: StatusUpdateRequest,
    db: Session = Depends(get_db)
):
    """Update the status of a requirement."""
    try:
        # Find the requirement
        requirement = db.query(Requirement).filter(Requirement.id == requirement_id).first()
        
        if not requirement:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Requirement not found"
            )
        
        # Validate status
        valid_statuses = [s.value for s in StatusEnum]
        if request.status not in valid_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
            )
        
        # Update status
        requirement.status = request.status
        db.commit()
        db.refresh(requirement)
        
        return {
            "message": f"Status updated to {request.status}",
            "requirement": {
                "id": str(requirement.id),
                "title": requirement.title,
                "status": requirement.status.value
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update status: {str(e)}"
        )

@router.patch("/{requirement_id}")
async def update_requirement(
    requirement_id: str,
    request: RequirementUpdateRequest,
    db: Session = Depends(get_db)
):
    """Update a requirement's details."""
    try:
        # Find the requirement
        requirement = db.query(Requirement).filter(Requirement.id == requirement_id).first()
        
        if not requirement:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Requirement not found"
            )
        
        # Update fields if provided
        if request.title is not None:
            requirement.title = request.title
        if request.description is not None:
            requirement.description = request.description
        if request.category is not None:
            requirement.category = request.category
        if request.priority is not None:
            requirement.priority = request.priority
        if request.status is not None:
            valid_statuses = [s.value for s in StatusEnum]
            if request.status not in valid_statuses:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
                )
            requirement.status = request.status
        if request.acceptance_criteria is not None:
            requirement.acceptance_criteria = request.acceptance_criteria
        if request.estimated_effort is not None:
            requirement.estimated_effort = request.estimated_effort
        
        db.commit()
        db.refresh(requirement)
        
        return {
            "message": "Requirement updated successfully",
            "requirement": {
                "id": str(requirement.id),
                "title": requirement.title,
                "description": requirement.description,
                "category": requirement.category.value,
                "priority": requirement.priority.value,
                "status": requirement.status.value,
                "acceptance_criteria": requirement.acceptance_criteria,
                "estimated_effort": requirement.estimated_effort
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating requirement: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update requirement: {str(e)}"
        )

@router.patch("/stories/{story_id}/status")
async def update_story_status(
    story_id: str,
    request: StatusUpdateRequest,
    db: Session = Depends(get_db)
):
    """Update the status of a user story."""
    try:
        story = db.query(UserStory).filter(UserStory.id == story_id).first()
        
        if not story:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User story not found"
            )
        
        valid_statuses = [s.value for s in StatusEnum]
        if request.status not in valid_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
            )
        
        story.status = request.status
        db.commit()
        db.refresh(story)
        
        return {
            "message": f"Story status updated to {request.status}",
            "story": {
                "id": str(story.id),
                "title": story.title,
                "status": story.status.value
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating story status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update story status: {str(e)}"
        )

@router.patch("/stories/{story_id}")
async def update_story(
    story_id: str,
    request: StoryUpdateRequest,
    db: Session = Depends(get_db)
):
    """Update a user story's details."""
    try:
        story = db.query(UserStory).filter(UserStory.id == story_id).first()
        
        if not story:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User story not found"
            )
        
        if request.title is not None:
            story.title = request.title
        if request.description is not None:
            story.description = request.description
        if request.acceptance_criteria is not None:
            story.acceptance_criteria = request.acceptance_criteria
        if request.story_points is not None:
            story.story_points = request.story_points
        if request.priority is not None:
            story.priority = request.priority
        if request.status is not None:
            valid_statuses = [s.value for s in StatusEnum]
            if request.status not in valid_statuses:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
                )
            story.status = request.status
        
        db.commit()
        db.refresh(story)
        
        return {
            "message": "User story updated successfully",
            "story": {
                "id": str(story.id),
                "title": story.title,
                "description": story.description,
                "acceptance_criteria": story.acceptance_criteria,
                "story_points": story.story_points,
                "priority": story.priority.value,
                "status": story.status.value
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating story: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update story: {str(e)}"
        )

# ===== DELETE ENDPOINTS =====

@router.delete("/{requirement_id}")
async def delete_requirement(
    requirement_id: str,
    db: Session = Depends(get_db)
):
    """Delete a requirement and its associated stories."""
    try:
        requirement = db.query(Requirement).filter(Requirement.id == requirement_id).first()
        
        if not requirement:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Requirement not found"
            )
        
        # Count stories before deletion
        story_count = db.query(UserStory).filter(UserStory.requirement_id == requirement_id).count()
        
        # Delete associated stories (cascade)
        db.query(UserStory).filter(UserStory.requirement_id == requirement_id).delete()
        
        # Delete the requirement
        db.delete(requirement)
        db.commit()
        
        return {
            "message": "Requirement deleted successfully",
            "deleted_requirement": requirement.title,
            "deleted_stories": story_count
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting requirement: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete requirement: {str(e)}"
        )

@router.delete("/stories/{story_id}")
async def delete_story(
    story_id: str,
    db: Session = Depends(get_db)
):
    """Delete a user story."""
    try:
        story = db.query(UserStory).filter(UserStory.id == story_id).first()
        
        if not story:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User story not found"
            )
        
        story_title = story.title
        db.delete(story)
        db.commit()
        
        return {
            "message": "User story deleted successfully",
            "deleted_story": story_title
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting story: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete story: {str(e)}"
        )

# ===== BULK OPERATIONS =====

@router.patch("/bulk-status")
async def bulk_update_status(
    request: BulkStatusUpdateRequest,
    db: Session = Depends(get_db)
):
    """Update status for multiple requirements at once."""
    try:
        valid_statuses = [s.value for s in StatusEnum]
        if request.status not in valid_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
            )
        
        updated_count = 0
        updated_requirements = []
        
        for req_id in request.requirement_ids:
            requirement = db.query(Requirement).filter(Requirement.id == req_id).first()
            if requirement:
                requirement.status = request.status
                updated_count += 1
                updated_requirements.append(requirement.title)
        
        db.commit()
        
        return {
            "message": f"Updated {updated_count} requirements to '{request.status}'",
            "updated_count": updated_count,
            "updated_requirements": updated_requirements[:10]  # Show first 10
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error in bulk update: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update status: {str(e)}"
        )