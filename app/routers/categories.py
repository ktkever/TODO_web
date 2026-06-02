"""
카테고리 API 라우터.
트랜잭션 시나리오 B(카테고리 삭제)는 명시적 트랜잭션으로 처리한다.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from psycopg.rows import dict_row

from app.db import get_conn
from app.queries.category_queries import (
    SQL_LIST_CATEGORIES,
    SQL_CREATE_CATEGORY,
    SQL_GET_CATEGORY,
    SQL_DELETE_CATEGORY_TASKS_NULLIFY,
    SQL_DELETE_CATEGORY,
)

router = APIRouter(prefix="/categories", tags=["categories"])

# 과제 범위: 인증 없이 단일 사용자(user_id=1) 고정
USER_ID = 1


class CategoryCreate(BaseModel):
    name: str


@router.get("")
async def list_categories():
    """카테고리 목록 + 미완료 할 일 개수 조회."""
    async with get_conn() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            await cur.execute(SQL_LIST_CATEGORIES, (USER_ID,))
            rows = await cur.fetchall()
    return rows


@router.post("", status_code=201)
async def create_category(body: CategoryCreate):
    """카테고리 생성."""
    async with get_conn() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            await cur.execute(SQL_CREATE_CATEGORY, (USER_ID, body.name))
            row = await cur.fetchone()
    return row


@router.delete("/{category_id}", status_code=204)
async def delete_category(category_id: int):
    """
    트랜잭션 시나리오 B — 카테고리 삭제.
    1) 소속 할 일을 category_id=NULL(미분류)로 UPDATE
    2) 카테고리 DELETE
    두 동작을 하나의 트랜잭션으로 묶어 원자성 보장.
    """
    async with get_conn() as conn:
        # 소유권 확인
        async with conn.cursor() as cur:
            await cur.execute(SQL_GET_CATEGORY, (category_id, USER_ID))
            if not await cur.fetchone():
                raise HTTPException(status_code=404, detail="카테고리를 찾을 수 없습니다.")

        # 명시적 트랜잭션으로 두 쓰기 묶기
        async with conn.transaction():
            async with conn.cursor() as cur:
                # 소속 할 일 미분류 처리
                await cur.execute(SQL_DELETE_CATEGORY_TASKS_NULLIFY, (category_id, USER_ID))
                # 카테고리 삭제
                await cur.execute(SQL_DELETE_CATEGORY, (category_id, USER_ID))
