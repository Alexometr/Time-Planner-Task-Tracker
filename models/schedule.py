from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ScheduleSlot(BaseModel):
    id: int
    user_id: int
    task_id: int
    start_time: datetime
    end_time: datetime
    is_recurring: bool = False
    recurrence_rule: Optional[str] = None
