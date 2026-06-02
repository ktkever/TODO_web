# To-Do 웹 서비스 — 데이터베이스 과제 기획서

> 데이터베이스 과제용 PostgreSQL 기반 웹 서비스 버전. 기존 Flutter 데스크톱 To-Do 앱과 기능 개념은 공유하되, **웹 서비스 + 관계형 DB(PostgreSQL)**로 재설계함.
> 제출 기한: **6월 10일** / 제출물: GitHub 레포지토리, 설명 PPT, 서비스 주소(선택)

---

## 1. 과제 목적과 매핑

본 과제의 학습 목표를, To-Do 웹 서비스의 어느 부분으로 충족하는지 미리 매핑한다.

| 학습 목표 | 본 프로젝트에서 보여줄 부분 |
| --- | --- |
| 웹 서비스가 DBMS와 어떻게 연동되는가 | 4장 시스템 아키텍처 (브라우저 ↔ 백엔드 API ↔ PostgreSQL) |
| 릴레이션(Relation) 정의·활용 | 6장 데이터베이스 설계 (테이블·키·관계, DDL) |
| 쿼리(Query) 정의·활용 | 7장 주요 쿼리 (기능별 대표 SQL) |
| 트랜잭션(Transaction) 정의·활용 | 8장 트랜잭션 설계 (원자성이 필요한 시나리오) |

---

## 2. 서비스 개요

- **무엇**: 할 일(Task)과 일정을 카테고리·기한·반복 단위로 관리하는 To-Do 웹 서비스.
- **사용자 흐름**: 로그인 → 좌측에서 카테고리/뷰 선택 → 중앙에서 할 일 목록 확인·완료 토글 → 상세에서 기한·반복·메모 편집.
- **핵심 뷰**: 오늘 할일 / 계획된 일정 / 계획 안된 일정 / 모두 / 카테고리별 / 달력.

---

## 3. 기술 스택

| 구분 | 내용 | 상태 |
| --- | --- | --- |
| **데이터베이스** | **PostgreSQL** | **확정 (과제 요구사항)** |
| 백엔드 | **권장: Python + FastAPI + psycopg(또는 SQLAlchemy)** / 대안: Node.js + Express + pg | **미확정 — 아래 권장 근거 참고** |
| 프론트엔드 | 권장: 단순 HTML/CSS/JS 또는 React (DB 과제라 프론트는 최소화) | 미확정 |
| DB 드라이버 | psycopg(파이썬) / node-postgres(노드) — **SQL을 직접 작성해 쿼리·트랜잭션을 명시적으로 보여주는 방식 권장** | 미확정 |
| 개발 도구 | VS Code + Claude Code / Codex | 확정 |

**백엔드 권장 근거 (확정 아님, 판단 포함)**: KTK님이 Python 경험이 있고, DB 과제 특성상 **SQL을 코드에 명시적으로 드러내 릴레이션/쿼리/트랜잭션을 설명하기 쉬운** 방식이 유리하다. FastAPI(또는 Flask) + psycopg 조합은 SQL을 그대로 노출하기 좋아 PPT 설명에 적합하다. ORM을 과하게 쓰면 SQL이 숨어 학습 목표 설명이 어려워질 수 있어, **트랜잭션·핵심 쿼리는 raw SQL로 작성**하기를 권장한다.

> 참고: 위 프레임워크 비교·적합성 판단은 일반론이며 시점에 따라 달라질 수 있다. 최종 확정 전 검토 권장.

---

## 4. 시스템 아키텍처 (웹 ↔ DBMS 연동)

```
[브라우저 / 프론트엔드]
        |  HTTP (REST API 요청)
        v
[백엔드 서버 (FastAPI/Express)]
        |  DB 커넥션 (psycopg / pg) — SQL 쿼리·트랜잭션 실행
        v
[PostgreSQL 데이터베이스]
```

- 프론트엔드는 백엔드 REST API만 호출하고, **DB에 직접 접근하지 않는다**(연동 계층 분리 시연).
- 백엔드가 커넥션 풀로 PostgreSQL에 접속해 SQL을 실행한다 → 이 지점이 "웹 서비스 ↔ DBMS 연동"의 핵심이며 PPT에서 강조할 부분.
- 환경 변수로 DB 접속 정보(host, port, db, user, password)를 관리한다.

---

## 5. 기능 명세

| 기능 | 설명 | 관련 DB 동작 |
| --- | --- | --- |
| 회원/로그인 | 사용자별 데이터 격리 | users 테이블 |
| 카테고리 관리 | 사용자 지정 카테고리 생성/삭제 | categories CRUD |
| 할 일 관리 | 생성/수정/삭제, 완료 토글 | tasks CRUD, UPDATE |
| 기한 설정 | 단일 마감일 또는 시작–종료 기간 | tasks.start_date / due_date |
| 반복 설정 | 매일/매주/매월/매년/사용자지정(N일) | 반복 일정 생성 (트랜잭션) |
| 오늘 할일 | '오늘 할일'에 추가/표시 | is_today 플래그 |
| 계획 안된 일정 | 기한 없는 할 일을 카테고리별 그룹화 | due_date IS NULL + GROUP |
| 달력 뷰 | 기간 일정=바, 단일 일정=블록 | 날짜 범위 조회 |

