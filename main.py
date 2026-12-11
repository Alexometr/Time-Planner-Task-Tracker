from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from database.connection import conn
from routes.users import user_router
from routes.tasks import task_router
from routes.schedule import schedule_router
from routes.notifications import notification_router
from models import users, tasks, schedule, notifications

@asynccontextmanager
async def lifespan(app: FastAPI):
    conn()
    yield

app = FastAPI(lifespan=lifespan)

@app.get("/")
async def root():
    return RedirectResponse(url="/tasks")

app.include_router(user_router, prefix="/user")
app.include_router(task_router, prefix="/tasks")
app.include_router(schedule_router, prefix="/schedule")
app.include_router(notification_router, prefix="/notifications")
