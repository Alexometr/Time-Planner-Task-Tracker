from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select
from database.connection import get_session
from models.users import User

user_router = APIRouter(tags=["Users & Settings"])
templates = Jinja2Templates(directory="templates")

current_session: dict = {"user": None}


@user_router.get("/")
async def users_page(request: Request):
    return templates.TemplateResponse(request=request, name="users.html",
                                      context={"current_user": current_session["user"]})


@user_router.post("/signup")
async def signup(
        request: Request,
        email: str = Form(...),
        password: str = Form(...),
        session: Session = Depends(get_session)
):
    existing_user = session.exec(select(User).where(User.email == email)).first()
    if existing_user:
        return templates.TemplateResponse(request=request, name="users.html", context={"message": "Email уже занят!",
                                                                                       "current_user": current_session[
                                                                                           "user"]})

    new_user = User(email=email, password_hash=password)
    session.add(new_user)
    session.commit()
    session.refresh(new_user)
    return templates.TemplateResponse(request=request, name="users.html",
                                      context={"message": "Регистрация успешна! Теперь войдите.",
                                               "current_user": current_session["user"]})


@user_router.post("/signin")
async def signin(
        request: Request,
        email: str = Form(...),
        password: str = Form(...),
        session: Session = Depends(get_session)
):
    user = session.exec(select(User).where(User.email == email, User.password_hash == password)).first()
    if user:
        current_session["user"] = user
        return RedirectResponse(url="/tasks", status_code=status.HTTP_303_SEE_OTHER)
    return templates.TemplateResponse(request=request, name="users.html",
                                      context={"message": "Неверный email или пароль", "current_user": None})


@user_router.get("/logout")
async def logout():
    current_session["user"] = None
    current_session["selected_date"] = None
    return RedirectResponse(url="/user", status_code=status.HTTP_303_SEE_OTHER)

