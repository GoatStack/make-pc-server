import os
from fastapi import FastAPI, Request, Form, Depends, Query
from fastapi.responses import JSONResponse, RedirectResponse, StreamingResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from sqlmodel import select, SQLModel, Session
from sqlalchemy import func, inspect, text
import csv
import io
try:
    from .database import engine
    from .models import User, Log, Usage
    from .models import SessionRecord, AdminConfig
except ImportError:
    # 직접 실행 시 절대 import 사용
    from database import engine
    from models import User, Log, Usage
    from models import SessionRecord, AdminConfig
import logging
from passlib.context import CryptContext
import bcrypt
from datetime import datetime
from zoneinfo import ZoneInfo


PWD_CTX = CryptContext(schemes=["bcrypt"], deprecated="auto")

# 관리자 정보는 DB에 저장되며, 초기 설정 시에만 환경 변수나 기본값 사용
# 기본값은 초기 설정을 위한 것이며, 프로덕션에서는 반드시 변경해야 함
SESSION_SECRET = os.environ.get("MAKEPC_SESSION_SECRET", "supersecret-change-me")


def hash_password(password: str) -> str:
    """비밀번호를 해시화 (bcrypt는 72바이트 제한이 있으므로 처리)"""
    # bcrypt는 72바이트를 초과하는 비밀번호를 처리할 수 없음
    # 바이트 단위로 변환 후 72바이트로 제한
    password_bytes = password.encode('utf-8')
    if len(password_bytes) > 72:
        # 72바이트로 제한 (바이트 단위로 자르기)
        password_bytes = password_bytes[:72]
    
    # bcrypt를 직접 사용하여 해시 생성
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')


def verify_password(password: str, password_hash: str) -> bool:
    """비밀번호 검증 (bcrypt는 72바이트 제한이 있으므로 처리)"""
    # 비밀번호가 72바이트를 초과하면 자동으로 잘라서 검증
    password_bytes = password.encode('utf-8')
    if len(password_bytes) > 72:
        password_bytes = password_bytes[:72]
    
    # bcrypt를 직접 사용하여 검증
    try:
        return bcrypt.checkpw(password_bytes, password_hash.encode('utf-8'))
    except Exception:
        return False


def get_admin_code():
    """DB에서 관리자 코드 조회, 없으면 환경변수 또는 기본값 반환"""
    with Session(engine) as session:
        config = session.exec(select(AdminConfig).where(AdminConfig.key == "admin_code")).first()
        if config:
            return config.value
    # DB에 없으면 환경 변수 또는 기본값 (초기 설정용)
    return os.environ.get("MAKEPC_ADMIN_UNLOCK_CODE", "9999")


def get_admin_user():
    """DB에서 관리자 사용자명 조회, 없으면 환경변수 또는 기본값 반환"""
    with Session(engine) as session:
        config = session.exec(select(AdminConfig).where(AdminConfig.key == "admin_user")).first()
        if config:
            return config.value
    # DB에 없으면 환경 변수 또는 기본값 (초기 설정용)
    return os.environ.get("MAKEPC_ADMIN_USER", "admin")


def get_admin_pass():
    """DB에서 관리자 비밀번호 해시 조회, 없으면 환경변수에서 해시 생성"""
    with Session(engine) as session:
        config = session.exec(select(AdminConfig).where(AdminConfig.key == "admin_pass_hash")).first()
        if config:
            return config.value
    # DB에 없으면 환경 변수 또는 기본값에서 해시화 (초기 설정용)
    env_pass = os.environ.get("MAKEPC_ADMIN_PASS", "admin")
    return hash_password(env_pass)

logging.basicConfig(filename="server.log", level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

# 한국 시간대 (UTC+9)
KST = ZoneInfo("Asia/Seoul")

def to_kst(dt):
    """UTC datetime을 한국 시간(KST)으로 변환"""
    if dt is None:
        return None
    if isinstance(dt, str):
        try:
            dt = datetime.fromisoformat(dt.replace('Z', '+00:00'))
        except Exception:
            return dt
    if dt.tzinfo is None:
        # timezone 정보가 없으면 UTC로 가정
        dt = dt.replace(tzinfo=ZoneInfo("UTC"))
    return dt.astimezone(KST)

def format_kst(dt, fmt="%Y-%m-%d %H:%M:%S"):
    """datetime을 한국 시간으로 변환하고 포맷팅"""
    kst_dt = to_kst(dt)
    if kst_dt is None:
        return "-"
    return kst_dt.strftime(fmt)


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)
    # 데이터베이스 마이그레이션: password_hash 컬럼 추가
    migrate_add_password_hash()


