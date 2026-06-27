from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.security import OAuth2PasswordBearer
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import sqlite3
import os
import time

from jose import jwt, JWTError
import bcrypt
import traceback



DB_PATH = os.path.join(os.path.dirname(__file__), "notes.db")

app = FastAPI()

# Allow frontend (served by the same origin in the simplest setup), but keep CORS enabled
# for local usage (e.g., opening index.html via a static server).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve frontend
static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=static_dir, html=True), name="static")


@app.get("/")
def root():
    return None


class NoteIn(BaseModel):
    content: str


# --- Auth + per-user notes ---




oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/login")

JWT_SECRET = os.environ.get("NOTES_JWT_SECRET", "dev-secret-change-me")
JWT_ALG = "HS256"
JWT_EXPIRE_SECONDS = int(os.environ.get("NOTES_JWT_EXPIRE_SECONDS", "3600"))


class UserIn(BaseModel):
    username: str
    password: str


def hash_password(password: str) -> str:
    # bcrypt has a 72-byte password limit; truncate in bytes to stay within it.
    password_bytes = (password or "").encode("utf-8")[:72]
    return bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    password_bytes = (password or "").encode("utf-8")[:72]
    try:
        return bcrypt.checkpw(password_bytes, password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def init_db() -> None:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


init_db()


def get_user_by_username(username: str) -> Optional[dict]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, username, password_hash, created_at FROM users WHERE username = ?",
            (username,),
        )
        r = cur.fetchone()
        if not r:
            return None
        return {"id": r[0], "username": r[1], "password_hash": r[2], "created_at": r[3]}
    finally:
        conn.close()


def get_user_by_id(user_id: int) -> Optional[dict]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, username, password_hash, created_at FROM users WHERE id = ?",
            (user_id,),
        )
        r = cur.fetchone()
        if not r:
            return None
        return {"id": r[0], "username": r[1], "password_hash": r[2], "created_at": r[3]}
    finally:
        conn.close()


def create_access_token(user_id: int) -> str:
    now = int(time.time())
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + JWT_EXPIRE_SECONDS,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)


async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])
    except JWTError:
        raise credentials_exception

    sub = payload.get("sub")
    if sub is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: missing sub",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        user_id = int(sub)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: bad sub",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = get_user_by_id(user_id)
    if not user:
        raise credentials_exception

    return user


@app.get("/api/ping")
def ping():
    return {"ok": True}


@app.exception_handler(Exception)
def handle_unexpected_exception(request, exc: Exception):
    traceback_str = traceback.format_exc()
    print('UNHANDLED EXCEPTION:', traceback_str)
    return JSONResponse(
        status_code=500,
        content={
            'error': 'Internal Server Error',
            'detail': str(exc) or exc.__class__.__name__,
        },
    )









@app.post("/api/signup")
def api_signup(user: UserIn):
    print('API /api/signup payload:', {'username': (user.username or '').strip(), 'password_len': len(user.password or '')})

    username = (user.username or "").strip()
    password = user.password or ""


    if len(username) < 3:
        return {"error": "Username must be at least 3 characters"}
    if len(password) < 6:
        return {"error": "Password must be at least 6 characters"}

    if get_user_by_username(username):
        return {"error": "Username already exists"}

    password_hash = hash_password(password)

    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, password_hash),
        )
        conn.commit()
        new_id = cur.lastrowid
        if new_id is None:
            raise HTTPException(status_code=500, detail="Failed to create user")
    finally:
        conn.close()

    token = create_access_token(new_id)
    return {"token": token, "user": {"id": new_id, "username": username}}


@app.post("/api/login")
def api_login(user: UserIn):
    print('API /api/login payload:', {'username': (user.username or '').strip(), 'password_len': len(user.password or '')})

    username = (user.username or "").strip()
    password = user.password or ""


    u = get_user_by_username(username)
    if not u or not verify_password(password, u["password_hash"]):
        return {"error": "Invalid username or password"}

    token = create_access_token(u["id"])
    return {"token": token, "user": {"id": u["id"], "username": u["username"]}}


@app.get("/api/me")
def api_me(current_user: dict = Depends(get_current_user)):
    return {"user": {"id": current_user["id"], "username": current_user["username"]}}


def list_notes_for_user(user_id: int) -> List[dict]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, content, created_at FROM notes WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        )
        rows = cur.fetchall()
        return [{"id": r[0], "content": r[1], "created_at": r[2]} for r in rows]
    finally:
        conn.close()


def add_note_for_user(user_id: int, content: str) -> dict:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO notes (user_id, content) VALUES (?, ?)",
            (user_id, content),
        )
        conn.commit()
        note_id = cur.lastrowid
        cur.execute(
            "SELECT id, content, created_at FROM notes WHERE id = ?",
            (note_id,),
        )
        r = cur.fetchone()
        return {"id": r[0], "content": r[1], "created_at": r[2]}
    finally:
        conn.close()


@app.get("/api/notes")
def api_get_notes(current_user: dict = Depends(get_current_user)):
    return {"notes": list_notes_for_user(current_user["id"])}


@app.post("/api/notes")
def api_post_note(note: NoteIn, current_user: dict = Depends(get_current_user)):
    content = (note.content or "").strip()
    if not content:
        return {"error": "Note content cannot be empty"}
    created = add_note_for_user(current_user["id"], content)
    return {"note": created}


