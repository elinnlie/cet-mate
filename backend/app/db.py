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
def configure_sqlite(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    # WAL 让读不阻塞写、写不阻塞读，几十人同时做题才不会 database is locked
    cursor.execute("PRAGMA journal_mode=WAL")
    # 崩溃最多丢最后一个事务，比默认的 FULL 快得多，够学习场景用
    cursor.execute("PRAGMA synchronous=NORMAL")
    # 抢不到写锁时最多等 5 秒再报错，而不是立刻抛
    cursor.execute("PRAGMA busy_timeout=5000")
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
