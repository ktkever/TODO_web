"""
FastAPI 앱 진입점.
앱 시작/종료 시 DB 커넥션 풀을 열고 닫는다.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import os

from app.db import open_pool, close_pool, get_conn
from app.routers import categories, tasks


@asynccontextmanager
async def lifespan(app: FastAPI):
    await open_pool()
    yield
    await close_pool()


app = FastAPI(title="To-Do 웹 서비스", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(categories.router)
app.include_router(tasks.router)


@app.get("/health", tags=["system"])
async def health_check():
    """웹↔DBMS 연동 확인용 헬스체크 엔드포인트. DB에 SELECT 1을 실행해 응답."""
    async with get_conn() as conn:
        await conn.execute("SELECT 1")
    return {"status": "ok", "db": "connected"}


# 정적 파일 마운트는 API 라우트 등록 후 맨 마지막에 — 먼저 등록하면 "/" 마운트가 /health 등을 가로챔
frontend_dir = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.isdir(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
