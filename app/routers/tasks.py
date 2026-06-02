"""
할 일(task) API 라우터.
트랜잭션 시나리오 A(반복 일정 생성)는 명시적 트랜잭션으로 처리한다.
"""

from datetime import date, timedelta
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from psycopg.rows import dict_row

from app.db import get_conn
from app.queries.task_queries import (
    SQL_LIST_ALL,
    SQL_LIST_BY_CATEGORY,
    SQL_LIST_TODAY,
    SQL_LIST_PLANNED,
    SQL_LIST_UNPLANNED,
    SQL_LIST_CALENDAR,
    SQL_GET_TASK,
    SQL_CREATE_TASK,
    SQL_UPDATE_TASK,
    SQL_TOGGLE_COMPLETE,
    SQL_TOGGLE_TODAY,
    SQL_DELETE_TASK,
)

router = APIRouter(prefix="/tasks", tags=["tasks"])

# 과제 범위: 단일 사용자(user_id=1) 고정
USER_ID = 1

# 반복 일정 생성 시 최대 발생일 개수 (과도한 row 생성 방지)
MAX_OCCURRENCES = 52


class TaskCreate(BaseModel):
    title: str
    category_id: Optional[int] = None
    is_today: bool = False
    start_date: Optional[date] = None
    due_date: Optional[date] = None
    repeat_type: str = "none"
    repeat_interval: Optional[int] = None
    memo: Optional[str] = None


class TaskUpdate(BaseModel):
    title: str
    category_id: Optional[int] = None
    is_today: bool = False
    start_date: Optional[date] = None
    due_date: Optional[date] = None
    repeat_type: str = "none"
    repeat_interval: Optional[int] = None
    memo: Optional[str] = None


# ---------------------------------------------------------------------------
# 뷰별 조회 엔드포인트
# ---------------------------------------------------------------------------

@router.get("")
async def list_all_tasks():
    """전체 할 일 목록 조회."""
    async with get_conn() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            await cur.execute(SQL_LIST_ALL, (USER_ID,))
            return await cur.fetchall()


@router.get("/today")
async def list_today_tasks():
    """오늘 할일 조회 (is_today=TRUE이고 미완료)."""
    async with get_conn() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            await cur.execute(SQL_LIST_TODAY, (USER_ID,))
            return await cur.fetchall()


@router.get("/planned")
async def list_planned_tasks():
    """계획된 일정 조회 (due_date IS NOT NULL)."""
    async with get_conn() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            await cur.execute(SQL_LIST_PLANNED, (USER_ID,))
            return await cur.fetchall()


@router.get("/unplanned")
async def list_unplanned_tasks():
    """계획 안된 일정 조회 — 카테고리별 그룹화 (due_date IS NULL)."""
    async with get_conn() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            await cur.execute(SQL_LIST_UNPLANNED, (USER_ID,))
            return await cur.fetchall()


@router.get("/calendar")
async def list_calendar_tasks(year: int, month: int):
    """달력 뷰 — 특정 월과 기간이 겹치는 일정 조회 (OVERLAPS 연산자)."""
    month_start = date(year, month, 1)
    # 다음 달 1일 — OVERLAPS는 반개구간이므로 month_end 전날까지 해당
    if month == 12:
        month_end = date(year + 1, 1, 1)
    else:
        month_end = date(year, month + 1, 1)
    async with get_conn() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            await cur.execute(SQL_LIST_CALENDAR, (USER_ID, month_start, month_end))
            return await cur.fetchall()


@router.get("/category/{category_id}")
async def list_tasks_by_category(category_id: int):
    """카테고리별 할 일 조회 (LEFT JOIN으로 카테고리 이름 포함)."""
    async with get_conn() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            await cur.execute(SQL_LIST_BY_CATEGORY, (USER_ID, category_id))
            return await cur.fetchall()


@router.get("/{task_id}")
async def get_task(task_id: int):
    """할 일 단건 조회."""
    async with get_conn() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            await cur.execute(SQL_GET_TASK, (task_id, USER_ID))
            row = await cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="할 일을 찾을 수 없습니다.")
    return row


# ---------------------------------------------------------------------------
# 생성 / 수정 / 삭제
# ---------------------------------------------------------------------------

