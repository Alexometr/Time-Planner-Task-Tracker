from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime, date, time, timezone

class Category(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    title: str
    color_hex: str = Field(default="#007bff")

class Task(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    category_id: Optional[int] = Field(default=None, foreign_key="category.id")
    category: str = Field(default="Личное")
    title: str
    description: Optional[str] = None
    priority: str = Field(default="MEDIUM")
    due_date: Optional[date] = None  # Дата выполнения
    due_time: Optional[time] = None  # Опциональное время выполнения
    is_completed: bool = Field(default=False)
    completed_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
