from fastapi import APIRouter, HTTPException, status
from typing import List
from models.users import User, UserSignIn, UserSettings

user_router = APIRouter(tags=["Users & Settings"])

users_db: List[User] = []
settings_db: List[UserSettings] = []


@user_router.post("/signup")
async def sign_user_up(data: User) -> dict:
    for user in users_db:
        if user.email == data.email:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Пользователь с таким email уже существует"
            )
    users_db.append(data)
    return {"message": "Пользователь успешно зарегистрирован"}


@user_router.post("/signin")
async def sign_user_in(data: UserSignIn) -> dict:
    for user in users_db:
        if user.email == data.email and user.password_hash == data.password_hash:
            return {"message": "Авторизация прошла успешно"}
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Неверные учетные данные"
    )


@user_router.post("/settings")
async def set_user_settings(settings: UserSettings) -> dict:
    settings_db.append(settings)
    return {"message": "Настройки профиля сохранены"}