def init_admin_config():
    """관리자 설정 초기화 (DB에 없으면 환경변수 또는 기본값 저장)"""
    with Session(engine) as session:
        # 관리자 사용자명
        admin_user_config = session.exec(select(AdminConfig).where(AdminConfig.key == "admin_user")).first()
        if not admin_user_config:
            # 환경 변수 우선, 없으면 기본값 (초기 설정용)
            default_user = os.environ.get("MAKEPC_ADMIN_USER", "admin")
            admin_user_config = AdminConfig(key="admin_user", value=default_user)
            session.add(admin_user_config)
            logging.warning(f"Initialized admin_user with default value: {default_user}. Please change it in admin panel!")
        
        # 관리자 비밀번호 해시
        admin_pass_config = session.exec(select(AdminConfig).where(AdminConfig.key == "admin_pass_hash")).first()
        if not admin_pass_config:
            # 환경 변수 우선, 없으면 기본값 (초기 설정용)
            default_pass = os.environ.get("MAKEPC_ADMIN_PASS", "admin")
            admin_pass_hash = hash_password(default_pass)
            admin_pass_config = AdminConfig(key="admin_pass_hash", value=admin_pass_hash)
            session.add(admin_pass_config)
            logging.warning("Initialized admin_pass_hash with default value. Please change it in admin panel!")
        
        # 관리자 코드
        admin_code_config = session.exec(select(AdminConfig).where(AdminConfig.key == "admin_code")).first()
        if not admin_code_config:
            # 환경 변수 우선, 없으면 기본값 (초기 설정용)
            default_code = os.environ.get("MAKEPC_ADMIN_UNLOCK_CODE", "9999")
            admin_code_config = AdminConfig(key="admin_code", value=default_code)
            session.add(admin_code_config)
            logging.warning(f"Initialized admin_code with default value: {default_code}. Please change it in admin panel!")
        
        session.commit()


def migrate_add_password_hash():
    """User 테이블에 password_hash 컬럼이 없으면 추가"""
    try:
        inspector = inspect(engine)
        columns = [col['name'] for col in inspector.get_columns('user')]
        
        if 'password_hash' not in columns:
            logging.info("Adding password_hash column to user table...")
            with engine.connect() as conn:
                conn.execute(text("ALTER TABLE user ADD COLUMN password_hash TEXT"))
                conn.commit()
            logging.info("password_hash column added successfully")
        
        # email 컬럼 추가
        if 'email' not in columns:
            logging.info("Adding email column to user table...")
            with engine.connect() as conn:
                conn.execute(text("ALTER TABLE user ADD COLUMN email TEXT"))
                conn.commit()
            logging.info("email column added successfully")
        
        # approved 컬럼 추가
        if 'approved' not in columns:
            logging.info("Adding approved column to user table...")
            with engine.connect() as conn:
                conn.execute(text("ALTER TABLE user ADD COLUMN approved INTEGER DEFAULT 0"))
                conn.commit()
            logging.info("approved column added successfully")
    except Exception as e:
        # 테이블이 없거나 이미 컬럼이 있는 경우 무시
        logging.debug(f"Migration check: {e}")


app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET)
# 템플릿 경로 설정 (현재 디렉토리 기준)
templates = Jinja2Templates(directory="templates")

# Jinja2 템플릿에 한국 시간 변환 함수 전달
templates.env.globals["to_kst"] = to_kst
templates.env.globals["format_kst"] = format_kst


@app.on_event("startup")
def on_startup():
    create_db_and_tables()
    logging.info("Server startup: DB tables ensured")


