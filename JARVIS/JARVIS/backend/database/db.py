import os
from pathlib import Path

import pymysql
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker


DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "jarvis_db")

SQLITE_PATH = Path(__file__).resolve().parent / "jarvis_backend.db"


def _mysql_url() -> str:
    return f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"


def _ensure_mysql_database() -> tuple[bool, str]:
    try:
        conn = pymysql.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            connect_timeout=5,
        )
        try:
            with conn.cursor() as cursor:
                cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
            conn.commit()
        finally:
            conn.close()
        return True, ""
    except Exception as exc:
        return False, str(exc)


database_url = os.getenv("DATABASE_URL")
db_backend = "custom"
init_warning = ""

if not database_url:
    mysql_ok, mysql_error = _ensure_mysql_database()
    if mysql_ok:
        database_url = _mysql_url()
        db_backend = "mysql"
    else:
        SQLITE_PATH.parent.mkdir(parents=True, exist_ok=True)
        database_url = f"sqlite:///{SQLITE_PATH.as_posix()}"
        db_backend = "sqlite"
        init_warning = mysql_error
else:
    db_backend = "sqlite" if database_url.startswith("sqlite") else "custom"


engine_kwargs = {}
if database_url.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    engine_kwargs.update(
        pool_pre_ping=True,
        pool_recycle=3600,
        pool_size=10,
        max_overflow=20,
    )


engine = create_engine(database_url, **engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


if init_warning:
    print(f"[DB INIT] MySQL unavailable, falling back to SQLite: {init_warning}")

try:
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
        print(f"[SUCCESS] Connected to {db_backend} database")
        if db_backend == "sqlite":
            print(f"[INFO] SQLite file: {SQLITE_PATH}")
        else:
            print(f"[INFO] Host: {DB_HOST}:{DB_PORT}, User: {DB_USER}, DB: {DB_NAME}")
except Exception as exc:
    print(f"[ERROR] Database connection failed: {exc}")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
