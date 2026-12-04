
import os
import re
import secrets
import hashlib
import smtplib

from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urlparse, parse_qs

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from sqlalchemy import (
    create_engine, String, Integer, DateTime,
    ForeignKey, select, delete
)
from sqlalchemy.orm import (
    DeclarativeBase, Mapped, mapped_column,
    sessionmaker
)
from pwdlib import PasswordHash


BASE_DIR = Path(__file__).resolve().parent

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    SECRET_KEY = "DEV-ONLY-change-this-secret-before-deployment"

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./mtz_cloud.db")

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgres://", "postgresql+psycopg://", 1
    )
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgresql://", "postgresql+psycopg://", 1
    )

engine_args = {}
if DATABASE_URL.startswith("sqlite"):
    engine_args["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **engine_args)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True
    )
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )


class PasswordReset(Base):
    __tablename__ = "password_resets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE")
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


Base.metadata.create_all(bind=engine)

password_hash = PasswordHash.recommended()

app = FastAPI(title="MTZ CLOUD")

app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    session_cookie="mtz_session",
    max_age=60 * 60 * 24 * 7,
    same_site="lax",
    https_only=os.getenv("COOKIE_SECURE", "true").lower() == "true"
)

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static"
)

templates = Jinja2Templates(directory=BASE_DIR / "templates")


def get_user(db, user_id):
    return db.get(User, user_id)


def check_csrf(request):
    expected = request.session.get("csrf")
    received = request.headers.get("x-csrf-token")

    if not expected or not received or not secrets.compare_digest(
        expected, received
    ):
        raise HTTPException(status_code=403, detail="Requisição inválida.")


def send_reset_email(email, token):
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    username = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    sender = os.getenv("SMTP_FROM", username or "")
    domain = os.getenv("APP_URL", "").rstrip("/")

    if not all([host, username, password, sender, domain]):
        return False

    link = f"{domain}/?reset_token={token}"

    message = EmailMessage()
    message["Subject"] = "Recuperação de senha - MTZ CLOUD"
    message["From"] = sender
    message["To"] = email
    message.set_content(
        "Você solicitou a recuperação da sua senha.\n\n"
        f"Acesse este link para criar uma nova senha:\n{link}\n\n"
        "O link expira em 30 minutos. "
        "Se você não solicitou, ignore esta mensagem."
    )

    with smtplib.SMTP(host, port, timeout=15) as server:
        server.starttls()
        server.login(username, password)
        server.send_message(message)

    return True


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    if "csrf" not in request.session:
        request.session["csrf"] = secrets.token_urlsafe(32)

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"title": "MTZ CLOUD"}
    )


@app.get("/api/csrf")
async def csrf(request: Request):
    if "csrf" not in request.session:
        request.session["csrf"] = secrets.token_urlsafe(32)

    return {"csrf_token": request.session["csrf"]}


@app.post("/api/register")
async def register(request: Request):
    check_csrf(request)
    data = await request.json()

    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if len(name) < 2 or len(name) > 80:
        raise HTTPException(400, "Nome inválido.")

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(400, "E-mail inválido.")

    if len(password) < 10 or len(password) > 128:
        raise HTTPException(
            400, "A senha precisa ter entre 10 e 128 caracteres."
        )

    with SessionLocal() as db:
        existing = db.scalar(
            select(User).where(User.email == email)
        )

        if existing:
            raise HTTPException(409, "Este e-mail já está cadastrado.")

        user = User(
            name=name,
            email=email,
            password_hash=password_hash.hash(password)
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        request.session.clear()
        request.session["user_id"] = user.id
        request.session["csrf"] = secrets.token_urlsafe(32)

        return {"success": True, "message": "Conta criada com sucesso."}


@app.post("/api/login")
async def login(request: Request):
    check_csrf(request)
    data = await request.json()

    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    with SessionLocal() as db:
        user = db.scalar(
            select(User).where(User.email == email)
        )

        if not user or not password_hash.verify(
            password, user.password_hash
        ):
            raise HTTPException(401, "E-mail ou senha incorretos.")

        request.session.clear()
        request.session["user_id"] = user.id
        request.session["csrf"] = secrets.token_urlsafe(32)

        return {"success": True, "message": "Login realizado."}


@app.get("/api/me")
async def me(request: Request):
    user_id = request.session.get("user_id")

    if not user_id:
        raise HTTPException(401, "Faça login para continuar.")

    with SessionLocal() as db:
        user = get_user(db, user_id)

        if not user:
            request.session.clear()
            raise HTTPException(401, "Conta não encontrada.")

        return {
            "id": user.id,
            "name": user.name,
            "email": user.email
        }


@app.post("/api/logout")
async def logout(request: Request):
    check_csrf(request)
    request.session.clear()
    return {"success": True}


@app.post("/api/forgot-password")
async def forgot_password(request: Request):
    check_csrf(request)
    data = await request.json()
    email = str(data.get("email", "")).strip().lower()

    generic = {
        "success": True,
        "message": "Se a conta existir e o serviço de e-mail estiver configurado, você receberá instruções."
    }

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return generic

    with SessionLocal() as db:
        user = db.scalar(
            select(User).where(User.email == email)
        )

        if not user:
            return generic

        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode()).hexdigest()

        try:
            if not send_reset_email(email, token):
                return generic
        except Exception:
            return generic

        db.execute(
            delete(PasswordReset).where(
                PasswordReset.user_id == user.id
            )
        )

        reset = PasswordReset(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=30)
        )

        db.add(reset)
        db.commit()

    return generic


@app.post("/api/reset-password")
async def reset_password(request: Request):
    check_csrf(request)
    data = await request.json()

    token = str(data.get("token", ""))
    password = str(data.get("password", ""))

    if len(password) < 10 or len(password) > 128:
        raise HTTPException(400, "A senha deve ter entre 10 e 128 caracteres.")

    if not token or len(token) > 200:
        raise HTTPException(400, "Link de recuperação inválido.")

    token_hash = hashlib.sha256(token.encode()).hexdigest()
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        reset = db.scalar(
            select(PasswordReset).where(
                PasswordReset.token_hash == token_hash
            )
        )

        if not reset:
            raise HTTPException(400, "Link inválido ou expirado.")

        expires = reset.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)

        if expires < now:
            db.delete(reset)
            db.commit()
            raise HTTPException(400, "Link inválido ou expirado.")

        user = db.get(User, reset.user_id)

        if not user:
            raise HTTPException(400, "Conta não encontrada.")

        user.password_hash = password_hash.hash(password)
        db.delete(reset)
        db.commit()

    request.session.clear()

    return {
        "success": True,
        "message": "Senha alterada. Faça login novamente."
    }


@app.get("/api/health")
async def health():
    return {
        "application": "MTZ CLOUD",
        "status": "online",
        "mode": "demo",
        "hosting_connected": False
    }
