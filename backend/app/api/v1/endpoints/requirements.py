"""
API endpoints for requirements, user stories, UML diagrams, sprint planning,
backend API generation, frontend component generation, PR review, documentation,
test generation, tracking, RAG chatbot, and integrations.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session
from typing import List, Dict, Optional
import json
from pydantic import BaseModel
from app.core.database import get_db
from app.models.project import Project
from app.models.requirement import Requirement, UserStory, StatusEnum, PriorityEnum, CategoryEnum
from app.models.sprint import Sprint, SprintBacklogItem, SprintStatus, BacklogItemStatus
from app.services.ai_service import AIService
from app.services.uml_service import UMLService
from app.services.sprint_service import SprintService
from app.services.api_generator import APIGeneratorService
from app.services.frontend_generator import FrontendGeneratorService
from app.services.pr_review_service import PRReviewService
from app.services.docs_service import DocsService
from app.services.test_generator import TestGeneratorService
from app.services.tracking_service import TrackingService
from app.services.rag_service import RAGService
from app.services.integration_service import IntegrationService
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

# ============================================
# REQUEST/RESPONSE MODELS
# ============================================

class RequirementGenerateRequest(BaseModel):
    project_description: str
    project_id: Optional[str] = None

class RequirementResponse(BaseModel):
    id: str
    project_id: Optional[str] = None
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

class RequirementCreateRequest(BaseModel):
    title: str
    description: str
    category: str
    priority: str = "medium"
    status: str = "draft"
    acceptance_criteria: List[str] = []
    estimated_effort: str = "M"
    project_id: Optional[str] = None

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

class RequirementIDsRequest(BaseModel):
    requirement_ids: List[str]

# ===== UML DIAGRAM MODELS =====

class UMLGenerateRequest(BaseModel):
    requirement_ids: List[str]

# ===== SPRINT MODELS =====

class CreateSprintRequest(BaseModel):
    name: str
    start_date: str  # ISO format
    end_date: str    # ISO format
    goal: Optional[str] = None
    story_ids: List[str] = []

class UpdateSprintStatusRequest(BaseModel):
    status: str  # planned, active, completed, cancelled

class UpdateBacklogItemStatusRequest(BaseModel):
    status: str  # backlog, todo, in_progress, review, implemented

# ===== PR REVIEW MODELS =====

class PRReviewRequest(BaseModel):
    title: str
    description: str
    changes: str

# ===== DOCUMENTATION MODELS =====

class ReadmeRequest(BaseModel):
    name: str
    description: str
    features: List[str]
    tech_stack: List[str]

# ===== CHAT MODELS =====

class ChatRequest(BaseModel):
    question: str
    context: Optional[str] = None

# ===== INTEGRATION MODELS =====

class SlackRequest(BaseModel):
    message: str
    channel: Optional[str] = None

class PRCommentRequest(BaseModel):
    repo: str
    pr_number: int
    comment: str

class TestGenerateRequest(BaseModel):
    requirement_ids: List[str]

# ============================================
# NEW: DIRECT GENERATION WITHOUT PROJECT
# ============================================

class DirectGenerateRequest(BaseModel):
    description: str
    project_id: Optional[int] = None

# ============================================
# FEATURE 1: GENERATE REQUIREMENTS
# ============================================

@router.post("/generate", response_model=List[RequirementResponse])
async def generate_requirements(
    request: RequirementGenerateRequest,
    db: Session = Depends(get_db)
):
    """Generate AI-powered requirements from project description, scoped to a project."""
    try:
        if request.project_id:
            project = db.query(Project).filter(Project.id == request.project_id).first()
            if not project:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Project not found"
                )

        ai_service = AIService()

        requirements_data = await ai_service.generate_requirements(
            request.project_description
        )

        saved_requirements = []
        for req_data in requirements_data:
            requirement = Requirement(
                project_id=request.project_id,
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

        return [
            {
                "id": str(req.id),
                "project_id": str(req.project_id) if req.project_id else None,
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

# ============================================
# NEW: GENERATE DIRECT (NO DB SAVE)
# ============================================

@router.post("/generate-direct")
async def generate_requirements_direct(
    request: DirectGenerateRequest,
    db: Session = Depends(get_db)
):
    """
    Generate structured requirements from project description WITHOUT saving to database.
    This endpoint works without a project_id.
    """
    try:
        if not request.description:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing 'description' in request body"
            )
        
        ai_service = AIService()
        
        # Generate requirements using AI service
        requirements_data = await ai_service.generate_requirements(request.description)
        
        # Format the response
        formatted_requirements = []
        for req in requirements_data:
            formatted_requirements.append({
                "title": req.get("title", "Untitled Requirement"),
                "description": req.get("description", ""),
                "category": req.get("category", "General"),
                "priority": req.get("priority", "medium"),
                "acceptance_criteria": req.get("acceptance_criteria", []),
                "estimated_effort": req.get("estimated_effort", "M"),
                "dependencies": req.get("dependencies", [])
            })
        
        return {
            "status": "success",
            "message": f"Generated {len(formatted_requirements)} requirements",
            "count": len(formatted_requirements),
            "requirements": formatted_requirements,
            "project_id": request.project_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating requirements: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate requirements: {str(e)}"
        )

# ============================================
# NEW: SAMPLE REQUIREMENTS ENDPOINT (FOR TESTING)
# ============================================

@router.get("/sample")
async def get_sample_requirements():
    """
    Get sample requirements for the e-commerce platform demo.
    This endpoint is useful for testing without AI integration.
    """
    return {
        "status": "success",
        "message": "Sample requirements for e-commerce platform",
        "data": {
            "title": "E-Commerce Platform Requirements",
            "description": "Build a modern e-commerce platform for a fashion retail brand.",
            "overview": "This platform will serve as a comprehensive e-commerce solution for a fashion retail brand, providing seamless shopping experience across devices.",
            "features": [
                "User Authentication & Authorization",
                "Product Browsing by Category",
                "Advanced Search Functionality",
                "Shopping Cart Management",
                "Secure Checkout Process",
                "Product Reviews & Ratings",
                "Order Tracking & History",
                "Wishlist & Favorites",
                "Multiple Payment Gateway Integration",
                "Admin Dashboard"
            ],
            "requirements": [
                {
                    "id": 1,
                    "title": "User Authentication System",
                    "description": "Users should be able to register, login, and manage their account securely",
                    "category": "Authentication",
                    "priority": "high",
                    "acceptance_criteria": [
                        "User can register with email and password",
                        "User can login with email and password",
                        "User can reset password via email",
                        "User can view and update profile information",
                        "User can delete their account",
                        "Session management with JWT tokens"
                    ],
                    "estimated_effort": "L"
                },
                {
                    "id": 2,
                    "title": "Product Catalog Management",
                    "description": "Users should be able to browse products by category and search",
                    "category": "E-commerce",
                    "priority": "high",
                    "acceptance_criteria": [
                        "Products displayed by category",
                        "Search functionality with filters",
                        "Product details page with images and descriptions",
                        "Category filtering and sorting",
                        "Pagination for product listings",
                        "Product recommendations"
                    ],
                    "estimated_effort": "XL"
                },
                {
                    "id": 3,
                    "title": "Shopping Cart Functionality",
                    "description": "Users should be able to add items to cart and manage them",
                    "category": "E-commerce",
                    "priority": "high",
                    "acceptance_criteria": [
                        "Add products to cart",
                        "Update quantities in cart",
                        "Remove items from cart",
                        "View cart summary with total",
                        "Save cart between sessions",
                        "Apply discount codes"
                    ],
                    "estimated_effort": "M"
                },
                {
                    "id": 4,
                    "title": "Secure Checkout System",
                    "description": "Users should be able to checkout securely with payment",
                    "category": "Payment",
                    "priority": "high",
                    "acceptance_criteria": [
                        "Multiple payment methods supported",
                        "Secure payment processing",
                        "Order confirmation with email",
                        "Address management",
                        "Order summary review",
                        "Payment status tracking"
                    ],
                    "estimated_effort": "XL"
                },
                {
                    "id": 5,
                    "title": "Product Reviews & Ratings",
                    "description": "Users should be able to review and rate products",
                    "category": "User Engagement",
                    "priority": "medium",
                    "acceptance_criteria": [
                        "Users can leave reviews on products",
                        "Users can rate products (1-5 stars)",
                        "Reviews visible on product page",
                        "Users can edit or delete their reviews",
                        "Review moderation for admins",
                        "Average rating calculation"
                    ],
                    "estimated_effort": "M"
                },
                {
                    "id": 6,
                    "title": "Order Management System",
                    "description": "Users should be able to track orders and view history",
                    "category": "Order Management",
                    "priority": "medium",
                    "acceptance_criteria": [
                        "Order confirmation after checkout",
                        "Real-time order tracking",
                        "Order history page",
                        "Order status updates",
                        "Cancel order functionality",
                        "Return/refund process"
                    ],
                    "estimated_effort": "L"
                },
                {
                    "id": 7,
                    "title": "Admin Dashboard",
                    "description": "Provide admin interface for managing the platform",
                    "category": "Administration",
                    "priority": "medium",
                    "acceptance_criteria": [
                        "Product management",
                        "Order management",
                        "User management",
                        "Analytics and reporting",
                        "Inventory management"
                    ],
                    "estimated_effort": "XL"
                }
            ],
            "functional_requirements": [
                "User registration and login with social login options",
                "Product catalog management with categories and tags",
                "Shopping cart operations (add, update, remove)",
                "Payment processing with multiple gateways",
                "Order management and tracking",
                "Product reviews and ratings system",
                "Wishlist and favorites management",
                "Admin dashboard for inventory and order management",
                "Email notifications for orders and promotions",
                "Analytics and reporting"
            ],
            "non_functional_requirements": [
                "Secure data handling with SSL/TLS encryption",
                "Fast page load times (< 3 seconds)",
                "Mobile responsive design (all screen sizes)",
                "Scalable architecture (horizontal scaling)",
                "99.9% uptime guarantee",
                "GDPR compliance for user data",
                "Accessible (WCAG 2.1 AA compliant)",
                "Cross-browser compatibility",
                "API rate limiting (1000 requests/minute)",
                "Automated backup and disaster recovery"
            ]
        }
    }

# ============================================
# NEW: TEST GENERATE ENDPOINT (NO AI REQUIRED)
# ============================================

@router.post("/generate-test")
async def generate_test_requirements(
    request: dict,
    db: Session = Depends(get_db)
):
    """
    Test endpoint for requirements generation without AI integration.
    Returns mock requirements for testing purposes.
    """
    description = request.get('description', '')
    
    if not description:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing 'description' in request body"
        )
    
    # Mock requirements based on keywords in description
    mock_requirements = [
        {
            "title": "User Authentication System",
            "description": "Implement secure user authentication including registration, login, and password management",
            "category": "Security",
            "priority": "high",
            "acceptance_criteria": [
                "Users can register with email and password",
                "Users can login with credentials",
                "Password reset functionality",
                "Session management"
            ],
            "estimated_effort": "L"
        },
        {
            "title": "Core Business Logic",
            "description": f"Implement core business logic based on: {description[:100]}...",
            "category": "Core Functionality",
            "priority": "high",
            "acceptance_criteria": [
                "Core features implemented",
                "Business rules enforced",
                "Data validation",
                "Error handling"
            ],
            "estimated_effort": "XL"
        },
        {
            "title": "API Layer",
            "description": "Create RESTful API endpoints for all major features",
            "category": "Backend",
            "priority": "high",
            "acceptance_criteria": [
                "RESTful endpoints created",
                "Proper authentication/authorization",
                "Input validation",
                "Error responses"
            ],
            "estimated_effort": "L"
        },
        {
            "title": "Database Design",
            "description": "Design and implement database schema for the application",
            "category": "Database",
            "priority": "medium",
            "acceptance_criteria": [
                "Database schema designed",
                "Migrations created",
                "Indexes optimized",
                "Data integrity maintained"
            ],
            "estimated_effort": "M"
        },
        {
            "title": "Testing Strategy",
            "description": "Implement comprehensive testing strategy",
            "category": "Quality Assurance",
            "priority": "medium",
            "acceptance_criteria": [
                "Unit tests written",
                "Integration tests created",
                "Test coverage > 80%",
                "CI/CD pipeline configured"
            ],
            "estimated_effort": "M"
        }
    ]
    
    return {
        "status": "success",
        "message": f"Generated {len(mock_requirements)} test requirements",
        "count": len(mock_requirements),
        "requirements": mock_requirements,
        "is_mock": True
    }

# ============================================
# FEATURE 2: GENERATE USER STORIES
# ============================================

@router.post("/stories/generate", response_model=List[UserStoryResponse])
async def generate_user_stories(
    request: RequirementIDsRequest,
    db: Session = Depends(get_db)
):
    """Generate user stories from requirements."""
    try:
        requirement_ids = request.requirement_ids
        
        requirements = db.query(Requirement).filter(
            Requirement.id.in_(requirement_ids)
        ).all()
        
        if not requirements:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No requirements found"
            )
        
        requirements_data = [
            {
                "title": req.title,
                "description": req.description,
                "acceptance_criteria": req.acceptance_criteria,
                "priority": req.priority.value
            }
            for req in requirements
        ]
        
        ai_service = AIService()
        stories_data = await ai_service.generate_user_stories(requirements_data)
        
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

# ============================================
# MANUAL CREATE (NO AI)
# ============================================

@router.post("/", response_model=RequirementResponse)
async def create_requirement(
    request: RequirementCreateRequest,
    db: Session = Depends(get_db)
):
    """Manually add a requirement without AI generation."""
    try:
        if not request.title.strip():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Title is required")
        if not request.description.strip():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Description is required")

        valid_categories = [c.value for c in CategoryEnum]
        if request.category not in valid_categories:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid category. Must be one of: {', '.join(valid_categories)}"
            )
        valid_priorities = [p.value for p in PriorityEnum]
        if request.priority not in valid_priorities:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid priority. Must be one of: {', '.join(valid_priorities)}"
            )
        valid_statuses = [s.value for s in StatusEnum]
        if request.status not in valid_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
            )

        if request.project_id:
            project = db.query(Project).filter(Project.id == request.project_id).first()
            if not project:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

        requirement = Requirement(
            project_id=request.project_id,
            title=request.title.strip(),
            description=request.description.strip(),
            category=request.category,
            priority=request.priority,
            status=request.status,
            acceptance_criteria=request.acceptance_criteria,
            estimated_effort=request.estimated_effort
        )
        db.add(requirement)
        db.commit()
        db.refresh(requirement)

        return {
            "id": str(requirement.id),
            "project_id": str(requirement.project_id) if requirement.project_id else None,
            "title": requirement.title,
            "description": requirement.description,
            "category": requirement.category.value,
            "priority": requirement.priority.value,
            "status": requirement.status.value,
            "acceptance_criteria": requirement.acceptance_criteria,
            "estimated_effort": requirement.estimated_effort
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating requirement: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create requirement: {str(e)}"
        )

# ============================================
# GET ENDPOINTS
# ============================================

@router.get("/", response_model=List[RequirementResponse])
async def get_requirements(
    project_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get requirements, optionally scoped to a single project."""
    query = db.query(Requirement)
    if project_id is not None:
        query = query.filter(Requirement.project_id == project_id)
    requirements = query.order_by(Requirement.created_at.desc()).all()
    return [
        {
            "id": str(req.id),
            "project_id": str(req.project_id) if req.project_id else None,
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

@router.get("/sprints")
async def get_sprints(
    db: Session = Depends(get_db)
):
    """Get all sprints."""
    sprints = db.query(Sprint).all()
    return [
        {
            "id": str(s.id),
            "name": s.name,
            "start_date": s.start_date.isoformat(),
            "end_date": s.end_date.isoformat(),
            "goal": s.goal,
            "status": s.status.value,
            "items_count": len(s.backlog_items)
        }
        for s in sprints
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
        "project_id": str(requirement.project_id) if requirement.project_id else None,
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

# ============================================
# UPDATE ENDPOINTS
# ============================================

@router.patch("/{requirement_id}/status")
async def update_requirement_status(
    requirement_id: str,
    request: StatusUpdateRequest,
    db: Session = Depends(get_db)
):
    """Update the status of a requirement."""
    try:
        requirement = db.query(Requirement).filter(Requirement.id == requirement_id).first()
        
        if not requirement:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Requirement not found"
            )
        
        valid_statuses = [s.value for s in StatusEnum]
        if request.status not in valid_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
            )
        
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
        requirement = db.query(Requirement).filter(Requirement.id == requirement_id).first()
        
        if not requirement:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Requirement not found"
            )
        
        if request.title is not None:
            requirement.title = request.title
        if request.description is not None:
            requirement.description = request.description
        if request.category is not None:
            valid_categories = [c.value for c in CategoryEnum]
            if request.category not in valid_categories:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid category. Must be one of: {', '.join(valid_categories)}"
                )
            requirement.category = request.category
        if request.priority is not None:
            valid_priorities = [p.value for p in PriorityEnum]
            if request.priority not in valid_priorities:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid priority. Must be one of: {', '.join(valid_priorities)}"
                )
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

