from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from typing import List, Optional
from datetime import datetime, date, time, timedelta, timezone
from pydantic import BaseModel, Field
from database.connection import get_session
from models.users import User, UserSettings
from models.tasks import Task, Category
from models.schedule import ScheduleSlot
from models.notifications import Notification, DailyStats

api_router = APIRouter()

# --- Схемы запросов для Swagger ---
class UserCreateSchema(BaseModel):
    email: str = "user@example.com"
    password_hash: str = "123456"

class UserSettingsSchema(BaseModel):
    user_id: int = 1
    name: str = "Иван"
    start_time: str = "09:00"
    default_reminder_min: int = 15

class CategoryCreateSchema(BaseModel):
    user_id: int = 1
    title: str = "Учёба"
    color_hex: str = "#007bff"

class TaskCreateSchema(BaseModel):
    user_id: int = 1
    category: str = "Личное"
    title: str = "Новая задача"
    description: Optional[str] = "Описание задачи"
    priority: str = "MEDIUM"
    due_date: Optional[str] = Field(
        default_factory=lambda: date.today().strftime("%d.%m.%Y"),
        examples=[date.today().strftime("%d.%m.%Y")]
    )
    due_time: Optional[str] = Field(default="14:00", examples=["14:00"])

class ScheduleSlotSchema(BaseModel):
    user_id: int = 1
    task_id: int = 1
    start_time: datetime
    end_time: datetime

class CopyWeekSchema(BaseModel):
    user_id: int = 1
    source_date: str = Field(
        default_factory=lambda: date.today().strftime("%d.%m.%Y"),
        examples=[date.today().strftime("%d.%m.%Y")]
    )

class NotificationSchema(BaseModel):
    user_id: int = 1
    task_id: int = 1
    message: str = "Напоминание о задаче"
    notify_at: datetime
    repeat_interval: str = "NONE"


# --- Users & Settings ---
@api_router.post("/user/signup", status_code=status.HTTP_201_CREATED, tags=["Users & Settings"])
async def sign_user_up(data: UserCreateSchema, session: Session = Depends(get_session)) -> dict:
    existing = session.exec(select(User).where(User.email == data.email)).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Пользователь с таким email уже существует")
    new_user = User(email=data.email, password_hash=data.password_hash)
    session.add(new_user)
    session.commit()
    session.refresh(new_user)
    return {"message": "Пользователь успешно зарегистрирован", "id": new_user.id}

