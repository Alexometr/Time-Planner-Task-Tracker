from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime, date

class Notification(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    task_id: int = Field(foreign_key="task.id")
    message: str
    notify_at: datetime
    repeat_interval: str = Field(default="NONE")  # NONE, HOURLY, DAILY, WEEKLY
    is_read: bool = Field(default=False)
    status: str = Field(default="PENDING")

class DailyStats(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    stat_date: date
    tasks_planned: int
    tasks_completed: int
