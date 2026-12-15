from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from database.connection import conn
from models import users, tasks, schedule, notifications
from routes.users import user_router
from routes.tasks import task_router
from routes.schedule import schedule_router
from routes.notifications import notification_router
from routes.api import api_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    conn()
    yield

app = FastAPI(title="Time Planner & Task Tracker API", lifespan=lifespan)


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/tasks")

# HTML-интерфейс (работает в браузере, но не мешает в Swagger)
app.include_router(user_router, prefix="/user", include_in_schema=False)
app.include_router(task_router, prefix="/tasks", include_in_schema=False)
app.include_router(schedule_router, prefix="/schedule", include_in_schema=False)
app.include_router(notification_router, prefix="/notifications", include_in_schema=False)

# Чистый JSON API для Swagger UI (/docs)
app.include_router(api_router, prefix="/api")
