"""Project management API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel
import logging

from app.core.database import get_db
from app.models.project import Project
from app.models.requirement import Requirement

router = APIRouter()
logger = logging.getLogger(__name__)


class ProjectCreateRequest(BaseModel):
    name: str
    description: Optional[str] = None


class ProjectUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


def _serialize(project: Project, db: Session) -> dict:
    requirement_count = db.query(Requirement).filter(Requirement.project_id == project.id).count()
    return {
        "id": str(project.id),
        "name": project.name,
        "description": project.description,
        "requirement_count": requirement_count,
        "created_at": project.created_at.isoformat() if project.created_at else None,
        "updated_at": project.updated_at.isoformat() if project.updated_at else None,
    }


@router.post("/")
async def create_project(request: ProjectCreateRequest, db: Session = Depends(get_db)):
    """Create a new project."""
    if not request.name.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Project name is required")
    try:
        project = Project(name=request.name.strip(), description=request.description)
        db.add(project)
        db.commit()
        db.refresh(project)
        return _serialize(project, db)
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating project: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to create project: {str(e)}")


@router.get("/")
async def list_projects(db: Session = Depends(get_db)):
    """List all projects, most recently created first."""
    projects = db.query(Project).order_by(Project.created_at.desc()).all()
    return [_serialize(p, db) for p in projects]


@router.get("/{project_id}")
async def get_project(project_id: str, db: Session = Depends(get_db)):
    """Get a single project by ID."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return _serialize(project, db)


@router.patch("/{project_id}")
async def update_project(project_id: str, request: ProjectUpdateRequest, db: Session = Depends(get_db)):
    """Edit a project's name and/or description."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    try:
        if request.name is not None:
            if not request.name.strip():
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Project name cannot be empty")
            project.name = request.name.strip()
        if request.description is not None:
            project.description = request.description

        db.commit()
        db.refresh(project)
        return _serialize(project, db)
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating project: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to update project: {str(e)}")


@router.delete("/{project_id}")
async def delete_project(project_id: str, db: Session = Depends(get_db)):
    """Delete a project. Requirements under it are unassigned, not deleted."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    try:
        db.query(Requirement).filter(Requirement.project_id == project_id).update({"project_id": None})
        db.delete(project)
        db.commit()
        return {"message": "Project deleted successfully"}
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting project: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to delete project: {str(e)}")