> 기존 Flutter 기획서의 "알림" 기능은 웹 과제 범위에서 **제외**(또는 UI 표시값만)한다. 과제 핵심은 DB 연동이므로 알림 백엔드는 다루지 않는다.

---

## 6. 데이터베이스 설계 (릴레이션)

### 6.1 릴레이션 구조

- `users` 1 : N `categories`
- `users` 1 : N `tasks`
- `categories` 1 : N `tasks` (task의 category는 NULL 허용 = 미분류)
- `tasks` 1 : N `task_occurrences` (반복 일정의 개별 발생일)

### 6.2 DDL (PostgreSQL)

```sql
-- 사용자
CREATE TABLE users (
    id            SERIAL PRIMARY KEY,
    email         VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 사용자 지정 카테고리
CREATE TABLE categories (
    id         SERIAL PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name       VARCHAR(100) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 할 일
CREATE TABLE tasks (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id     INTEGER REFERENCES categories(id) ON DELETE SET NULL,  -- 미분류 허용
    title           VARCHAR(255) NOT NULL,
    is_completed    BOOLEAN NOT NULL DEFAULT FALSE,
    is_today        BOOLEAN NOT NULL DEFAULT FALSE,   -- '오늘 할일' 추가 여부
    start_date      DATE,                              -- 기간 일정 시작 (NULL 가능)
    due_date        DATE,                              -- 마감/종료일 (NULL = 계획 안된 일정)
    repeat_type     VARCHAR(20) NOT NULL DEFAULT 'none', -- none/custom/daily/weekly/monthly/yearly
    repeat_interval INTEGER,                           -- repeat_type='custom'일 때 N일마다
    memo            TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 반복 일정의 개별 발생일 (반복 task에서 생성)
CREATE TABLE task_occurrences (
    id           SERIAL PRIMARY KEY,
    task_id      INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    occur_date   DATE NOT NULL,
    is_completed BOOLEAN NOT NULL DEFAULT FALSE
);

-- 조회 성능용 인덱스
CREATE INDEX idx_tasks_user      ON tasks(user_id);
CREATE INDEX idx_tasks_category  ON tasks(category_id);
CREATE INDEX idx_tasks_due_date  ON tasks(due_date);
CREATE INDEX idx_occ_task        ON task_occurrences(task_id);
```

### 6.3 릴레이션 설계 포인트 (PPT 설명용)
- **외래키 + 참조 무결성**: `ON DELETE CASCADE`(사용자 삭제 시 하위 데이터 정리), `ON DELETE SET NULL`(카테고리 삭제 시 할 일은 미분류로 보존)로 정합성 유지.
- **정규화**: 사용자·카테고리·할 일을 분리해 중복 제거.
- **NULL 의미 부여**: `due_date IS NULL` = "계획 안된 일정", `category_id IS NULL` = "미분류".

---

## 7. 주요 쿼리 (Query)

| 기능 | 쿼리 |
| --- | --- |
| 카테고리별 할 일 조회 (JOIN) | `SELECT t.*, c.name AS category_name FROM tasks t LEFT JOIN categories c ON t.category_id = c.id WHERE t.user_id = $1 AND t.category_id = $2 ORDER BY t.due_date NULLS LAST;` |
| 오늘 할일 | `SELECT * FROM tasks WHERE user_id = $1 AND is_today = TRUE AND is_completed = FALSE;` |
| 계획된 일정 | `SELECT * FROM tasks WHERE user_id = $1 AND due_date IS NOT NULL ORDER BY due_date;` |
| 계획 안된 일정 (카테고리별 그룹) | `SELECT c.name, t.* FROM tasks t LEFT JOIN categories c ON t.category_id = c.id WHERE t.user_id = $1 AND t.due_date IS NULL ORDER BY c.name;` |
| 달력 (특정 월 기간 겹침 조회) | `SELECT * FROM tasks WHERE user_id = $1 AND (start_date, COALESCE(due_date, start_date)) OVERLAPS ($2::date, $3::date);` |
| 완료 토글 (UPDATE) | `UPDATE tasks SET is_completed = NOT is_completed WHERE id = $1 AND user_id = $2;` |
| 카테고리별 미완료 개수 (집계) | `SELECT category_id, COUNT(*) FROM tasks WHERE user_id = $1 AND is_completed = FALSE GROUP BY category_id;` |

