from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    student_id: str = Field(index=True, sa_column_kwargs={"unique": True})
    email: Optional[str] = None  # 이메일
    password_hash: Optional[str] = None  # 비밀번호 해시 (bcrypt)
    approved: bool = Field(default=False)  # 관리자 승인 여부
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Log(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    pc_id: Optional[str] = Field(default=None, index=True)
    code: Optional[str] = None
    student_id: Optional[str] = None
    ok: bool = False
    name: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Usage(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    pc_id: Optional[str] = Field(default=None, index=True)
    process_name: Optional[str] = None
    window_title: Optional[str] = None
    duration_seconds: Optional[int] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    student_id: Optional[str] = None
    name: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class SessionRecord(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    pc_id: Optional[str] = Field(default=None, index=True)
    student_id: Optional[str] = None
    name: Optional[str] = None
    session_start: Optional[datetime] = None
    session_end: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AdminConfig(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    key: str = Field(index=True, sa_column_kwargs={"unique": True})
    value: str
    updated_at: datetime = Field(default_factory=datetime.utcnow)