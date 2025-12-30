from sqlmodel import create_engine, Session
import os
from pathlib import Path


# db 폴더가 없으면 생성
DB_DIR = Path("db")
DB_DIR.mkdir(exist_ok=True)

# 데이터베이스 파일 경로 설정
DB_FILE = os.environ.get("MAKEPC_DB_FILE", "sqlite:///db/makepc.db")
engine = create_engine(DB_FILE, echo=False, connect_args={"check_same_thread": False})


def get_session():
    return Session(engine)