@app.post("/api/authenticate")
async def authenticate(payload: dict):
    code = str(payload.get("code", "")).strip()
    password = str(payload.get("password", "")).strip()
    logging.info(f"Authenticate attempt: student_id={code}")

    # Admin unlock code check (DB에서 조회)
    admin_code = get_admin_code()
    if code and code == admin_code:
        logging.info("Admin unlock successful")
        return JSONResponse({"ok": True, "role": "admin"})

    # Student check with password
    with Session(engine) as session:
        statement = select(User).where(User.student_id == code)
        user = session.exec(statement).first()
        if user:
            # 비밀번호가 설정되어 있으면 검증
            if user.password_hash:
                if not password:
                    logging.warning(f"User {user.student_id} requires password but none provided")
                    return JSONResponse({"ok": False, "error": "비밀번호가 필요합니다"})
                
                # 비밀번호 검증
                if not verify_password(password, user.password_hash):
                    logging.warning(f"User {user.student_id} authentication failed: wrong password")
                    return JSONResponse({"ok": False, "error": "비밀번호가 올바르지 않습니다"})
            # 비밀번호가 없으면 기존처럼 학번만으로 인증 (하위 호환성)
            
            logging.info(f"User {user.student_id} authenticated")
            return JSONResponse({"ok": True, "role": "user", "name": user.name})

    logging.info("Authentication failed")
    return JSONResponse({"ok": False, "error": "학번 또는 비밀번호가 올바르지 않습니다"})



@app.post("/api/logs")
def create_log(payload: dict):
    pc_id = payload.get("pc_id")
    code = payload.get("code")
    ok = bool(payload.get("ok", False))
    name = payload.get("name")
    student_id = payload.get("student_id") or payload.get("code")
    logging.info(f"Create log received: pc_id={pc_id} code={code} ok={ok} name={name} student_id={student_id}")
    with Session(engine) as session:
        log = Log(pc_id=pc_id, code=code, ok=ok, name=name, student_id=student_id)
        session.add(log)
        session.commit()
    return JSONResponse({"ok": True})



@app.post("/api/usage")
def create_usage(payload: list[dict]):
    # payload: list of usage records
    logging.info(f"Create usage payload received: {len(payload) if payload else 0} records")
    saved = 0
    from datetime import datetime
    def _parse_dt(v):
        if not v:
            return None
        if isinstance(v, datetime):
            return v
        try:
            # ISO 형식 파싱 (Z 또는 +00:00 처리)
            if isinstance(v, str):
                # Z를 +00:00로 변환
                v = v.replace('Z', '+00:00')
                # .isoformat()으로 생성된 형식 처리
                if '+' in v or v.endswith('Z'):
                    from datetime import timezone
                    dt = datetime.fromisoformat(v)
                    # UTC로 변환
                    if dt.tzinfo:
                        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
                    return dt
            return datetime.fromisoformat(v)
        except Exception:
            try:
                # 다른 형식 시도
                return datetime.strptime(v, "%Y-%m-%dT%H:%M:%S")
            except Exception:
                try:
                    # Z 포함 형식
                    v_clean = v.replace('Z', '').replace('+00:00', '')
                    return datetime.strptime(v_clean, "%Y-%m-%dT%H:%M:%S")
                except Exception:
                    logging.warning(f"Failed to parse datetime: {v}")
                    return None

    # 관리자 코드 조회 (관리자 기록 필터링용)
    admin_code = get_admin_code()
    
    with Session(engine) as session:
        for item in payload or []:
            try:
                student_id = item.get("student_id")
                name = item.get("name", "")
                
                # 관리자 기록 필터링: student_id가 "관리자"이거나 관리자 코드와 일치하는 경우 건너뛰기
                if student_id == "관리자" or student_id == admin_code or name == "관리자":
                    logging.debug(f"Skipping admin usage record: student_id={student_id}, name={name}")
                    continue
                
                u = Usage(
                    pc_id=item.get("pc_id"),
                    process_name=item.get("process_name"),
                    window_title=item.get("window_title"),
                    duration_seconds=item.get("duration_seconds"),
                    start_time=_parse_dt(item.get("start_time")),
                    end_time=_parse_dt(item.get("end_time")),
                    student_id=student_id,
                    name=name,
                )
                session.add(u)
                saved += 1
            except Exception:
                logging.exception("Failed to create usage item")
        session.commit()
    logging.info(f"Usage records saved: {saved} (admin records filtered out)")
    return JSONResponse({"ok": True, "saved": saved})


@app.post("/api/session/start")
def session_start(payload: dict):
    pc_id = payload.get("pc_id")
    student_id = payload.get("student_id")
    name = payload.get("name")
    start = payload.get("start_time")
    from datetime import datetime
    try:
        if isinstance(start, str):
            start = datetime.fromisoformat(start)
    except Exception:
        start = None
    with Session(engine) as session:
        rec = SessionRecord(pc_id=pc_id, student_id=student_id, name=name, session_start=start)
        session.add(rec)
        session.commit()
    logging.info(f"Session started: pc={pc_id} user={student_id} start={start}")
    return JSONResponse({"ok": True})