@router.post("", status_code=201)
async def create_task(body: TaskCreate):
    """
    할 일 생성.
    repeat_type이 none이 아니면 트랜잭션 시나리오 A 실행:
      tasks 1건 + task_occurrences 다수 건을 하나의 트랜잭션으로 삽입.
    """
    async with get_conn() as conn:
        if body.repeat_type == "none":
            # 반복 없는 일반 할 일 — 단순 INSERT
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    SQL_CREATE_TASK,
                    (USER_ID, body.category_id, body.title, body.is_today,
                     body.start_date, body.due_date, body.repeat_type,
                     body.repeat_interval, body.memo),
                )
                task = await cur.fetchone()
            return task

        # ----------------------------------------------------------------
        # 트랜잭션 시나리오 A — 반복 일정 생성
        # tasks 부모 1건 + task_occurrences 발생일 여러 건을 원자적으로 삽입.
        # 중간 오류 시 ROLLBACK → 부모/발생일 모두 취소 (원자성 보장).
        # ----------------------------------------------------------------
        async with conn.transaction():
            async with conn.cursor(row_factory=dict_row) as cur:
                # 부모 task 삽입
                await cur.execute(
                    SQL_CREATE_TASK,
                    (USER_ID, body.category_id, body.title, body.is_today,
                     body.start_date, body.due_date, body.repeat_type,
                     body.repeat_interval, body.memo),
                )
                task = await cur.fetchone()
                task_id = task["id"]

                # 반복 규칙에 따라 발생일 계산
                occurrences = _calc_occurrences(body)
                if occurrences:
                    # 발생일 일괄 삽입
                    await cur.executemany(
                        "INSERT INTO task_occurrences (task_id, occur_date) VALUES (%s, %s)",
                        [(task_id, d) for d in occurrences],
                    )

        return task


@router.put("/{task_id}")
async def update_task(task_id: int, body: TaskUpdate):
    """할 일 수정."""
    async with get_conn() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                SQL_UPDATE_TASK,
                (body.category_id, body.title, body.is_today,
                 body.start_date, body.due_date, body.repeat_type,
                 body.repeat_interval, body.memo,
                 task_id, USER_ID),
            )
            row = await cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="할 일을 찾을 수 없습니다.")
    return row


@router.patch("/{task_id}/toggle")
async def toggle_complete(task_id: int):
    """완료 토글 (is_completed 반전)."""
    async with get_conn() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            await cur.execute(SQL_TOGGLE_COMPLETE, (task_id, USER_ID))
            row = await cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="할 일을 찾을 수 없습니다.")
    return row


@router.patch("/{task_id}/toggle-today")
async def toggle_today(task_id: int):
    """오늘 할일 토글 (is_today 반전)."""
    async with get_conn() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            await cur.execute(SQL_TOGGLE_TODAY, (task_id, USER_ID))
            row = await cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="할 일을 찾을 수 없습니다.")
    return row


@router.delete("/{task_id}", status_code=204)
async def delete_task(task_id: int):
    """할 일 삭제 (연결된 task_occurrences는 CASCADE로 자동 삭제)."""
    async with get_conn() as conn:
        async with conn.cursor() as cur:
            await cur.execute(SQL_DELETE_TASK, (task_id, USER_ID))
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="할 일을 찾을 수 없습니다.")


# ---------------------------------------------------------------------------
# 반복 발생일 계산 헬퍼
# ---------------------------------------------------------------------------

def _calc_occurrences(body: TaskCreate) -> list[date]:
    """반복 규칙에 따라 발생일 리스트를 생성한다. 기준일은 start_date 또는 오늘."""
    start = body.start_date or date.today()
    result: list[date] = []
    current = start

    for _ in range(MAX_OCCURRENCES):
        result.append(current)
        if body.repeat_type == "daily":
            current += timedelta(days=1)
        elif body.repeat_type == "weekly":
            current += timedelta(weeks=1)
        elif body.repeat_type == "monthly":
            # 월 증가 (월말 처리 포함)
            month = current.month + 1
            year = current.year + (month - 1) // 12
            month = ((month - 1) % 12) + 1
            day = min(current.day, _days_in_month(year, month))
            current = date(year, month, day)
        elif body.repeat_type == "yearly":
            try:
                current = current.replace(year=current.year + 1)
            except ValueError:
                # 2월 29일 처리
                current = current.replace(year=current.year + 1, day=28)
        elif body.repeat_type == "custom" and body.repeat_interval:
            current += timedelta(days=body.repeat_interval)
        else:
            break

        # due_date가 있으면 그 날짜를 넘기지 않음
        if body.due_date and current > body.due_date:
            break

    return result


def _days_in_month(year: int, month: int) -> int:
    """해당 연월의 마지막 날을 반환."""
    import calendar
    return calendar.monthrange(year, month)[1]
