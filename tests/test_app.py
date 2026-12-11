import sys
import os
import re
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


def check(step: str, response, expected: int = 200):
    print(f"\n   [{step}] Ожидаемый код: {expected} | Код ответа: {response.status_code}")
    assert response.status_code == expected


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


# 1. Проверка доступности документации Swagger UI
def test_01_swagger_docs(client):
    check("GET /docs", client.get("/docs"), 200)


# 2. Проверка доступности страницы аккаунта
def test_02_users_page(client):
    res = client.get("/user")
    check("GET /user", res, 200)
    assert "Time Planner" in res.text


# 3. Проверка регистрации и входа пользователя
def test_03_signup_and_signin(client):
    res_up = client.post("/user/signup", data={"email": TEST_EMAIL, "password": TEST_PASSWORD})
    check("POST /user/signup", res_up, 200)

    res_in = client.post("/user/signin", data={"email": TEST_EMAIL, "password": TEST_PASSWORD})
    check("POST /user/signin", res_in, 200)
    assert "Мои задачи" in res_in.text


# 4. Проверка валидации даты задачи (нельзя создать задачу в прошлом)
def test_04_task_date_validation(client):
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    res = client.post("/tasks/add", data={"title": "Тест", "due_date": yesterday})
    check("POST /tasks/add (прошлая дата)", res, 200)
    assert "не может быть в прошлом" in res.text


# 5. Создание задачи и проверка списка задач
def test_05_create_and_view_task(client):
    res_add = client.post(
        "/tasks/add",
        data={
            "title": "Автотестовая задача",
            "category": "Учёба",
            "priority": "HIGH",
            "due_date": date.today().isoformat(),
            "due_time": "23:55"
        }
    )
    check("POST /tasks/add", res_add, 200)
    assert "Автотестовая задача" in res_add.text


# 6. Редактирование задачи и отметка о выполнении
def test_06_edit_and_toggle_task(client):
    html = client.get("/tasks").text
    task_id = re.search(r"/tasks/(\d+)", html).group(1)

    res_edit = client.post(
        f"/tasks/edit/{task_id}",
        data={
            "title": "Обновлённая задача",
            "category": "Работа",
            "priority": "MEDIUM",
            "due_date": date.today().isoformat()
        }
    )
    check(f"POST /tasks/edit/{task_id}", res_edit, 200)

    res_toggle = client.post(f"/tasks/toggle/{task_id}")
    check(f"POST /tasks/toggle/{task_id}", res_toggle, 200)


# 7. Проверка календаря и копирования задач на следующий день
def test_07_schedule_and_copy_day(client):
    today_iso = date.today().isoformat()
    tomorrow_iso = (date.today() + timedelta(days=1)).isoformat()

    check("GET /schedule", client.get("/schedule"), 200)

    res_copy = client.post(
        "/schedule/copy-day",
        data={"source_date": today_iso, "target_date": tomorrow_iso, "action_type": "copy"}
    )
    check("POST /schedule/copy-day", res_copy, 200)
    assert "Обновлённая задача" in res_copy.text


# 8. Проверка создания и срабатывания периодического уведомления
def test_08_notifications_and_ack(client):
    html = client.get("/tasks").text
    task_id = re.search(r"/tasks/(\d+)", html).group(1)
    past_time = (datetime.now() - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M")

    res_add = client.post(
        "/notifications/add",
        data={
            "task_id": task_id,
            "message": "Тестовое напоминание",
            "notify_at": past_time,
            "repeat_interval": "HOURLY"
        }
    )
    check("POST /notifications/add", res_add, 200)

    res_check = client.get("/notifications/check")
    check("GET /notifications/check", res_check, 200)
    notif_id = res_check.json()["notifications"][0]["id"]

    res_ack = client.post(f"/notifications/ack/{notif_id}")
    check(f"POST /notifications/ack/{notif_id}", res_ack, 200)


# 9. Удаление тестовых задач
def test_09_delete_tasks(client):
    html = client.get("/tasks").text
    for task_id in re.findall(r"/tasks/delete/(\d+)", html):
        check(f"POST /tasks/delete/{task_id}", client.post(f"/tasks/delete/{task_id}"), 200)
