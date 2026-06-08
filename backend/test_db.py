import asyncio
from app.core.database import SessionLocal
from app.repositories.analysis_repo import get_latest_analysis_by_code

db = SessionLocal()
res = get_latest_analysis_by_code(db, 1, "print('hello')", "python")
print(res)
db.close()
