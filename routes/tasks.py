from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select
from typing import Optional
from datetime import datetime, date, time, timezone
from database.connection import get_session
from models.tasks import Task
from routes.users import current_session

task_router = APIRouter(tags=["Task Management"])
templates = Jinja2Templates(directory="templates")

MAX_DATE = date(2099, 12, 31)


def validate_due_datetime(parsed_date: Optional[date], parsed_time: Optional[time]) -> Optional[str]:
    now = datetime.now()
    today = now.date()

    if parsed_date:
        if parsed_date > MAX_DATE:
            return "Ошибка: дата выполнения не может быть позже 31.12.2099!"
        if parsed_date < today:
            return "Ошибка: дата выполнения не может быть в прошлом!"
        if parsed_date == today and parsed_time:
            if datetime.combine(parsed_date, parsed_time) < now:
                return "Ошибка: выбранное время сегодня уже прошло!"
    elif parsed_time:
        if datetime.combine(today, parsed_time) < now:
            return "Ошибка: выбранное время сегодня уже прошло!"

    return None


@task_router.get("/")
async def tasks_page(request: Request, session: Session = Depends(get_session)):
    user = current_session.get("user")
    if not user:
        return RedirectResponse(url="/user", status_code=status.HTTP_303_SEE_OTHER)

    tasks = session.exec(select(Task).where(Task.user_id == user.id)).all()
    return templates.TemplateResponse(request=request, name="tasks.html",
                                      context={"tasks": tasks, "current_user": user})


@task_router.get("/new")
async def new_task_page(request: Request, day: Optional[str] = None):
    user = current_session.get("user")
    if not user:
        return RedirectResponse(url="/user", status_code=status.HTTP_303_SEE_OTHER)

    draft_task = None
    if day:
        try:
            draft_task = Task(user_id=user.id, title="", due_date=date.fromisoformat(day))
        except ValueError:
            draft_task = None

    return templates.TemplateResponse(
        request=request,
        name="task_form.html",
        context={
            "task": draft_task,
            "is_new": True,
            "current_user": user,
            "today": date.today().isoformat()
        }
    )


@task_router.post("/add")
async def add_task(
        request: Request,
        title: str = Form(...),
        description: Optional[str] = Form(None),
        priority: str = Form("MEDIUM"),
        category: str = Form("Личное"),
        due_date: Optional[str] = Form(None),
        due_time: Optional[str] = Form(None),
        session: Session = Depends(get_session)
):
    user = current_session.get("user")
    if not user:
        return RedirectResponse(url="/user", status_code=status.HTTP_303_SEE_OTHER)

    parsed_due_date = date.fromisoformat(due_date) if due_date else None
    parsed_due_time = time.fromisoformat(due_time) if due_time else None

    error = validate_due_datetime(parsed_due_date, parsed_due_time)
    if error:
        draft_task = Task(
            user_id=user.id,
            title=title,
            description=description,
            priority=priority,
            category=category,
            due_date=parsed_due_date,
            due_time=parsed_due_time
        )
        return templates.TemplateResponse(
            request=request,
            name="task_form.html",
            context={"task": draft_task, "is_new": True, "error": error, "current_user": user,
                     "today": date.today().isoformat()}
        )

    new_task = Task(
        user_id=user.id,
        title=title,
        description=description,
        priority=priority,
        category=category,
        due_date=parsed_due_date,
        due_time=parsed_due_time
    )
    session.add(new_task)
    session.commit()
    return RedirectResponse(url="/tasks", status_code=status.HTTP_303_SEE_OTHER)


@task_router.get("/{task_id}")
async def task_detail_page(task_id: int, request: Request, session: Session = Depends(get_session)):
    user = current_session.get("user")
    if not user:
        return RedirectResponse(url="/user", status_code=status.HTTP_303_SEE_OTHER)

    task = session.get(Task, task_id)
    if not task or task.user_id != user.id:
        return RedirectResponse(url="/tasks", status_code=status.HTTP_303_SEE_OTHER)

    return templates.TemplateResponse(
        request=request,
        name="task_form.html",
        context={"task": task, "current_user": user, "today": date.today().isoformat()}
    )


@task_router.post("/edit/{task_id}")
async def edit_task(
        task_id: int,
        request: Request,
        title: str = Form(...),
        description: Optional[str] = Form(None),
        priority: str = Form("MEDIUM"),
        category: str = Form("Личное"),
        due_date: Optional[str] = Form(None),
        due_time: Optional[str] = Form(None),
        session: Session = Depends(get_session)
):
    user = current_session.get("user")
    if not user:
        return RedirectResponse(url="/user", status_code=status.HTTP_303_SEE_OTHER)

    task = session.get(Task, task_id)
    if not task or task.user_id != user.id:
        return RedirectResponse(url="/tasks", status_code=status.HTTP_303_SEE_OTHER)

    parsed_due_date = date.fromisoformat(due_date) if due_date else None
    parsed_due_time = time.fromisoformat(due_time) if due_time else None

    error = validate_due_datetime(parsed_due_date, parsed_due_time)
    if error:
        task.title = title
        task.description = description
        task.priority = priority
        task.category = category
        task.due_date = parsed_due_date
        task.due_time = parsed_due_time
        return templates.TemplateResponse(
            request=request,
            name="task_form.html",
            context={"task": task, "error": error, "current_user": user, "today": date.today().isoformat()}
        )

    task.title = title
    task.description = description
    task.priority = priority
    task.category = category
    task.due_date = parsed_due_date
    task.due_time = parsed_due_time
    session.add(task)
    session.commit()
    return RedirectResponse(url="/tasks", status_code=status.HTTP_303_SEE_OTHER)


@task_router.post("/toggle/{task_id}")
async def toggle_task(task_id: int, session: Session = Depends(get_session)):
    user = current_session.get("user")
    if not user:
        return RedirectResponse(url="/user", status_code=status.HTTP_303_SEE_OTHER)

    task = session.get(Task, task_id)
    if task and task.user_id == user.id:
        task.is_completed = not task.is_completed
        task.completed_at = datetime.now(timezone.utc) if task.is_completed else None
        session.add(task)
        session.commit()
    return RedirectResponse(url="/tasks", status_code=status.HTTP_303_SEE_OTHER)


@task_router.post("/delete/{task_id}")
async def delete_task(task_id: int, session: Session = Depends(get_session)):
    user = current_session.get("user")
    if not user:
        return RedirectResponse(url="/user", status_code=status.HTTP_303_SEE_OTHER)

    task = session.get(Task, task_id)
    if task and task.user_id == user.id:
        session.delete(task)
        session.commit()
    return RedirectResponse(url="/tasks", status_code=status.HTTP_303_SEE_OTHER)