@app.post("/api/session/end")
def session_end(payload: dict):
    pc_id = payload.get("pc_id")
    student_id = payload.get("student_id")
    end = payload.get("end_time")
    from datetime import datetime
    try:
        if isinstance(end, str):
            end = datetime.fromisoformat(end)
    except Exception:
        end = None
    with Session(engine) as session:
        # find last open session for pc_id and student
        stmt = select(SessionRecord).where(SessionRecord.pc_id == pc_id).order_by(SessionRecord.id.desc())
        last = session.exec(stmt).first()
        if last and last.session_end is None:
            last.session_end = end
            session.add(last)
            session.commit()
            logging.info(f"Session ended: pc={pc_id} id={last.id} end={end}")
            return JSONResponse({"ok": True})
    return JSONResponse({"ok": False})


@app.get("/admin/login")
def admin_login_get(request: Request):
    return templates.TemplateResponse("login.html", {"request": request, "error": None})


@app.post("/admin/login")
def admin_login_post(request: Request, username: str = Form(...), password: str = Form(...)):
    # DB에서 관리자 정보 조회
    admin_user = get_admin_user()
    admin_pass_hash = get_admin_pass()
    
    # 관리자 정보가 없으면 초기화 시도
    if not admin_user or not admin_pass_hash:
        init_admin_config()
        admin_user = get_admin_user()
        admin_pass_hash = get_admin_pass()
    
    # 사용자명 확인
    if username != admin_user:
        return templates.TemplateResponse("login.html", {"request": request, "error": "Invalid credentials"})
    
    # 비밀번호 확인 (해시 비교)
    if verify_password(password, admin_pass_hash):
        request.session["admin"] = True
        logging.info(f"Admin {username} logged in")
        return RedirectResponse(url="/admin/users", status_code=302)
    
    return templates.TemplateResponse("login.html", {"request": request, "error": "Invalid credentials"})


@app.get("/admin/logout")
def admin_logout(request: Request):
    request.session.pop("admin", None)
    return RedirectResponse(url="/admin/login")


def require_admin(request: Request):
    if not request.session.get("admin"):
        return False
    return True


@app.get("/admin/users")
def list_users(request: Request):
    if not require_admin(request):
        return RedirectResponse(url="/admin/login")
    with Session(engine) as session:
        users = session.exec(select(User)).all()
        admin_code_config = session.exec(select(AdminConfig).where(AdminConfig.key == "admin_code")).first()
        admin_code = admin_code_config.value if admin_code_config else os.environ.get("MAKEPC_ADMIN_UNLOCK_CODE", "9999")
    return templates.TemplateResponse("users.html", {"request": request, "users": users, "admin_code": admin_code})


@app.post("/admin/users/new")
def create_user(request: Request, name: str = Form(...), student_id: str = Form(...), password: str = Form(None)):
    if not require_admin(request):
        return RedirectResponse(url="/admin/login")
    student_id = student_id.strip()
    with Session(engine) as session:
        exists = session.exec(select(User).where(User.student_id == student_id)).first()
        if exists:
            return templates.TemplateResponse("users.html", {"request": request, "users": session.exec(select(User)).all(), "error": "Student ID already exists"})
        
        # 비밀번호 해시 생성 (비밀번호가 제공된 경우)
        password_hash = None
        if password and password.strip():
            password_hash = hash_password(password.strip())
        
        user = User(name=name.strip(), student_id=student_id, password_hash=password_hash)
        session.add(user)
        session.commit()
        logging.info(f"New user registered: {student_id} ({name})" + (" with password" if password_hash else " without password"))
    return RedirectResponse(url="/admin/users", status_code=302)


