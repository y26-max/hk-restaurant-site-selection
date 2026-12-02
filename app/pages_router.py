from typing import Optional
from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.auth import get_current_user
from app.models import User
from app.scoring import DEFAULT_WEIGHTS

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/", response_class=HTMLResponse)
def index(request: Request, user: Optional[User] = Depends(get_current_user)):
    return templates.TemplateResponse("index.html", {"request": request, "user": user})


@router.get("/login", response_class=HTMLResponse)
def login(request: Request):
    return templates.TemplateResponse("auth/login.html", {"request": request, "user": None})


@router.get("/register", response_class=HTMLResponse)
def register(request: Request):
    return templates.TemplateResponse("auth/register.html", {"request": request, "user": None})


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, user: Optional[User] = Depends(get_current_user)):
    return templates.TemplateResponse("dashboard.html", {"request": request, "user": user})


@router.get("/projects", response_class=HTMLResponse)
def projects_list(request: Request, user: Optional[User] = Depends(get_current_user)):
    return templates.TemplateResponse("projects/list.html", {"request": request, "user": user})


@router.get("/projects/create", response_class=HTMLResponse)
def projects_create(request: Request, user: Optional[User] = Depends(get_current_user)):
    return templates.TemplateResponse("projects/create.html", {"request": request, "user": user})


@router.get("/projects/{project_id}", response_class=HTMLResponse)
def projects_detail(request: Request, project_id: int, user: Optional[User] = Depends(get_current_user)):
    return templates.TemplateResponse("projects/detail.html", {"request": request, "user": user, "project_id": project_id, "default_weights": DEFAULT_WEIGHTS})


# 公开页面：无需登录即可访问
@router.get("/map", response_class=HTMLResponse)
def map_page(request: Request, user: Optional[User] = Depends(get_current_user)):
    return templates.TemplateResponse("map.html", {"request": request, "user": user})


@router.get("/analysis/population", response_class=HTMLResponse)
def analysis_population(request: Request, user: Optional[User] = Depends(get_current_user)):
    return templates.TemplateResponse("analysis/population.html", {"request": request, "user": user})


@router.get("/analysis/rent", response_class=HTMLResponse)
def analysis_rent(request: Request, user: Optional[User] = Depends(get_current_user)):
    return templates.TemplateResponse("analysis/rent.html", {"request": request, "user": user})


@router.get("/analysis/facility", response_class=HTMLResponse)
def analysis_facility(request: Request, user: Optional[User] = Depends(get_current_user)):
    return templates.TemplateResponse("analysis/facility.html", {"request": request, "user": user})


@router.get("/favorites", response_class=HTMLResponse)
def favorites(request: Request, user: Optional[User] = Depends(get_current_user)):
    return templates.TemplateResponse("favorites.html", {"request": request, "user": user})
