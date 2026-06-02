"""
할 일(task) 관련 raw SQL 쿼리 모음.
모든 쿼리는 파라미터 바인딩(%s)으로 SQL 인젝션을 방지한다.
"""

# 카테고리별 할 일 조회 (LEFT JOIN으로 카테고리 이름 포함)
SQL_LIST_BY_CATEGORY = """
    SELECT t.id, t.title, t.is_completed, t.is_today,
           t.start_date, t.due_date, t.repeat_type, t.repeat_interval,
           t.memo, t.created_at,
           t.category_id, c.name AS category_name
    FROM tasks t
    LEFT JOIN categories c ON t.category_id = c.id
    WHERE t.user_id = %s AND t.category_id = %s
    ORDER BY t.due_date NULLS LAST;
"""

# 전체 할 일 조회 (카테고리 무관)
SQL_LIST_ALL = """
    SELECT t.id, t.title, t.is_completed, t.is_today,
           t.start_date, t.due_date, t.repeat_type, t.repeat_interval,
           t.memo, t.created_at,
           t.category_id, c.name AS category_name
    FROM tasks t
    LEFT JOIN categories c ON t.category_id = c.id
    WHERE t.user_id = %s
    ORDER BY t.due_date NULLS LAST, t.created_at;
"""

# 오늘 할일 조회 (is_today = TRUE이고 미완료인 항목)
SQL_LIST_TODAY = """
    SELECT t.id, t.title, t.is_completed, t.is_today,
           t.start_date, t.due_date, t.repeat_type, t.repeat_interval,
           t.memo, t.created_at,
           t.category_id, c.name AS category_name
    FROM tasks t
    LEFT JOIN categories c ON t.category_id = c.id
    WHERE t.user_id = %s AND t.is_today = TRUE AND t.is_completed = FALSE;
"""

# 계획된 일정 조회 (due_date IS NOT NULL)
SQL_LIST_PLANNED = """
    SELECT t.id, t.title, t.is_completed, t.is_today,
           t.start_date, t.due_date, t.repeat_type, t.repeat_interval,
           t.memo, t.created_at,
           t.category_id, c.name AS category_name
    FROM tasks t
    LEFT JOIN categories c ON t.category_id = c.id
    WHERE t.user_id = %s AND t.due_date IS NOT NULL
    ORDER BY t.due_date;
"""

# 계획 안된 일정 조회 — 카테고리별 그룹화 (due_date IS NULL)
SQL_LIST_UNPLANNED = """
    SELECT t.id, t.title, t.is_completed, t.is_today,
           t.start_date, t.due_date, t.repeat_type, t.repeat_interval,
           t.memo, t.created_at,
           t.category_id, c.name AS category_name
    FROM tasks t
    LEFT JOIN categories c ON t.category_id = c.id
    WHERE t.user_id = %s AND t.due_date IS NULL
    ORDER BY c.name NULLS LAST, t.created_at;
"""

# 달력 뷰 — 특정 월 범위와 기간이 겹치는 일정 조회 (OVERLAPS 연산자 사용)
SQL_LIST_CALENDAR = """
    SELECT t.id, t.title, t.is_completed, t.is_today,
           t.start_date, t.due_date, t.repeat_type, t.repeat_interval,
           t.memo, t.created_at,
           t.category_id, c.name AS category_name
    FROM tasks t
    LEFT JOIN categories c ON t.category_id = c.id
    WHERE t.user_id = %s
      AND t.due_date IS NOT NULL
      AND (
          t.start_date,
          COALESCE(t.due_date, t.start_date)
      ) OVERLAPS (%s::date, %s::date);
"""

# 할 일 단건 조회
SQL_GET_TASK = """
    SELECT t.id, t.title, t.is_completed, t.is_today,
           t.start_date, t.due_date, t.repeat_type, t.repeat_interval,
           t.memo, t.created_at,
           t.category_id, c.name AS category_name
    FROM tasks t
    LEFT JOIN categories c ON t.category_id = c.id
    WHERE t.id = %s AND t.user_id = %s;
"""

# 할 일 생성
SQL_CREATE_TASK = """
    INSERT INTO tasks (
        user_id, category_id, title, is_today,
        start_date, due_date, repeat_type, repeat_interval, memo
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    RETURNING id, title, is_completed, is_today,
              start_date, due_date, repeat_type, repeat_interval,
              memo, created_at, category_id;
"""

# 할 일 수정
SQL_UPDATE_TASK = """
    UPDATE tasks
    SET category_id     = %s,
        title           = %s,
        is_today        = %s,
        start_date      = %s,
        due_date        = %s,
        repeat_type     = %s,
        repeat_interval = %s,
        memo            = %s
    WHERE id = %s AND user_id = %s
    RETURNING id, title, is_completed, is_today,
              start_date, due_date, repeat_type, repeat_interval,
              memo, created_at, category_id;
"""

# 완료 토글 (현재 is_completed 값을 반전)
SQL_TOGGLE_COMPLETE = """
    UPDATE tasks
    SET is_completed = NOT is_completed
    WHERE id = %s AND user_id = %s
    RETURNING id, is_completed;
"""

# 오늘 할일 토글 (is_today 반전)
SQL_TOGGLE_TODAY = """
    UPDATE tasks
    SET is_today = NOT is_today
    WHERE id = %s AND user_id = %s
    RETURNING id, is_today;
"""

# 할 일 삭제
SQL_DELETE_TASK = """
    DELETE FROM tasks WHERE id = %s AND user_id = %s;
"""
