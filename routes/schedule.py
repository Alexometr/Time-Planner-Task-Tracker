from fastapi import APIRouter, HTTPException, status
from typing import List
from models.schedule import ScheduleSlot

schedule_router = APIRouter(tags=["Schedule & Calendar"])

slots_db: List[ScheduleSlot] = []


@schedule_router.post("/slot")
async def add_schedule_slot(new_slot: ScheduleSlot) -> dict:
    # Проверка наложения по времени (Сценарий 3 из ЛР №1)
    for slot in slots_db:
        if slot.user_id == new_slot.user_id:
            if new_slot.start_time < slot.end_time and new_slot.end_time > slot.start_time:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Выбранное время пересекается с другой задачей в расписании"
                )
    slots_db.append(new_slot)
    return {"message": "Задача добавлена во временную сетку расписания"}


@schedule_router.get("/", response_model=List[ScheduleSlot])
async def get_schedule() -> List[ScheduleSlot]:
    return slots_db
