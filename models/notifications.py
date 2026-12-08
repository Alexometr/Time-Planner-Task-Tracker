from pydantic import BaseModel
from datetime import datetime, date


class Notification(BaseModel):
    id: int
    user_id: int
    task_id: int
    message: str
    notify_at: datetime
    is_read: bool = False
    status: str = "PENDING"  # PENDING, DELIVERED


class DailyStats(BaseModel):
    id: int
    user_id: int
    stat_date: date
    tasks_planned: int
    tasks_completed: int
