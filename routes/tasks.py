from fastapi import APIRouter, HTTPException, status
from typing import List
from datetime import datetime
from models.tasks import Task, TaskUpdate, Category

task_router = APIRouter(tags=["Task Management"])

categories_db: List[Category] = []
tasks_db: List[Task] = []


@task_router.post("/categories")
async def create_category(category: Category) -> dict:
    categories_db.append(category)
    return {"message": "Категория создана"}


@task_router.post("/new")
async def create_task(task: Task) -> dict:
    tasks_db.append(task)
    return {"message": "Задача успешно создана"}


@task_router.get("/", response_model=List[Task])
async def get_all_tasks() -> List[Task]:
    return tasks_db


@task_router.put("/complete/{task_id}")
async def complete_task(task_id: int) -> dict:
    for task in tasks_db:
        if task.id == task_id:
            task.is_completed = True
            task.completed_at = datetime.now()
            return {"message": "Задача отмечена выполненной"}
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Задача не найдена")


@task_router.delete("/delete/{task_id}")
async def delete_task(task_id: int) -> dict:
    for task in tasks_db:
        if task.id == task_id:
            tasks_db.remove(task)
            return {"message": "Задача удалена"}
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Задача не найдена")
