from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime


class ScheduleSlot(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    task_id: int = Field(foreign_key="task.id")
    start_time: datetime
    end_time: datetime
    is_recurring: bool = Field(default=False)
    recurrence_rule: Optional[str] = None
