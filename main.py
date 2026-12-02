from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from app.database import engine, Base
from app.seed_data import seed_all
from app.database import SessionLocal

from app.routers import (
    auth_router,
    user_router,
    project_router,
    search_router,
    population_router,
    rent_router,
    facility_router,
    scoring_router,
)
from app import pages_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时创建表并注入种子数据
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_all(db)
    finally:
        db.close()
    yield
    # 关闭时可以释放资源


app = FastAPI(
    title=settings.APP_NAME,
    description="Hong Kong restaurant location analysis platform built with FastAPI",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态文件
app.mount("/static", StaticFiles(directory="static"), name="static")

# API 路由
app.include_router(auth_router.router)
app.include_router(user_router.router)
app.include_router(project_router.router)
app.include_router(search_router.router)
app.include_router(population_router.router)
app.include_router(rent_router.router)
app.include_router(facility_router.router)
app.include_router(scoring_router.router)

# 页面路由
app.include_router(pages_router.router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=settings.DEBUG)