@app.post("/admin/users/edit")
def edit_user(request: Request, user_id: int = Form(...), name: str = Form(...), student_id: str = Form(...), 
              email: str = Form(None), password: str = Form(None)):
    if not require_admin(request):
        return RedirectResponse(url="/admin/login")
    student_id = student_id.strip()
    name = name.strip()
    email = email.strip() if email else None
    with Session(engine) as session:
        user = session.exec(select(User).where(User.id == user_id)).first()
        if not user:
            return templates.TemplateResponse("users.html", {"request": request, "users": session.exec(select(User)).all(), "error": "User not found"})
        # 학번이 변경되는 경우 중복 체크
        if user.student_id != student_id:
            exists = session.exec(select(User).where(User.student_id == student_id)).first()
            if exists:
                return templates.TemplateResponse("users.html", {"request": request, "users": session.exec(select(User)).all(), "error": "Student ID already exists"})
        user.name = name
        user.student_id = student_id
        user.email = email
        
        # 비밀번호가 제공된 경우에만 업데이트
        if password and password.strip():
            user.password_hash = PWD_CTX.hash(password.strip())
            logging.info(f"User password updated: id={user_id} student_id={student_id}")
        
        session.add(user)
        session.commit()
        logging.info(f"User updated: id={user_id} student_id={student_id} name={name}")
    return RedirectResponse(url="/admin/users", status_code=302)


@app.post("/admin/users/delete")
def delete_user(request: Request, user_id: int = Form(...)):
    if not require_admin(request):
        return RedirectResponse(url="/admin/login")
    with Session(engine) as session:
        user = session.exec(select(User).where(User.id == user_id)).first()
        if user:
            session.delete(user)
            session.commit()
            logging.info(f"User deleted: id={user_id} student_id={user.student_id} name={user.name}")
    return RedirectResponse(url="/admin/users", status_code=302)


@app.post("/admin/config/admin_code")
def set_admin_code(request: Request, admin_code: str = Form(...)):
    if not require_admin(request):
        return RedirectResponse(url="/admin/login")
    admin_code = admin_code.strip()
    if not admin_code:
        return RedirectResponse(url="/admin/users", status_code=302)
    with Session(engine) as session:
        config = session.exec(select(AdminConfig).where(AdminConfig.key == "admin_code")).first()
        if config:
            config.value = admin_code
            config.updated_at = datetime.utcnow()
            session.add(config)
        else:
            config = AdminConfig(key="admin_code", value=admin_code)
            session.add(config)
        session.commit()
        logging.info(f"Admin code updated: {admin_code}")
    return RedirectResponse(url="/admin/users", status_code=302)


@app.post("/admin/config/admin_account")
def set_admin_account(request: Request, admin_user: str = Form(...), admin_pass: str = Form(None)):
    """관리자 계정 변경"""
    if not require_admin(request):
        return RedirectResponse(url="/admin/login")
    
    admin_user = admin_user.strip()
    if not admin_user:
        return RedirectResponse(url="/admin/users", status_code=302)
    
    with Session(engine) as session:
        # 관리자 사용자명 업데이트
        user_config = session.exec(select(AdminConfig).where(AdminConfig.key == "admin_user")).first()
        if user_config:
            user_config.value = admin_user
            user_config.updated_at = datetime.utcnow()
            session.add(user_config)
        else:
            user_config = AdminConfig(key="admin_user", value=admin_user)
            session.add(user_config)
        
        # 비밀번호가 제공되면 업데이트
        if admin_pass and admin_pass.strip():
            admin_pass_hash = hash_password(admin_pass.strip())
            pass_config = session.exec(select(AdminConfig).where(AdminConfig.key == "admin_pass_hash")).first()
            if pass_config:
                pass_config.value = admin_pass_hash
                pass_config.updated_at = datetime.utcnow()
                session.add(pass_config)
            else:
                pass_config = AdminConfig(key="admin_pass_hash", value=admin_pass_hash)
                session.add(pass_config)
            logging.info(f"Admin password updated")
        
        session.commit()
        logging.info(f"Admin account updated: user={admin_user}")
    
    return RedirectResponse(url="/admin/users", status_code=302)


@app.get("/admin/logs")
def view_logs(request: Request, pc_id: str | None = None):
    if not require_admin(request):
        return RedirectResponse(url="/admin/login")
    with Session(engine) as session:
        q = select(Log)
        if pc_id:
            q = q.where(Log.pc_id == pc_id)
        logs = session.exec(q.order_by(Log.created_at.desc())).all()
    return templates.TemplateResponse("logs.html", {"request": request, "logs": logs, "pc_id": pc_id})


