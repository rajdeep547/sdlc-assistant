"""
Sprint planning database models.
"""

from sqlalchemy import Column, String, DateTime, Integer, ForeignKey, Enum, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import uuid
import enum

class SprintStatus(str, enum.Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class BacklogItemStatus(str, enum.Enum):
    BACKLOG = "backlog"
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    REVIEW = "review"
    IMPLEMENTED = "implemented"

class Sprint(Base):
    __tablename__ = "sprints"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True), nullable=False)
    goal = Column(Text, nullable=True)
    status = Column(Enum(SprintStatus), default=SprintStatus.PLANNED)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    backlog_items = relationship("SprintBacklogItem", back_populates="sprint", cascade="all, delete-orphan")

class SprintBacklogItem(Base):
    __tablename__ = "sprint_backlog_items"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sprint_id = Column(UUID(as_uuid=True), ForeignKey("sprints.id"))
    story_id = Column(UUID(as_uuid=True), ForeignKey("user_stories.id"))
    priority_order = Column(Integer, default=0)
    status = Column(Enum(BacklogItemStatus), default=BacklogItemStatus.BACKLOG)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    sprint = relationship("Sprint", back_populates="backlog_items")
    story = relationship("UserStory", backref="sprint_items")