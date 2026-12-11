from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select
from datetime import datetime, date, timedelta
from database.connection import get_session
from models.notifications import Notification
from models.tasks import Task
from routes.users import current_session

notification_router = APIRouter(tags=["Notification & Analytics"])
templates = Jinja2Templates(directory="templates")

@notification_router.get("/")
async def notifications_page(request: Request, session: Session = Depends(get_session)):
    user = current_session.get("user")
    if not user:
        return RedirectResponse(url="/user", status_code=status.HTTP_303_SEE_OTHER)

    tasks = session.exec(select(Task).where(Task.user_id == user.id)).all()
    notifications = session.exec(select(Notification).where(Notification.user_id == user.id)).all()

    planned = len(tasks)
    completed = sum(1 for t in tasks if t.is_completed)

    today = date.today()
    tomorrow = today + timedelta(days=1)
    upcoming_tasks = [
        t for t in tasks
        if not t.is_completed and t.due_date and t.due_date <= tomorrow
    ]
    upcoming_tasks.sort(key=lambda t: t.due_date)

    return templates.TemplateResponse(
        request=request,
        name="notifications.html",
        context={
            "planned": planned,
            "completed": completed,
            "tasks": tasks,
            "upcoming_tasks": upcoming_tasks,
            "notifications": notifications,
            "today": today,
            "current_user": user
        }
    )

@notification_router.post("/add")
async def add_notification(
    task_id: int = Form(...),
    message: str = Form(...),
    notify_at: str = Form(...),
    repeat_interval: str = Form("NONE"),
    session: Session = Depends(get_session)
):
    user = current_session.get("user")
    if not user:
        return RedirectResponse(url="/user", status_code=status.HTTP_303_SEE_OTHER)

    # Добавляем локальный часовой пояс (.astimezone()), чтобы SQLModel не ругался
    parsed_notify_at = datetime.fromisoformat(notify_at).astimezone()
    now = datetime.now().astimezone()

    new_notif = Notification(
        user_id=user.id,
        task_id=task_id,
        message=message,
        notify_at=parsed_notify_at,
        repeat_interval=repeat_interval,
        status="SENT" if parsed_notify_at <= now else "PENDING"
    )
    session.add(new_notif)
    session.commit()
    return RedirectResponse(url="/notifications", status_code=status.HTTP_303_SEE_OTHER)

@notification_router.get("/check")
async def check_due_notifications(session: Session = Depends(get_session)):
    user = current_session.get("user")
    if not user:
        return {"notifications": []}

    now = datetime.now().astimezone()
    due_list = session.exec(
        select(Notification).where(
            Notification.user_id == user.id,
            Notification.is_read == False,
            Notification.notify_at <= now
        )
    ).all()

    result = []
    for n in due_list:
        task = session.get(Task, n.task_id)
        if task:
            date_label = f" ({task.due_date.strftime('%d.%m.%Y')})" if task.due_date else ""
            title_with_date = f"{task.title}{date_label}"
        else:
            title_with_date = "Задача"

        result.append({
            "id": n.id,
            "message": n.message,
            "task_title": title_with_date,
            "repeat_interval": n.repeat_interval
        })
    return {"notifications": result}

@notification_router.post("/ack/{notif_id}")
async def acknowledge_notification(notif_id: int, session: Session = Depends(get_session)):
    user = current_session.get("user")
    if not user:
        return {"ok": False}

    notif = session.get(Notification, notif_id)
    if notif and notif.user_id == user.id:
        now = datetime.now().astimezone()
        notif_time = notif.notify_at if notif.notify_at.tzinfo else notif.notify_at.astimezone()

        if notif.repeat_interval == "HOURLY":
            while notif_time <= now:
                notif_time += timedelta(hours=1)
            notif.notify_at = notif_time
        elif notif.repeat_interval == "DAILY":
            while notif_time <= now:
                notif_time += timedelta(days=1)
            notif.notify_at = notif_time
        elif notif.repeat_interval == "WEEKLY":
            while notif_time <= now:
                notif_time += timedelta(weeks=1)
            notif.notify_at = notif_time
        else:
            notif.is_read = True
            notif.status = "SENT"

        session.add(notif)
        session.commit()
    return {"ok": True}

@notification_router.post("/read/{notif_id}")
async def mark_notification_read(notif_id: int, session: Session = Depends(get_session)):
    user = current_session.get("user")
    if not user:
        return RedirectResponse(url="/user", status_code=status.HTTP_303_SEE_OTHER)

    notif = session.get(Notification, notif_id)
    if notif and notif.user_id == user.id:
        notif.is_read = True
        session.add(notif)
        session.commit()
    return RedirectResponse(url="/notifications", status_code=status.HTTP_303_SEE_OTHER)

@notification_router.post("/delete/{notif_id}")
async def delete_notification(notif_id: int, session: Session = Depends(get_session)):
    user = current_session.get("user")
    if not user:
        return RedirectResponse(url="/user", status_code=status.HTTP_303_SEE_OTHER)

    notif = session.get(Notification, notif_id)
    if notif and notif.user_id == user.id:
        session.delete(notif)
        session.commit()
    return RedirectResponse(url="/notifications", status_code=status.HTTP_303_SEE_OTHER)
