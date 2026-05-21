from fastapi import FastAPI, Request, Form, Depends, WebSocket, WebSocketDisconnect
import httpx
from datetime import datetime
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from passlib.context import CryptContext
from collections import defaultdict
from typing import Dict, List
import database
import json, os


app = FastAPI()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

active_connections: Dict[int, List[WebSocket]] = defaultdict(list)


def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()


def verify_password(plain, hashed):
    return pwd_context.verify(plain, hashed)


def get_password_hash(password):
    return pwd_context.hash(password)


def get_current_user(request: Request, db: Session = Depends(get_db)):
    user_id = request.cookies.get("user_id")
    if not user_id:
        return None
    try:
        return db.query(database.User).filter(database.User.id == int(user_id)).first()
    except Exception:
        return None


@app.get("/", response_class=HTMLResponse)
def read_root(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    snippets = db.query(database.Snippet).order_by(database.Snippet.created_at.desc()).limit(20).all()
    return templates.TemplateResponse("index.html", {"request": request, "snippets": snippets, "user": user})


@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})


@app.post("/register")
def register_user(username: str = Form(...), email: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    if db.query(database.User).filter(database.User.username == username).first():
        return templates.TemplateResponse("register.html", {"request": {}, "error": "Цей нікнейм вже зайнятий"})
    if db.query(database.User).filter(database.User.email == email).first():
        return templates.TemplateResponse("register.html", {"request": {}, "error": "Ця пошта вже використовується"})
    db.add(database.User(username=username, email=email, password_hash=get_password_hash(password)))
    db.commit()
    return RedirectResponse(url="/login", status_code=303)


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@app.post("/login")
def login_user(username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(database.User).filter(database.User.username == username).first()
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse("login.html", {"request": {}, "error": "Невірний логін або пароль"})
    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(key="user_id", value=str(user.id))
    return response


@app.get("/logout")
def logout():
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie("user_id")
    return response


@app.get("/create", response_class=HTMLResponse)
def create_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    return templates.TemplateResponse("create.html", {"request": request, "user": user})


@app.post("/create")
def create_snippet(title: str = Form(...), language: str = Form(...), code: str = Form(...),
                   request: Request = Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    s = database.Snippet(title=title, language=language, code=code, author_id=user.id)
    db.add(s)
    db.commit()
    db.refresh(s)
    return RedirectResponse(url=f"/snippet/{s.id}", status_code=303)


@app.get("/snippet/{snippet_id}", response_class=HTMLResponse)
def read_snippet(snippet_id: int, request: Request, db: Session = Depends(get_db)):
    snippet = db.query(database.Snippet).filter(database.Snippet.id == snippet_id).first()
    if not snippet:
        return RedirectResponse(url="/", status_code=303)
    user = get_current_user(request, db)
    is_liked = is_saved = False
    if user:
        is_liked = bool(db.query(database.Like).filter_by(user_id=user.id, snippet_id=snippet_id).first())
        is_saved = bool(db.query(database.SavedSnippet).filter_by(user_id=user.id, snippet_id=snippet_id).first())
    return templates.TemplateResponse("snippet.html", {
        "request": request, "snippet": snippet, "user": user,
        "is_liked": is_liked, "is_saved": is_saved, "likes_count": len(snippet.likes),
    })


@app.post("/snippet/{snippet_id}/like")
def toggle_like(snippet_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    existing = db.query(database.Like).filter_by(user_id=user.id, snippet_id=snippet_id).first()
    if existing:
        db.delete(existing)
        liked = False
    else:
        db.add(database.Like(user_id=user.id, snippet_id=snippet_id))
        liked = True
    db.commit()
    count = db.query(database.Like).filter_by(snippet_id=snippet_id).count()
    return JSONResponse({"liked": liked, "count": count})


@app.post("/snippet/{snippet_id}/save")
def toggle_save(snippet_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    existing = db.query(database.SavedSnippet).filter_by(user_id=user.id, snippet_id=snippet_id).first()
    if existing:
        db.delete(existing)
        saved = False
    else:
        db.add(database.SavedSnippet(user_id=user.id, snippet_id=snippet_id))
        saved = True
    db.commit()
    return JSONResponse({"saved": saved})


@app.post("/snippet/{snippet_id}/comment")
def create_comment(snippet_id: int, request: Request, content: str = Form(...), db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    db.add(database.Comment(content=content, user_id=user.id, snippet_id=snippet_id))
    db.commit()
    return RedirectResponse(url=f"/snippet/{snippet_id}", status_code=303)


@app.get("/saved", response_class=HTMLResponse)
def saved_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    rows = db.query(database.SavedSnippet).filter_by(user_id=user.id).order_by(database.SavedSnippet.saved_at.desc()).all()
    return templates.TemplateResponse("saved.html", {"request": request, "user": user, "snippets": [r.snippet for r in rows]})


def _build_conversations(user, db):
    all_users = db.query(database.User).filter(database.User.id != user.id).all()
    convs = []
    for other in all_users:
        last = (db.query(database.Message)
                .filter(or_(
                    and_(database.Message.sender_id == user.id, database.Message.receiver_id == other.id),
                    and_(database.Message.sender_id == other.id, database.Message.receiver_id == user.id),
                ))
                .order_by(database.Message.created_at.desc()).first())
        convs.append({"user": other, "last_msg": last})
    convs.sort(key=lambda x: x["last_msg"].created_at if x["last_msg"] else datetime.min, reverse=True)
    return convs


@app.get("/messages", response_class=HTMLResponse)
def messages_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    return templates.TemplateResponse("messages.html", {
        "request": request, "user": user,
        "conversations": _build_conversations(user, db),
        "chat_user": None, "chat_messages": [],
    })


@app.get("/messages/{username}", response_class=HTMLResponse)
def chat_page(username: str, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    chat_user = db.query(database.User).filter(database.User.username == username).first()
    if not chat_user or chat_user.id == user.id:
        return RedirectResponse(url="/messages", status_code=303)
    msgs = (db.query(database.Message)
            .filter(or_(
                and_(database.Message.sender_id == user.id, database.Message.receiver_id == chat_user.id),
                and_(database.Message.sender_id == chat_user.id, database.Message.receiver_id == user.id),
            ))
            .order_by(database.Message.created_at.asc()).all())
    return templates.TemplateResponse("messages.html", {
        "request": request, "user": user,
        "conversations": _build_conversations(user, db),
        "chat_user": chat_user, "chat_messages": msgs,
    })


@app.post("/run-code")
async def run_code_proxy(request: Request):
    """Proxy to Judge0 CE to avoid CORS issues in browser."""
    body = await request.json()
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            res = await client.post(
                "https://ce.judge0.com/submissions?base64_encoded=false&wait=false",
                json=body,
                headers={"Content-Type": "application/json"},
            )
            return JSONResponse(content=res.json(), status_code=res.status_code)
        except Exception as e:
            return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/run-code/{token}")
async def get_result_proxy(token: str):
    """Proxy to poll Judge0 CE result."""
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            res = await client.get(
                f"https://ce.judge0.com/submissions/{token}?base64_encoded=false"
            )
            return JSONResponse(content=res.json(), status_code=res.status_code)
        except Exception as e:
            return JSONResponse({"error": str(e)}, status_code=500)


@app.websocket("/ws/chat/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: int):
    cookie = websocket.cookies.get("user_id")
    if not cookie or int(cookie) != user_id:
        await websocket.close(code=1008)
        return

    db = database.SessionLocal()
    await websocket.accept()
    active_connections[user_id].append(websocket)

    try:
        while True:
            data = await websocket.receive_text()
            payload = json.loads(data)
            receiver_id = int(payload["receiver_id"])
            content = payload["content"].strip()
            if not content:
                continue

            msg = database.Message(content=content, sender_id=user_id, receiver_id=receiver_id)
            db.add(msg)
            db.commit()
            db.refresh(msg)

            sender = db.query(database.User).filter_by(id=user_id).first()
            out = json.dumps({
                "id": msg.id,
                "content": msg.content,
                "sender_id": user_id,
                "sender_username": sender.username,
                "created_at": msg.created_at.strftime("%H:%M"),
            })

            for ws in list(active_connections.get(user_id, [])):
                await ws.send_text(out)
            for ws in list(active_connections.get(receiver_id, [])):
                await ws.send_text(out)

    except WebSocketDisconnect:
        active_connections[user_id] = [ws for ws in active_connections[user_id] if ws != websocket]
    finally:
        db.close()