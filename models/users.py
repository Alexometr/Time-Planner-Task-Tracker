from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime, time


class User(BaseModel):
    id: int
    email: EmailStr
    password_hash: str
    created_at: datetime = datetime.now()


class UserSignIn(BaseModel):
    email: EmailStr
    password_hash: str


class UserSettings(BaseModel):
    user_id: int
    name: str
    start_time: time = time(9, 0)
    default_reminder_min: int = 15
