from fastapi import FastAPI
from routes.users import user_router
from routes.tasks import task_router
from routes.schedule import schedule_router
from routes.notifications import notification_router

app = FastAPI(title="Time Planner & Task Tracker API")

app.include_router(user_router, prefix="/user")
app.include_router(task_router, prefix="/tasks")
app.include_router(schedule_router, prefix="/schedule")
app.include_router(notification_router, prefix="/notifications")


@app.get("/")
async def welcome() -> dict:
    return {"message": "Веб-сервис планирования личного времени запущен"}
