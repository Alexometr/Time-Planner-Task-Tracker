import sys
import os
import uuid
import logging
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)

import pytest
from fastapi.testclient import TestClient
from main import app

TEST_EMAIL = f"user_{uuid.uuid4().hex[:5]}@test.ru"
TEST_PASSWORD = "testPassword123"

def check(step: str, response, expected: int):
    print(f"\n   [{step}] Ожидаемый код: {expected} | Код ответа: {response.status_code}")
    assert response.status_code == expected

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

# 1. Проверка доступности документации Swagger UI
def test_01_swagger_docs(client):
    check("GET /docs", client.get("/docs"), 200)

# 2. Регистрация нового пользователя (201 Created)
def test_02_api_user_signup(client):
    res = client.post("/api/user/signup", json={"email": TEST_EMAIL, "password_hash": TEST_PASSWORD})
    check("POST /api/user/signup", res, 201)

# 3. Авторизация пользователя (200 OK)
def test_03_api_user_signin(client):
    res = client.post("/api/user/signin", json={"email": TEST_EMAIL, "password_hash": TEST_PASSWORD})
    check("POST /api/user/signin", res, 200)

# 4. Создание задачи через API (201 Created)
def test_04_api_create_task(client):
    res = client.post(
        "/api/tasks/new",
        json={
            "user_id": 1,
            "category": "Учёба",
            "title": "Автотестовая задача",
            "description": "Проверка API",
            "priority": "HIGH",
            "due_date": date.today().strftime("%d.%m.%Y"),
            "due_time": "18:00"
        }
    )
    check("POST /api/tasks/new", res, 201)

# 5. Получение списка всех задач (200 OK)
def test_05_api_get_tasks(client):
    res = client.get("/api/tasks/")
    check("GET /api/tasks/", res, 200)
    assert any(t["title"] == "Автотестовая задача" for t in res.json())

# 6. Отметка задачи выполненной (200 OK)
def test_06_api_complete_task(client):
    tasks = client.get("/api/tasks/").json()
    task_id = [t["id"] for t in tasks if t["title"] == "Автотестовая задача"][-1]
    res = client.put(f"/api/tasks/complete/{task_id}")
    check(f"PUT /api/tasks/complete/{task_id}", res, 200)

# 7. Добавление задачи в расписание (201 Created) и получение расписания (200 OK)
def test_07_api_schedule_slot(client):
    tasks = client.get("/api/tasks/").json()
    task_id = [t["id"] for t in tasks if t["title"] == "Автотестовая задача"][-1]
    start = datetime.now().astimezone() + timedelta(days=2)
    end = start + timedelta(hours=1)

    res_add = client.post(
        "/api/schedule/slot",
        json={
            "user_id": 1,
            "task_id": task_id,
            "start_time": start.isoformat(),
            "end_time": end.isoformat()
        }
    )
    check("POST /api/schedule/slot", res_add, 201)
    check("GET /api/schedule/", client.get("/api/schedule/"), 200)

# 8. Создание напоминания (201 Created) и получение статистики (200 OK)
def test_08_api_notifications_and_stats(client):
    tasks = client.get("/api/tasks/").json()
    task_id = [t["id"] for t in tasks if t["title"] == "Автотестовая задача"][-1]
    notify_time = datetime.now().astimezone() + timedelta(minutes=30)

    res_notif = client.post(
        "/api/notifications/remind",
        json={
            "user_id": 1,
            "task_id": task_id,
            "message": "Тестовое уведомление",
            "notify_at": notify_time.isoformat(),
            "repeat_interval": "DAILY"
        }
    )
    check("POST /api/notifications/remind", res_notif, 201)
    check("GET /api/notifications/stats", client.get("/api/notifications/stats"), 200)

# 9. Удаление тестовой задачи (200 OK)
def test_09_api_delete_task(client):
    tasks = client.get("/api/tasks/").json()
    for t in tasks:
        if t["title"] == "Автотестовая задача":
            res = client.delete(f"/api/tasks/delete/{t['id']}")
            check(f"DELETE /api/tasks/delete/{t['id']}", res, 200)
