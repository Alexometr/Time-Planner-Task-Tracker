from fastapi import APIRouter
from typing import List
from models.notifications import Notification, DailyStats

notification_router = APIRouter(tags=["Notification & Analytics"])

notifications_db: List[Notification] = []
stats_db: List[DailyStats] = []


@notification_router.post("/remind")
async def create_notification(notification: Notification) -> dict:
    notifications_db.append(notification)
    return {"message": "Напоминание запланировано"}


@notification_router.get("/", response_model=List[Notification])
async def get_notifications() -> List[Notification]:
    return notifications_db


@notification_router.get("/stats", response_model=List[DailyStats])
async def get_daily_stats() -> List[DailyStats]:
    return stats_db
