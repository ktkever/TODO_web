# Windows에서 uvicorn이 이벤트 루프를 생성하기 전에 SelectorEventLoop으로 전환해야
# psycopg3 비동기 드라이버가 정상 동작한다.
import sys
if sys.platform == "win32":
    import asyncio
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import uvicorn

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
