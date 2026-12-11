import calendar
from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select
from typing import Optional
from datetime import date, time, timedelta
from database.connection import get_session
from models.tasks import Task
from routes.users import current_session

schedule_router = APIRouter(tags=["Schedule & Calendar"])
templates = Jinja2Templates(directory="templates")

MONTH_NAMES_RU = [
    "", "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
]

@schedule_router.get("/")
async def schedule_calendar_page(
    request: Request,
    year: Optional[int] = None,
    month: Optional[int] = None,
    session: Session = Depends(get_session)
):
    user = current_session.get("user")
    if not user:
        return RedirectResponse(url="/user", status_code=status.HTTP_303_SEE_OTHER)

    selected_date = current_session.get("selected_date") or date.today()
    cal_year = year if year else selected_date.year
    cal_month = month if month else selected_date.month

    prev_month = cal_month - 1 if cal_month > 1 else 12
    prev_year = cal_year if cal_month > 1 else cal_year - 1
    next_month = cal_month + 1 if cal_month < 12 else 1
    next_year = cal_year if cal_month < 12 else cal_year + 1

    all_tasks = session.exec(select(Task).where(Task.user_id == user.id)).all()

    counts_by_date = {}
    for t in all_tasks:
        if t.due_date:
            d_str = t.due_date.isoformat()
            counts_by_date[d_str] = counts_by_date.get(d_str, 0) + 1

    cal = calendar.Calendar(firstweekday=0)
    month_weeks = []
    for week in cal.monthdatescalendar(cal_year, cal_month):
        week_cells = []
        for d in week:
            d_iso = d.isoformat()
            week_cells.append({
                "iso": d_iso,
                "day_num": d.day,
                "in_month": (d.month == cal_month),
                "is_selected": (d == selected_date),
                "is_today": (d == date.today()),
                "task_count": counts_by_date.get(d_iso, 0)
            })
        month_weeks.append(week_cells)

    return templates.TemplateResponse(
        request=request,
        name="schedule.html",
        context={
            "current_user": user,
            "selected_date": selected_date,
            "cal_year": cal_year,
            "cal_month": cal_month,
            "month_name": MONTH_NAMES_RU[cal_month],
            "prev_year": prev_year,
            "prev_month": prev_month,
            "next_year": next_year,
            "next_month": next_month,
            "month_weeks": month_weeks,
            "today": date.today().isoformat()
        }
    )

@schedule_router.get("/day/{day_iso}")
async def schedule_day_page(day_iso: str, request: Request, session: Session = Depends(get_session)):
    user = current_session.get("user")
    if not user:
        return RedirectResponse(url="/user", status_code=status.HTTP_303_SEE_OTHER)

    try:
        selected_date = date.fromisoformat(day_iso)
    except ValueError:
        selected_date = date.today()

    current_session["selected_date"] = selected_date

    all_tasks = session.exec(select(Task).where(Task.user_id == user.id)).all()
    day_tasks = [t for t in all_tasks if t.due_date == selected_date]
    day_tasks.sort(key=lambda t: t.due_time or time.max)

    unscheduled_tasks = [t for t in all_tasks if t.due_date is None and not t.is_completed]

    return templates.TemplateResponse(
        request=request,
        name="schedule_day.html",
        context={
            "current_user": user,
            "selected_date": selected_date,
            "selected_iso": selected_date.isoformat(),
            "day_tasks": day_tasks,
            "unscheduled_tasks": unscheduled_tasks,
            "today": date.today().isoformat(),
            "tomorrow_iso": (selected_date + timedelta(days=1)).isoformat(),
            "next_week_iso": (selected_date + timedelta(days=7)).isoformat()
        }
    )

@schedule_router.post("/quick-add")
async def quick_add_task_to_day(
    title: str = Form(...),
    category: str = Form("Личное"),
    target_date: str = Form(...),
    due_time: Optional[str] = Form(None),
    session: Session = Depends(get_session)
):
    user = current_session.get("user")
    if not user:
        return RedirectResponse(url="/user", status_code=status.HTTP_303_SEE_OTHER)

    parsed_date = date.fromisoformat(target_date)
    parsed_time = time.fromisoformat(due_time) if due_time else None

    new_task = Task(
        user_id=user.id,
        title=title,
        category=category,
        priority="MEDIUM",
        due_date=parsed_date,
        due_time=parsed_time
    )
    session.add(new_task)
    session.commit()
    return RedirectResponse(url=f"/schedule/day/{target_date}", status_code=status.HTTP_303_SEE_OTHER)

@schedule_router.post("/assign")
async def assign_task_to_day(
    task_id: int = Form(...),
    target_date: str = Form(...),
    due_time: Optional[str] = Form(None),
    session: Session = Depends(get_session)
):
    user = current_session.get("user")
    if not user:
        return RedirectResponse(url="/user", status_code=status.HTTP_303_SEE_OTHER)

    parsed_date = date.fromisoformat(target_date)
    parsed_time = time.fromisoformat(due_time) if due_time else None

    task = session.get(Task, task_id)
    if task and task.user_id == user.id:
        task.due_date = parsed_date
        task.due_time = parsed_time
        session.add(task)
        session.commit()

    return RedirectResponse(url=f"/schedule/day/{target_date}", status_code=status.HTTP_303_SEE_OTHER)

@schedule_router.post("/copy-day")
async def copy_or_move_day_tasks(
    source_date: str = Form(...),
    target_date: Optional[str] = Form(None),
    action_type: str = Form("copy"),  # "copy", "move" или "copy_week"
    session: Session = Depends(get_session)
):
    user = current_session.get("user")
    if not user:
        return RedirectResponse(url="/user", status_code=status.HTTP_303_SEE_OTHER)

    src = date.fromisoformat(source_date)
    tasks_to_process = session.exec(
        select(Task).where(Task.user_id == user.id, Task.due_date == src)
    ).all()

    # Вариант 1: Скопировать задачи на всю следующую неделю (7 дней подряд: +1 ... +7)
    if action_type == "copy_week":
        for offset in range(1, 8):
            day_dst = src + timedelta(days=offset)
            for t in tasks_to_process:
                copied = Task(
                    user_id=user.id,
                    category_id=t.category_id,
                    category=t.category,
                    title=t.title,
                    description=t.description,
                    priority=t.priority,
                    due_date=day_dst,
                    due_time=t.due_time,
                    is_completed=False
                )
                session.add(copied)
        session.commit()
        return RedirectResponse(url=f"/schedule?year={src.year}&month={src.month}", status_code=status.HTTP_303_SEE_OTHER)

    # Вариант 2: Скопировать или перенести на один конкретный день
    dst = date.fromisoformat(target_date) if target_date else src
    if src != dst:
        for t in tasks_to_process:
            if action_type == "move":
                t.due_date = dst
                session.add(t)
            else:
                copied = Task(
                    user_id=user.id,
                    category_id=t.category_id,
                    category=t.category,
                    title=t.title,
                    description=t.description,
                    priority=t.priority,
                    due_date=dst,
                    due_time=t.due_time,
                    is_completed=False
                )
                session.add(copied)
        session.commit()

    current_session["selected_date"] = dst
    return RedirectResponse(url=f"/schedule/day/{dst.isoformat()}", status_code=status.HTTP_303_SEE_OTHER)