> `$1, $2 ...`는 파라미터 바인딩(SQL 인젝션 방지). 실제 구현에서는 드라이버의 파라미터 방식으로 전달한다.

---

## 8. 트랜잭션(Transaction) 설계

과제가 명시적으로 요구하는 부분. **여러 쓰기가 모두 성공하거나 모두 실패해야 하는(원자성) 시나리오** 두 가지를 설계한다.

### 8.1 시나리오 A — 반복 일정 생성 (부모 task + 발생일 일괄 삽입)
반복 할 일을 만들면 `tasks`에 부모 1건을 넣고, 반복 규칙에 따라 `task_occurrences`에 여러 발생일을 한 번에 넣는다. **중간에 실패하면 부모만 남고 발생일이 누락되는 불일치**가 생기므로 하나의 트랜잭션으로 묶는다.

```sql
BEGIN;
  INSERT INTO tasks (user_id, title, repeat_type, repeat_interval, start_date)
  VALUES ($1, $2, 'weekly', NULL, $3)
  RETURNING id;                       -- 부모 task id 확보

  INSERT INTO task_occurrences (task_id, occur_date) VALUES
    ($task_id, '2026-06-02'),
    ($task_id, '2026-06-09'),
    ($task_id, '2026-06-16');         -- 발생일 일괄 삽입
COMMIT;
-- 오류 발생 시 ROLLBACK → 부모/발생일 모두 취소 (원자성 보장)
```

### 8.2 시나리오 B — 카테고리 삭제 + 소속 할 일 미분류 이동
카테고리를 삭제할 때, 소속 할 일을 먼저 '미분류'로 옮긴 뒤 카테고리를 삭제한다. 두 동작이 부분만 적용되면 데이터가 깨지므로 트랜잭션으로 묶는다.

```sql
BEGIN;
  UPDATE tasks SET category_id = NULL
  WHERE category_id = $1 AND user_id = $2;   -- 소속 할 일 미분류 처리

  DELETE FROM categories
  WHERE id = $1 AND user_id = $2;            -- 카테고리 삭제
COMMIT;
-- 중간 실패 시 ROLLBACK → 둘 다 취소
```

### 8.3 설명 포인트 (PPT용)
- **원자성(Atomicity)**: COMMIT 전 오류 → ROLLBACK으로 전체 취소.
- **일관성(Consistency)**: 부모-자식, 카테고리-할 일 관계가 항상 정합 상태 유지.
- 참고: 시나리오 B는 외래키 `ON DELETE SET NULL`로 선언적으로도 처리 가능하지만, **트랜잭션 개념 시연을 위해 명시적 다단계 트랜잭션**으로 작성한다(두 방식 비교도 발표 소재).

---

## 9. 개발 단계 (6/10 마감 기준 — 권장 일정, 조정 가능)

| 단계 | 내용 | 산출물 |
| --- | --- | --- |
| 1 | DB 스키마 확정 + PostgreSQL 설치/생성 + DDL 적용 | 6장 DDL 반영된 DB |
| 2 | 백엔드 골격 + DB 커넥션 연결 + 헬스체크 | 연동 동작 확인 |
| 3 | 핵심 CRUD API + 7장 쿼리 구현 | 카테고리/할 일 API |
| 4 | 트랜잭션 시나리오 2종 구현 | 8장 트랜잭션 동작 |
| 5 | 프론트엔드(최소 UI)로 화면 연결 | 동작하는 웹 화면 |
| 6 | (선택) 배포 + PPT 작성 | 서비스 URL, 발표자료 |

---

## 10. 제출물 매핑

| 제출 항목 | 준비 내용 |
| --- | --- |
| GitHub 레포지토리 | 백엔드/프론트 코드 + `schema.sql`(DDL) + README(실행 방법, 아키텍처) |
| 설명 PPT | 1·4·6·7·8장 중심: 연동 구조도, 릴레이션 다이어그램, 대표 쿼리, 트랜잭션 시연 |
| 서비스 주소(선택) | 배포 시 — 아래 11장 참고 |

---

## 11. 결정 대기 항목 (미확정)

| 항목 | 후보 | 비고 |
| --- | --- | --- |
| 백엔드 스택 | FastAPI(Python) / Express(Node) | 권장: FastAPI + psycopg |
| 프론트엔드 | HTML/JS / React | DB 과제라 최소화 권장 |
| DB 호스팅(선택 배포 시) | 로컬 PostgreSQL / 클라우드 무료 Postgres(예: Neon, Supabase, Render) | **무료 티어 한도·정책은 시점에 따라 다름 → 확인 필요** |
| 배포 플랫폼(선택) | Render / Railway / Fly 등 | 시점별 정책 변동 → 확인 필요 |

> 위 항목이 정해지면 본 문서를 갱신한다. 백엔드 스택만 정해지면 단계별 개발 프롬프트로 바로 이어갈 수 있다.
