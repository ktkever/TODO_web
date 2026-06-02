# To-Do 웹 서비스 (데이터베이스 과제)

PostgreSQL + FastAPI + 최소 HTML/JS 기반의 To-Do 웹 서비스.  
데이터베이스 과제 제출용 — 릴레이션 설계, 주요 쿼리, 트랜잭션 시연에 초점.

---

## 아키텍처

```
[브라우저 / HTML+JS]
        |  HTTP (REST API)
        v
[백엔드 서버 (FastAPI)]
        |  psycopg — raw SQL 실행
        v
[PostgreSQL 데이터베이스]
```

---

## 기술 스택

| 구분 | 내용 |
|------|------|
| DB | PostgreSQL |
| 백엔드 | Python 3.11+ / FastAPI / psycopg 3.x |
| 프론트엔드 | HTML / CSS / Vanilla JS |

---

## DB 준비 방법

### 1. PostgreSQL 설치 및 데이터베이스 생성

```bash
# psql 접속 후 DB 생성
psql -U postgres
CREATE DATABASE todo_db;
\q
```

### 2. 스키마 적용

```bash
psql -U postgres -d todo_db -f schema.sql
```

### 3. 적용 확인

```bash
psql -U postgres -d todo_db
# 테이블 목록 확인
\dt
# 각 테이블 구조 확인 (예시)
\d tasks
\d categories
\d task_occurrences
\d users
```

**완료 기준**: 4개 테이블(users, categories, tasks, task_occurrences)과 인덱스가 생성되어 있어야 함.

---

## 환경 변수 설정

```bash
cp .env.example .env
# .env 파일을 열어 실제 DB 접속 정보 입력
```

`.env` 파일 예시:
```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=todo_db
DB_USER=postgres
DB_PASSWORD=your_password_here
```

---

## 백엔드 실행 방법

```bash
# 의존성 설치
pip install -r requirements.txt

# 서버 실행 (Windows에서는 run.py 사용 — psycopg3 비동기 드라이버 이벤트 루프 호환)
python run.py
```

서버 기동 후 헬스체크:
```
GET http://localhost:8000/health
```

---

## 프로젝트 구조

```
.
├── schema.sql          # DDL — 테이블/인덱스 정의
├── .env.example        # 환경 변수 템플릿
├── requirements.txt    # Python 의존성
├── app/
│   ├── main.py         # FastAPI 앱 진입점
│   ├── db.py           # DB 커넥션 풀
│   ├── queries/        # raw SQL 쿼리 모음
│   └── routers/        # API 라우터
└── frontend/
    └── index.html      # 최소 UI
```

---

## 데이터베이스 설계 (릴레이션)

- `users` 1 : N `categories`
- `users` 1 : N `tasks`
- `categories` 1 : N `tasks` (category_id NULL = 미분류)
- `tasks` 1 : N `task_occurrences` (반복 일정 발생일)

외래키 정책:
- `ON DELETE CASCADE` — 사용자 삭제 시 하위 데이터 전체 정리
- `ON DELETE SET NULL` — 카테고리 삭제 시 할 일은 미분류로 보존

---

## 주요 트랜잭션 시나리오

| 시나리오 | 설명 |
|----------|------|
| A. 반복 일정 생성 | tasks 부모 1건 + task_occurrences 다수 건을 원자적으로 삽입 |
| B. 카테고리 삭제 | tasks → category_id=NULL 업데이트 후 categories 삭제, 원자적 처리 |