@router.patch("/sprints/{sprint_id}/status")
async def update_sprint_status(
    sprint_id: str,
    request: UpdateSprintStatusRequest,
    db: Session = Depends(get_db)
):
    """Update sprint status."""
    sprint = db.query(Sprint).filter(Sprint.id == sprint_id).first()
    
    if not sprint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sprint not found"
        )
    
    valid_statuses = [s.value for s in SprintStatus]
    if request.status not in valid_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
        )
    
    sprint.status = request.status
    db.commit()
    db.refresh(sprint)
    
    return {
        "message": f"Sprint status updated to {request.status}",
        "sprint": {
            "id": str(sprint.id),
            "name": sprint.name,
            "status": sprint.status.value
        }
    }

@router.patch("/sprints/backlog/{item_id}/status")
async def update_backlog_item_status(
    item_id: str,
    request: UpdateBacklogItemStatusRequest,
    db: Session = Depends(get_db)
):
    """Update backlog item status."""
    item = db.query(SprintBacklogItem).filter(SprintBacklogItem.id == item_id).first()
    
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Backlog item not found"
        )
    
    valid_statuses = [s.value for s in BacklogItemStatus]
    if request.status not in valid_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
        )
    
    item.status = request.status
    db.commit()
    db.refresh(item)
    
    return {
        "message": f"Backlog item status updated to {request.status}",
        "item": {
            "id": str(item.id),
            "story_id": str(item.story_id),
            "status": item.status.value
        }
    }