@app.get("/admin/usage")
def view_usage(request: Request, pc_id: str | None = None, student_id: str | None = None):
    if not require_admin(request):
        return RedirectResponse(url="/admin/login")
    with Session(engine) as session:
        q = select(Usage)
        if pc_id:
            q = q.where(Usage.pc_id == pc_id)
        if student_id:
            q = q.where(Usage.student_id == student_id)
        logs = session.exec(q.order_by(Usage.start_time.desc())).all()

    return templates.TemplateResponse("usage.html", {"request": request, "logs": logs, "pc_id": pc_id, "student_id": student_id})


@app.get("/admin/usage/export")
def export_usage(pc_id: str | None = None):
    # export usage rows as CSV, optionally filtered by pc_id
    with Session(engine) as session:
        q = select(Usage)
        if pc_id:
            q = q.where(Usage.pc_id == pc_id)
        rows = session.exec(q.order_by(Usage.start_time.desc())).all()

    def iter_csv():
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["id","pc_id","process_name","window_title","duration_seconds","start_time","end_time","student_id","name","created_at"])
        yield output.getvalue()
        output.truncate(0); output.seek(0)
        for r in rows:
            writer.writerow([r.id, r.pc_id, r.process_name, r.window_title, r.duration_seconds, r.start_time, r.end_time, r.student_id, r.name, r.created_at])
            yield output.getvalue()
            output.truncate(0); output.seek(0)

    return StreamingResponse(iter_csv(), media_type="text/csv", headers={"Content-Disposition": f"attachment; filename=usage_export{('-'+pc_id) if pc_id else ''}.csv"})


@app.get("/admin/usage_stats")
def usage_stats(request: Request, pc_id: str | None = None):
    if not require_admin(request):
        return RedirectResponse(url="/admin/login")
    with Session(engine) as session:
        # total usage record count
        total = session.exec(select(func.count(Usage.id))).one()

        # per-pc counts
        per_pc = session.exec(select(Usage.pc_id, func.count(Usage.id)).group_by(Usage.pc_id).order_by(func.count(Usage.id).desc())).all()

        # per-user counts
        per_user = session.exec(select(Usage.name, Usage.student_id, func.count(Usage.id)).group_by(Usage.student_id, Usage.name).order_by(func.count(Usage.id).desc())).all()

        # top processes
        top_procs = session.exec(select(Usage.process_name, func.sum(Usage.duration_seconds)).group_by(Usage.process_name).order_by(func.sum(Usage.duration_seconds).desc()).limit(50)).all()

    return templates.TemplateResponse("stats.html", {"request": request, "total": total, "per_pc": per_pc, "per_user": per_user, "top_procs": top_procs})


# ==================== 학생용 웹페이지 ====================

@app.get("/")
def student_home(request: Request):
    """학생용 메인 페이지"""
    return RedirectResponse(url="/student/login")


@app.get("/student/register")
def student_register_get(request: Request):
    """회원가입 페이지"""
    return templates.TemplateResponse("student_register.html", {"request": request, "error": None, "success": None})


@app.post("/student/register")
def student_register_post(request: Request, name: str = Form(...), email: str = Form(...), 
                          student_id: str = Form(...), password: str = Form(...), 
                          password_confirm: str = Form(...)):
    """회원가입 처리"""
    name = name.strip()
    email = email.strip()
    student_id = student_id.strip()
    password = password.strip()
    password_confirm = password_confirm.strip()
    
    # 유효성 검사
    if password != password_confirm:
        return templates.TemplateResponse("student_register.html", {
            "request": request, 
            "error": "비밀번호가 일치하지 않습니다",
            "success": None
        })
    
    if len(password) < 4:
        return templates.TemplateResponse("student_register.html", {
            "request": request,
            "error": "비밀번호는 최소 4자 이상이어야 합니다",
            "success": None
        })
    
    with Session(engine) as session:
        # 학번 중복 체크
        exists = session.exec(select(User).where(User.student_id == student_id)).first()
        if exists:
            return templates.TemplateResponse("student_register.html", {
                "request": request,
                "error": "이미 등록된 학번입니다",
                "success": None
            })
        
        # 이메일 중복 체크
        if email:
            email_exists = session.exec(select(User).where(User.email == email)).first()
            if email_exists:
                return templates.TemplateResponse("student_register.html", {
                    "request": request,
                    "error": "이미 등록된 이메일입니다",
                    "success": None
                })
        
        # 비밀번호 해시 생성
        password_hash = hash_password(password)
        
        # 사용자 생성 (승인 대기 상태)
        user = User(
            name=name,
            student_id=student_id,
            email=email if email else None,
            password_hash=password_hash,
            approved=False
        )
        session.add(user)
        session.commit()
        logging.info(f"New student registration: {student_id} ({name}) - pending approval")
        
        return templates.TemplateResponse("student_register.html", {
            "request": request,
            "error": None,
            "success": "회원가입이 완료되었습니다. 관리자 승인 후 로그인할 수 있습니다."
        })


