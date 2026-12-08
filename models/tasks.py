from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class Category(BaseModel):
    id: int
    user_id: int
    title: str
    color_hex: str = "#007bff"


class Task(BaseModel):
    id: int
    user_id: int
    category_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    priority: str = "MEDIUM"  # LOW, MEDIUM, HIGH
    is_completed: bool = False
    completed_at: Optional[datetime] = None
    created_at: datetime = datetime.now()


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    is_completed: Optional[bool] = None