# ============================================
# DELETE ENDPOINTS
# ============================================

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
        
        story_count = db.query(UserStory).filter(UserStory.requirement_id == requirement_id).count()
        db.query(UserStory).filter(UserStory.requirement_id == requirement_id).delete()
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

# ============================================
# BULK OPERATIONS
# ============================================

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
            "updated_requirements": updated_requirements[:10]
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

# ============================================
# FEATURE 3: UML DIAGRAM GENERATION
# ============================================

@router.post("/uml/class-diagram")
async def generate_class_diagram(
    request: UMLGenerateRequest,
    db: Session = Depends(get_db)
):
    """Generate PlantUML class diagram from requirements."""
    try:
        requirements = db.query(Requirement).filter(
            Requirement.id.in_(request.requirement_ids)
        ).all()
        
        if not requirements:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No requirements found"
            )
        
        uml_service = UMLService()
        diagram = await uml_service.generate_class_diagram([
            {
                "title": req.title,
                "description": req.description,
                "category": req.category.value,
                "priority": req.priority.value,
                "acceptance_criteria": req.acceptance_criteria
            }
            for req in requirements
        ])
        
        return {
            "diagram_type": "class",
            "plantuml_code": diagram,
            "requirements_count": len(requirements)
        }
        
    except Exception as e:
        logger.error(f"Error generating class diagram: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate class diagram: {str(e)}"
        )