@app.get("/student/login")
def student_login_get(request: Request):
    """학생 로그인 페이지"""
    return templates.TemplateResponse("student_login.html", {"request": request, "error": None})


@app.post("/student/login")
def student_login_post(request: Request, student_id: str = Form(...), password: str = Form(...)):
    """학생 로그인 처리"""
    student_id = student_id.strip()
    password = password.strip()
    
    with Session(engine) as session:
        user = session.exec(select(User).where(User.student_id == student_id)).first()
        
        if not user:
            return templates.TemplateResponse("student_login.html", {
                "request": request,
                "error": "학번 또는 비밀번호가 올바르지 않습니다"
            })
        
        # 승인 여부 확인
        if not user.approved:
            return templates.TemplateResponse("student_login.html", {
                "request": request,
                "error": "관리자 승인 대기 중입니다. 승인 후 로그인할 수 있습니다."
            })
        
        # 비밀번호 검증
        if not user.password_hash:
            return templates.TemplateResponse("student_login.html", {
                "request": request,
                "error": "비밀번호가 설정되지 않았습니다. 관리자에게 문의하세요."
            })
        
        # 비밀번호 검증
        if not verify_password(password, user.password_hash):
            return templates.TemplateResponse("student_login.html", {
                "request": request,
                "error": "학번 또는 비밀번호가 올바르지 않습니다"
            })
        
        # 로그인 성공
        request.session["student_id"] = user.student_id
        request.session["student_name"] = user.name
        logging.info(f"Student {user.student_id} logged in")
        return RedirectResponse(url="/student/dashboard", status_code=302)


@app.get("/student/logout")
def student_logout(request: Request):
    """학생 로그아웃"""
    request.session.pop("student_id", None)
    request.session.pop("student_name", None)
    return RedirectResponse(url="/student/login")


def require_student(request: Request):
    """학생 로그인 확인"""
    if not request.session.get("student_id"):
        return False
    return True


@app.get("/student/dashboard")
def student_dashboard(request: Request):
    """학생 대시보드"""
    if not require_student(request):
        return RedirectResponse(url="/student/login")
    
    student_id = request.session.get("student_id")
    student_name = request.session.get("student_name")
    
    with Session(engine) as session:
        user = session.exec(select(User).where(User.student_id == student_id)).first()
        if not user:
            request.session.pop("student_id", None)
            return RedirectResponse(url="/student/login")
    
    return templates.TemplateResponse("student_dashboard.html", {
        "request": request,
        "student_name": student_name,
        "student_id": student_id,
        "user": user
    })


@app.get("/student/change_password")
def student_change_password_get(request: Request):
    """비밀번호 변경 페이지"""
    if not require_student(request):
        return RedirectResponse(url="/student/login")
    
    return templates.TemplateResponse("student_change_password.html", {
        "request": request,
        "error": None,
        "success": None
    })


@app.post("/student/change_password")
def student_change_password_post(request: Request, current_password: str = Form(...),
                                 new_password: str = Form(...), new_password_confirm: str = Form(...)):
    """비밀번호 변경 처리"""
    if not require_student(request):
        return RedirectResponse(url="/student/login")
    
    student_id = request.session.get("student_id")
    current_password = current_password.strip()
    new_password = new_password.strip()
    new_password_confirm = new_password_confirm.strip()
    
    # 유효성 검사
    if new_password != new_password_confirm:
        return templates.TemplateResponse("student_change_password.html", {
            "request": request,
            "error": "새 비밀번호가 일치하지 않습니다",
            "success": None
        })
    
    if len(new_password) < 4:
        return templates.TemplateResponse("student_change_password.html", {
            "request": request,
            "error": "비밀번호는 최소 4자 이상이어야 합니다",
            "success": None
        })
    
    with Session(engine) as session:
        user = session.exec(select(User).where(User.student_id == student_id)).first()
        if not user:
            return RedirectResponse(url="/student/login")
        
        # 현재 비밀번호 확인
        if not user.password_hash or not verify_password(current_password, user.password_hash):
            return templates.TemplateResponse("student_change_password.html", {
                "request": request,
                "error": "현재 비밀번호가 올바르지 않습니다",
                "success": None
            })
        
        # 새 비밀번호 설정
        user.password_hash = PWD_CTX.hash(new_password)
        session.add(user)
        session.commit()
        logging.info(f"Student {student_id} changed password")
        
        return templates.TemplateResponse("student_change_password.html", {
            "request": request,
            "error": None,
            "success": "비밀번호가 변경되었습니다"
        })


