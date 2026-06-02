"""
DB 커넥션 풀 모듈.
.env에서 접속 정보를 읽어 psycopg 커넥션 풀을 생성한다.
앱 전체에서 get_conn()으로 커넥션을 빌려 쓴다.
"""

import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import psycopg
from psycopg_pool import AsyncConnectionPool

load_dotenv()

# Render는 DATABASE_URL 단일 환경변수로 제공, 로컬은 개별 변수 사용
_DSN = os.getenv("DATABASE_URL") or (
    f"host={os.getenv('DB_HOST', 'localhost')} "
    f"port={os.getenv('DB_PORT', '5432')} "
    f"dbname={os.getenv('DB_NAME', 'todo_db')} "
    f"user={os.getenv('DB_USER', 'postgres')} "
    f"password={os.getenv('DB_PASSWORD', '')}"
)

pool: AsyncConnectionPool | None = None


async def open_pool():
    global pool
    pool = AsyncConnectionPool(_DSN, min_size=1, max_size=5, open=False)
    await pool.open()


async def close_pool():
    if pool:
        await pool.close()


@asynccontextmanager
async def get_conn():
    """커넥션 풀에서 커넥션을 빌려주는 컨텍스트 매니저."""
    async with pool.connection() as conn:
        yield conn