@router.post("/uml/sequence-diagram")
async def generate_sequence_diagram(
    request: UMLGenerateRequest,
    db: Session = Depends(get_db)
):
    """Generate PlantUML sequence diagram from requirements."""
    try:
        requirements = db.query(Requirement).filter(
            Requirement.id.in_(request.requirement_ids)
        ).all()
        
        if not requirements:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No requirements found"
            )
        
        uml_service = UMLService()
        diagram = await uml_service.generate_sequence_diagram([
            {
                "title": req.title,
                "description": req.description,
                "category": req.category.value,
                "priority": req.priority.value,
                "acceptance_criteria": req.acceptance_criteria
            }
            for req in requirements
        ])
        
        return {
            "diagram_type": "sequence",
            "plantuml_code": diagram,
            "requirements_count": len(requirements)
        }
        
    except Exception as e:
        logger.error(f"Error generating sequence diagram: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate sequence diagram: {str(e)}"
        )

@router.post("/uml/use-case-diagram")
async def generate_use_case_diagram(
    request: UMLGenerateRequest,
    db: Session = Depends(get_db)
):
    """Generate PlantUML use case diagram from requirements."""
    try:
        requirements = db.query(Requirement).filter(
            Requirement.id.in_(request.requirement_ids)
        ).all()
        
        if not requirements:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No requirements found"
            )
        
        uml_service = UMLService()
        diagram = await uml_service.generate_use_case_diagram([
            {
                "title": req.title,
                "description": req.description,
                "category": req.category.value,
                "priority": req.priority.value,
                "acceptance_criteria": req.acceptance_criteria
            }
            for req in requirements
        ])
        
        return {
            "diagram_type": "use_case",
            "plantuml_code": diagram,
            "requirements_count": len(requirements)
        }
        
    except Exception as e:
        logger.error(f"Error generating use case diagram: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate use case diagram: {str(e)}"
        )

