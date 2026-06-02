-- =====================================================================
-- To-Do 웹 서비스 — 데이터베이스 스키마 (PostgreSQL)
-- 데이터베이스 과제용 / 기획서 6장 기준
-- 실행 예: psql -U <user> -d <database> -f schema.sql
-- =====================================================================

-- 재실행 가능하도록 기존 테이블 제거 (자식 → 부모 순서)
DROP TABLE IF EXISTS task_occurrences CASCADE;
DROP TABLE IF EXISTS tasks            CASCADE;
DROP TABLE IF EXISTS categories       CASCADE;
DROP TABLE IF EXISTS users            CASCADE;

-- ---------------------------------------------------------------------
-- 사용자
-- ---------------------------------------------------------------------
CREATE TABLE users (
    id            SERIAL PRIMARY KEY,
    email         VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- 사용자 지정 카테고리   (users 1 : N categories)
-- ---------------------------------------------------------------------
CREATE TABLE categories (
    id         SERIAL PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name       VARCHAR(100) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- 할 일   (users 1 : N tasks,  categories 1 : N tasks)
--   - due_date IS NULL      => '계획 안된 일정'
--   - category_id IS NULL   => '미분류'
-- ---------------------------------------------------------------------
CREATE TABLE tasks (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id     INTEGER REFERENCES categories(id) ON DELETE SET NULL,
    title           VARCHAR(255) NOT NULL,
    is_completed    BOOLEAN NOT NULL DEFAULT FALSE,
    is_today        BOOLEAN NOT NULL DEFAULT FALSE,      -- '오늘 할일' 추가 여부
    start_date      DATE,                                 -- 기간 일정 시작 (NULL 가능)
    due_date        DATE,                                 -- 마감/종료일
    repeat_type     VARCHAR(20) NOT NULL DEFAULT 'none',  -- none/custom/daily/weekly/monthly/yearly
    repeat_interval INTEGER,                              -- custom일 때 N일마다
    memo            TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),

    -- 반복 유형 유효성
    CONSTRAINT chk_repeat_type
        CHECK (repeat_type IN ('none','custom','daily','weekly','monthly','yearly')),
    -- custom 반복일 때만 interval 양수 요구
    CONSTRAINT chk_repeat_interval
        CHECK (
            (repeat_type = 'custom' AND repeat_interval IS NOT NULL AND repeat_interval > 0)
            OR (repeat_type <> 'custom')
        ),
    -- 기간 일정의 시작일은 종료일보다 늦을 수 없음
    CONSTRAINT chk_date_range
        CHECK (start_date IS NULL OR due_date IS NULL OR start_date <= due_date)
);

-- ---------------------------------------------------------------------
-- 반복 일정의 개별 발생일   (tasks 1 : N task_occurrences)
-- ---------------------------------------------------------------------
CREATE TABLE task_occurrences (
    id           SERIAL PRIMARY KEY,
    task_id      INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    occur_date   DATE NOT NULL,
    is_completed BOOLEAN NOT NULL DEFAULT FALSE
);

-- ---------------------------------------------------------------------
-- 조회 성능용 인덱스
-- ---------------------------------------------------------------------
CREATE INDEX idx_tasks_user     ON tasks(user_id);
CREATE INDEX idx_tasks_category ON tasks(category_id);
CREATE INDEX idx_tasks_due_date ON tasks(due_date);
CREATE INDEX idx_occ_task       ON task_occurrences(task_id);

-- =====================================================================
-- (선택) 샘플 데이터 — 쿼리/트랜잭션 시연용.
--   필요 없으면 이 아래 블록 전체를 삭제해도 됨.
--   password_hash는 실제 해시가 아닌 자리표시자.
-- =====================================================================
INSERT INTO users (email, password_hash)
VALUES ('demo@example.com', 'PLACEHOLDER_HASH');

INSERT INTO categories (user_id, name) VALUES
    (1, 'Work Project'),
    (1, 'Personal Errands'),
    (1, 'Fitness');

INSERT INTO tasks (user_id, category_id, title, is_today, start_date, due_date, repeat_type, memo) VALUES
    (1, 1, 'Finish Report',    TRUE,  NULL,         '2026-06-05', 'none',   '분기 보고서 마무리'),
    (1, 1, 'Planned Schedule', FALSE, '2026-06-02', '2026-06-09', 'weekly', NULL),
    (1, 2, 'Buy groceries',    FALSE, NULL,         NULL,         'none',   NULL),  -- 계획 안된 일정
    (1, 3, 'Morning run',      TRUE,  NULL,         NULL,         'daily',  NULL);  -- 계획 안된 + 반복
