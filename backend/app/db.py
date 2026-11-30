import os

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# 相对路径会随启动目录漂移（工作目录不对会静默建出空库），生产请用绝对路径：
# sqlite:////srv/cet-mate/backend/cet_mate.db
DB_URL = os.getenv("DATABASE_URL", "").strip() or "sqlite:///./cet_mate.db"

engine = create_engine(
    DB_URL,
    connect_args={"check_same_thread": False},
)


@event.listens_for(engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