@router.get("/uml/render")
async def render_uml_diagram(
    code: str,
    format: str = "svg",
    download: bool = False
):
    """Render PlantUML source into an actual image (SVG/PNG), for on-page display or direct download."""
    fmt = format if format in ("svg", "png") else "svg"
    try:
        image_bytes = await UMLService.render_diagram(code, fmt)
    except Exception as e:
        logger.error(f"Error rendering UML diagram: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to render diagram: {str(e)}"
        )

    media_type = "image/svg+xml" if fmt == "svg" else "image/png"
    headers = {}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="diagram.{fmt}"'

    return Response(content=image_bytes, media_type=media_type, headers=headers)

# ============================================
# FEATURE 4: SPRINT PLANNING
# ============================================

@router.post("/sprints")
async def create_sprint(
    request: CreateSprintRequest,
    db: Session = Depends(get_db)
):
    """Create a new sprint with backlog items."""
    try:
        sprint_service = SprintService()
        
        sprint = sprint_service.create_sprint(
            db=db,
            name=request.name,
            start_date=request.start_date,
            end_date=request.end_date,
            goal=request.goal
        )
        
        if request.story_ids:
            sprint_service.add_to_sprint_backlog(
                db=db,
                sprint_id=str(sprint.id),
                story_ids=request.story_ids
            )
        
        return {
            "id": str(sprint.id),
            "name": sprint.name,
            "start_date": sprint.start_date.isoformat(),
            "end_date": sprint.end_date.isoformat(),
            "goal": sprint.goal,
            "status": sprint.status.value,
            "backlog_count": len(request.story_ids)
        }
        
    except Exception as e:
        logger.error(f"Error creating sprint: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create sprint: {str(e)}"
        )

