"""
카테고리 관련 raw SQL 쿼리 모음.
모든 쿼리는 파라미터 바인딩(%s)으로 SQL 인젝션을 방지한다.
"""

# 특정 사용자의 카테고리 목록 + 미완료 할 일 개수를 함께 조회 (집계 쿼리)
SQL_LIST_CATEGORIES = """
    SELECT
        c.id,
        c.name,
        c.created_at,
        COUNT(t.id) FILTER (WHERE t.is_completed = FALSE) AS incomplete_count
    FROM categories c
    LEFT JOIN tasks t ON t.category_id = c.id AND t.user_id = c.user_id
    WHERE c.user_id = %s
    GROUP BY c.id, c.name, c.created_at
    ORDER BY c.created_at;
"""

# 카테고리 생성
SQL_CREATE_CATEGORY = """
    INSERT INTO categories (user_id, name)
    VALUES (%s, %s)
    RETURNING id, name, created_at;
"""

# 카테고리 존재 여부 확인 (삭제 전 소유권 검증용)
SQL_GET_CATEGORY = """
    SELECT id FROM categories WHERE id = %s AND user_id = %s;
"""

# 카테고리 삭제 (트랜잭션 시나리오 B에서는 명시적 트랜잭션으로 처리)
SQL_DELETE_CATEGORY_TASKS_NULLIFY = """
    UPDATE tasks SET category_id = NULL
    WHERE category_id = %s AND user_id = %s;
"""

SQL_DELETE_CATEGORY = """
    DELETE FROM categories WHERE id = %s AND user_id = %s;
"""