@api_router.post("/user/signin", tags=["Users & Settings"])
async def sign_user_in(data: UserCreateSchema, session: Session = Depends(get_session)) -> dict:
    user = session.exec(select(User).where(User.email == data.email, User.password_hash == data.password_hash)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверные учетные данные")
    return {"message": "Авторизация прошла успешно", "user_id": user.id}

@api_router.post("/user/settings", tags=["Users & Settings"])
async def set_user_settings(data: UserSettingsSchema, session: Session = Depends(get_session)) -> dict:
    try:
        parsed_start = time.fromisoformat(data.start_time)
    except ValueError:
        parsed_start = time(9, 0)
    settings = UserSettings(
        user_id=data.user_id,
        name=data.name,
        start_time=parsed_start,
        default_reminder_min=data.default_reminder_min
    )
    session.merge(settings)
    session.commit()
    return {"message": "Настройки профиля сохранены"}


# --- Task Management ---
@api_router.post("/tasks/categories", status_code=status.HTTP_201_CREATED, tags=["Task Management"])
async def create_category(data: CategoryCreateSchema, session: Session = Depends(get_session)) -> dict:
    category = Category(user_id=data.user_id, title=data.title, color_hex=data.color_hex)
    session.add(category)
    session.commit()
    session.refresh(category)
    return {"message": "Категория создана", "id": category.id}

@api_router.post("/tasks/new", status_code=status.HTTP_201_CREATED, tags=["Task Management"])
async def create_task(data: TaskCreateSchema, session: Session = Depends(get_session)) -> dict:
    parsed_date = None
    parsed_time = None

    if data.due_date and data.due_date != "string":
        for fmt in ("%d.%m.%Y", "%Y-%m-%d"):
            try:
                parsed_date = datetime.strptime(data.due_date, fmt).date()
                break
            except ValueError:
                continue
        if not parsed_date:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Формат даты должен быть ДД.ММ.ГГГГ")

    if data.due_time and data.due_time != "string":
        try:
            parsed_time = time.fromisoformat(data.due_time)
        except ValueError:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Формат времени должен быть ЧЧ:ММ")

    task = Task(
        user_id=data.user_id,
        category=data.category,
        title=data.title,
        description=data.description,
        priority=data.priority,
        due_date=parsed_date,
        due_time=parsed_time
    )
    session.add(task)
    session.commit()
    session.refresh(task)
    return {"message": "Задача успешно создана", "id": task.id}

@api_router.get("/tasks/", response_model=List[Task], tags=["Task Management"])
async def get_all_tasks(session: Session = Depends(get_session)) -> List[Task]:
    return session.exec(select(Task)).all()

@api_router.put("/tasks/complete/{task_id}", tags=["Task Management"])
async def complete_task(task_id: int, session: Session = Depends(get_session)) -> dict:
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Задача не найдена")
    task.is_completed = True
    task.completed_at = datetime.now(timezone.utc)
    session.add(task)
    session.commit()
    return {"message": "Задача отмечена выполненной"}

@api_router.delete("/tasks/delete/{task_id}", tags=["Task Management"])
async def delete_task(task_id: int, session: Session = Depends(get_session)) -> dict:
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Задача не найдена")
    session.delete(task)
    session.commit()
    return {"message": "Задача удалена"}
# --- Schedule & Calendar ---
@api_router.post("/schedule/slot", status_code=status.HTTP_201_CREATED, tags=["Schedule & Calendar"])
async def add_schedule_slot(data: ScheduleSlotSchema, session: Session = Depends(get_session)) -> dict:
    task = session.get(Task, data.task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Задача не найдена")

    slots = session.exec(select(ScheduleSlot).where(ScheduleSlot.user_id == data.user_id)).all()
    for slot in slots:
        if data.start_time < slot.end_time and data.end_time > slot.start_time:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Выбранное время пересекается с другой задачей в расписании")

    target_date = data.start_time.date()
    target_time = data.start_time.time().replace(microsecond=0)

    if task.due_date is not None and task.due_date != target_date:
        duplicated_task = Task(
            user_id=task.user_id,
            category_id=task.category_id,
            category=task.category,
            title=task.title,
            description=task.description,
            priority=task.priority,
            due_date=target_date,
            due_time=target_time,
            is_completed=False
        )
        session.add(duplicated_task)
        session.commit()
        session.refresh(duplicated_task)
        assigned_task_id = duplicated_task.id
    else:
        task.due_date = target_date
        task.due_time = target_time
        session.add(task)
        assigned_task_id = task.id

    new_slot = ScheduleSlot(
        user_id=data.user_id,
        task_id=assigned_task_id,
        start_time=data.start_time,
        end_time=data.end_time
    )
    session.add(new_slot)
    session.commit()
    session.refresh(new_slot)
    return {"message": "Задача добавлена (продублирована) в расписание", "slot_id": new_slot.id, "task_id": assigned_task_id}

@api_router.delete("/schedule/unassign/{task_id}", tags=["Schedule & Calendar"])
async def unassign_task_from_day(task_id: int, session: Session = Depends(get_session)) -> dict:
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Задача не найдена")

    task.due_date = None
    task.due_time = None
    session.add(task)

    slots = session.exec(select(ScheduleSlot).where(ScheduleSlot.task_id == task_id)).all()
    for s in slots:
        session.delete(s)

    session.commit()
    return {"message": "Задача убрана с дня в расписании"}

@api_router.post("/schedule/copy-week", status_code=status.HTTP_201_CREATED, tags=["Schedule & Calendar"])
async def copy_day_to_week(data: CopyWeekSchema, session: Session = Depends(get_session)) -> dict:
    src_date = None
    for fmt in ("%d.%m.%Y", "%Y-%m-%d"):
        try:
            src_date = datetime.strptime(data.source_date, fmt).date()
            break
        except ValueError:
            continue
    if not src_date:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Формат даты должен быть ДД.ММ.ГГГГ")

    tasks_to_copy = session.exec(
        select(Task).where(Task.user_id == data.user_id, Task.due_date == src_date)
    ).all()

    if not tasks_to_copy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="На указанную дату нет задач для копирования")

    created_count = 0
    for offset in range(1, 8):
        day_dst = src_date + timedelta(days=offset)
        for t in tasks_to_copy:
            copied = Task(
                user_id=t.user_id,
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
            created_count += 1

    session.commit()
    return {"message": f"Задачи скопированы на всю неделю (создано копий: {created_count})"}

@api_router.get("/schedule/", response_model=List[Task], tags=["Schedule & Calendar"])
async def get_schedule(session: Session = Depends(get_session)) -> List[Task]:
    return session.exec(select(Task).where(Task.due_date != None)).all()


# --- Notification & Analytics ---
@api_router.post("/notifications/remind", status_code=status.HTTP_201_CREATED, tags=["Notification & Analytics"])
async def create_notification(data: NotificationSchema, session: Session = Depends(get_session)) -> dict:
    notification = Notification(
        user_id=data.user_id,
        task_id=data.task_id,
        message=data.message,
        notify_at=data.notify_at,
        repeat_interval=data.repeat_interval
    )
    session.add(notification)
    session.commit()
    session.refresh(notification)
    return {"message": "Напоминание запланировано", "id": notification.id}

@api_router.get("/notifications/", response_model=List[Notification], tags=["Notification & Analytics"])
async def get_notifications(session: Session = Depends(get_session)) -> List[Notification]:
    return session.exec(select(Notification)).all()

@api_router.get("/notifications/stats", response_model=List[DailyStats], tags=["Notification & Analytics"])
async def get_daily_stats(session: Session = Depends(get_session)) -> List[DailyStats]:
    tasks = session.exec(select(Task)).all()
    planned = len(tasks)
    completed = sum(1 for task in tasks if task.is_completed)
    return [DailyStats(id=1, user_id=1, stat_date=date.today(), tasks_planned=planned, tasks_completed=completed)]