@router.get("/sprints/{sprint_id}")
async def get_sprint_details(
    sprint_id: str,
    db: Session = Depends(get_db)
):
    """Get sprint details with backlog items and burndown data."""
    sprint = db.query(Sprint).filter(Sprint.id == sprint_id).first()
    
    if not sprint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sprint not found"
        )
    
    items = []
    for item in sprint.backlog_items:
        items.append({
            "id": str(item.id),
            "story_id": str(item.story_id),
            "story_title": item.story.title if item.story else None,
            "story_points": item.story.story_points if item.story else 0,
            "priority_order": item.priority_order,
            "status": item.status.value
        })
    
    sprint_service = SprintService()
    burndown = sprint_service.generate_burndown_data(sprint, sprint.backlog_items)
    
    return {
        "id": str(sprint.id),
        "name": sprint.name,
        "start_date": sprint.start_date.isoformat(),
        "end_date": sprint.end_date.isoformat(),
        "goal": sprint.goal,
        "status": sprint.status.value,
        "backlog_items": items,
        "burndown_data": burndown
    }

# ============================================
# FEATURE 5: BACKEND API GENERATION
# ============================================

@router.post("/generate-api")
async def generate_backend_api(
    request: RequirementIDsRequest,
    db: Session = Depends(get_db)
):
    """Generate FastAPI endpoints from requirements."""
    try:
        requirements = db.query(Requirement).filter(
            Requirement.id.in_(request.requirement_ids)
        ).all()
        
        if not requirements:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No requirements found"
            )
        
        api_generator = APIGeneratorService()
        
        requirements_data = [
            {
                "title": req.title,
                "description": req.description,
                "category": req.category.value,
                "priority": req.priority.value,
                "acceptance_criteria": req.acceptance_criteria
            }
            for req in requirements
        ]
        
        api_endpoints = await api_generator.generate_api_endpoints(requirements_data)
        db_schema = await api_generator.generate_database_schema(requirements_data)
        
        return {
            "requirements_count": len(requirements),
            "api_endpoints": api_endpoints,
            "database_schema": db_schema
        }
        
    except Exception as e:
        logger.error(f"Error generating API endpoints: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate API endpoints: {str(e)}"
        )