@app.post("/admin/users/approve")
def approve_user(request: Request, user_id: int = Form(...)):
    """사용자 승인"""
    if not require_admin(request):
        return RedirectResponse(url="/admin/login")
    
    with Session(engine) as session:
        user = session.exec(select(User).where(User.id == user_id)).first()
        if user:
            user.approved = True
            session.add(user)
            session.commit()
            logging.info(f"User {user.student_id} approved by admin")
    
    return RedirectResponse(url="/admin/users", status_code=302)


@app.post("/admin/data/clear")
def clear_all_data(request: Request, password: str = Form(...)):
    """모든 기록 데이터 정리 (사용자 계정 제외) - 비밀번호 확인 필요"""
    if not require_admin(request):
        return RedirectResponse(url="/admin/login")
    
    # 관리자 비밀번호 확인
    admin_pass_hash = get_admin_pass()
    if not verify_password(password, admin_pass_hash):
        with Session(engine) as session:
            users = session.exec(select(User)).all()
            admin_code_config = session.exec(select(AdminConfig).where(AdminConfig.key == "admin_code")).first()
            admin_code = admin_code_config.value if admin_code_config else os.environ.get("MAKEPC_ADMIN_UNLOCK_CODE", "9999")
        return templates.TemplateResponse("users.html", {
            "request": request,
            "users": users,
            "admin_code": admin_code,
            "error": "비밀번호가 올바르지 않습니다"
        })
    
    # 데이터 정리 (사용자 계정은 제외)
    with Session(engine) as session:
        # Log 테이블 정리
        log_count = session.exec(select(func.count(Log.id))).one()
        if log_count > 0:
            session.execute(text("DELETE FROM log"))
        
        # Usage 테이블 정리
        usage_count = session.exec(select(func.count(Usage.id))).one()
        if usage_count > 0:
            session.execute(text("DELETE FROM usage"))
        
        # SessionRecord 테이블 정리
        session_count = session.exec(select(func.count(SessionRecord.id))).one()
        if session_count > 0:
            session.execute(text("DELETE FROM sessionrecord"))
        
        session.commit()
        
        total_deleted = log_count + usage_count + session_count
        logging.warning(f"Admin cleared all data: {log_count} logs, {usage_count} usage records, {session_count} sessions (total: {total_deleted})")
    
    # 성공 메시지와 함께 사용자 목록 페이지로 리다이렉트
    with Session(engine) as session:
        users = session.exec(select(User)).all()
        admin_code_config = session.exec(select(AdminConfig).where(AdminConfig.key == "admin_code")).first()
        admin_code = admin_code_config.value if admin_code_config else os.environ.get("MAKEPC_ADMIN_UNLOCK_CODE", "9999")
    return templates.TemplateResponse("users.html", {
        "request": request,
        "users": users,
        "admin_code": admin_code,
        "success": f"모든 기록 데이터가 정리되었습니다. (로그: {log_count}, 사용시간: {usage_count}, 세션: {session_count})"
    })


# PWA 관련 파일 요청 처리 (404 방지)
@app.get("/service-worker.js")
def service_worker():
    """PWA service worker - 빈 파일 반환"""
    return Response(content="", media_type="application/javascript")


@app.get("/manifest.json")
def manifest():
    """PWA manifest - 빈 JSON 반환"""
    return JSONResponse({})


@app.get("/icon-{size}.png")
def icon(size: str):
    """PWA 아이콘 - 404 반환 (선택사항)"""
    from fastapi.responses import Response
    return Response(status_code=404)


@app.get("/config.js")
def config_js():
    """config.js - 빈 파일 반환"""
    return Response(content="", media_type="application/javascript")