# ============================================
# FEATURE 6: FRONTEND COMPONENT GENERATION
# ============================================

@router.post("/generate-frontend")
async def generate_frontend_components(
    request: RequirementIDsRequest,
    db: Session = Depends(get_db)
):
    """Generate React components from requirements."""
    try:
        requirements = db.query(Requirement).filter(
            Requirement.id.in_(request.requirement_ids)
        ).all()
        
        if not requirements:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No requirements found"
            )
        
        frontend_generator = FrontendGeneratorService()
        
        requirements_data = [
            {
                "title": req.title,
                "description": req.description,
                "category": req.category.value,
                "priority": req.priority.value,
                "acceptance_criteria": req.acceptance_criteria
            }
            for req in requirements
        ]
        
        components = await frontend_generator.generate_react_component(requirements_data)
        ts_types = await frontend_generator.generate_typescript_types(requirements_data)
        api_service = await frontend_generator.generate_api_service(requirements_data)
        
        return {
            "requirements_count": len(requirements),
            "components": components,
            "typescript_types": ts_types,
            "api_service": api_service
        }
        
    except Exception as e:
        logger.error(f"Error generating frontend components: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate frontend components: {str(e)}"
        )

# ============================================
# FEATURE 7: PULL REQUEST REVIEW
# ============================================

@router.post("/pr-review")
async def review_pull_request(
    request: PRReviewRequest
):
    """Review a pull request using AI."""
    try:
        pr_service = PRReviewService()
        result = await pr_service.review_pr({
            "title": request.title,
            "description": request.description,
            "changes": request.changes
        })
        return result
    except Exception as e:
        logger.error(f"Error reviewing PR: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to review PR: {str(e)}"
        )

# ============================================
# FEATURE 8: DOCUMENTATION GENERATION
# ============================================

@router.post("/docs/readme")
async def generate_readme(
    request: ReadmeRequest,
    db: Session = Depends(get_db)
):
    """Generate README.md for the project."""
    try:
        docs_service = DocsService()
        readme = await docs_service.generate_readme({
            "name": request.name,
            "description": request.description,
            "features": request.features,
            "tech_stack": request.tech_stack
        })
        return {"readme": readme}
    except Exception as e:
        logger.error(f"Error generating README: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate README: {str(e)}"
        )

# ============================================
# FEATURE 9: TEST CASE GENERATION
# ============================================

@router.post("/tests/generate")
async def generate_tests(
    request: TestGenerateRequest,
    db: Session = Depends(get_db)
):
    """Generate test cases from requirements."""
    try:
        requirements = db.query(Requirement).filter(
            Requirement.id.in_(request.requirement_ids)
        ).all()
        
        test_service = TestGeneratorService()
        test_cases = await test_service.generate_test_cases([
            {
                "title": req.title,
                "description": req.description,
                "acceptance_criteria": req.acceptance_criteria
            }
            for req in requirements
        ])
        
        return {
            "requirements_count": len(requirements),
            "test_cases": test_cases
        }
    except Exception as e:
        logger.error(f"Error generating tests: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate tests: {str(e)}"
        )

# ============================================
# FEATURE 10: PROJECT PROGRESS TRACKING
# ============================================

@router.get("/tracking/overview")
async def get_project_overview(
    db: Session = Depends(get_db)
):
    """Get overall project progress."""
    try:
        tracking = TrackingService()
        return tracking.get_project_overview(db)
    except Exception as e:
        logger.error(f"Error getting project overview: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get overview: {str(e)}"
        )

@router.get("/tracking/velocity")
async def get_sprint_velocity(
    db: Session = Depends(get_db)
):
    """Get sprint velocity data."""
    try:
        tracking = TrackingService()
        return tracking.get_sprint_velocity(db)
    except Exception as e:
        logger.error(f"Error getting velocity: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get velocity: {str(e)}"
        )

# ============================================
# FEATURE 11: RAG CHATBOT
# ============================================

@router.post("/chat")
async def chat_with_project(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """Chat with the project knowledge base."""
    try:
        rag_service = RAGService()
        
        # Add project data to context
        requirements = db.query(Requirement).all()
        stories = db.query(UserStory).all()
        sprints = db.query(Sprint).all()
        
        context_data = {
            "requirements": [
                {"title": r.title, "description": r.description}
                for r in requirements[:10]
            ],
            "stories": [
                {"title": s.title, "description": s.description}
                for s in stories[:10]
            ],
            "sprints": [
                {"name": s.name, "goal": s.goal}
                for s in sprints[:5]
            ]
        }
        
        if request.context:
            try:
                context_data.update(json.loads(request.context))
            except:
                pass
        
        await rag_service.add_to_context(context_data)
        answer = await rag_service.ask_question(request.question, json.dumps(context_data))
        
        return {
            "question": request.question,
            "answer": answer
        }
    except Exception as e:
        logger.error(f"Error in chat: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process chat: {str(e)}"
        )

# ============================================
# FEATURE 12: GITHUB & SLACK INTEGRATION
# ============================================

@router.post("/integrations/slack")
async def send_slack_notification(
    request: SlackRequest
):
    """Send a Slack notification."""
    try:
        integration = IntegrationService()
        result = await integration.notify_slack(request.message, request.channel)
        return {"success": result}
    except Exception as e:
        logger.error(f"Error sending Slack notification: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send Slack notification: {str(e)}"
        )

@router.post("/integrations/github/pr-comment")
async def add_pr_comment(
    request: PRCommentRequest
):
    """Add a comment to a GitHub PR."""
    try:
        integration = IntegrationService()
        result = await integration.create_github_pr_comment(
            request.repo,
            request.pr_number,
            request.comment
        )
        return {"success": result}
    except Exception as e:
        logger.error(f"Error adding PR comment: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add PR comment: {str(e)}"
        )