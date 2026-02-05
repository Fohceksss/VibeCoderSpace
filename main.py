from fastapi import FastAPI, Request, Form, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from typing import Optional
import database


app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Авторизація
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password):
    return pwd_context.hash(password)


# Отримання поточного юзера з куків
def get_current_user(request: Request, db: Session = Depends(get_db)):
    user_id = request.cookies.get("user_id")
    if not user_id:
        return None
    return db.query(database.User).filter(database.User.id == int(user_id)).first()


# Роути

@app.get("/", response_class=HTMLResponse)
def read_root(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    snippets = db.query(database.Snippet).order_by(database.Snippet.created_at.desc()).limit(20).all()
    return templates.TemplateResponse("index.html", {"request": request, "snippets": snippets, "user": user})


@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})


@app.post("/register")
def register_user(
        username: str = Form(...),
        email: str = Form(...),
        password: str = Form(...),
        db: Session = Depends(get_db)
):
    if db.query(database.User).filter(database.User.username == username).first():
        return templates.TemplateResponse("register.html", {"request": {}, "error": "Цей нікнейм вже зайнятий"})

    if db.query(database.User).filter(database.User.email == email).first():
        return templates.TemplateResponse("register.html", {"request": {}, "error": "Ця пошта вже використовується"})

    new_user = database.User(
        username=username,
        email=email,
        password_hash=get_password_hash(password)
    )
    db.add(new_user)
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
def create_snippet(
        title: str = Form(...),
        language: str = Form(...),
        code: str = Form(...),
        request: Request = Request,  # type: ignore
        db: Session = Depends(get_db)
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    new_snippet = database.Snippet(title=title, language=language, code=code, author_id=user.id)
    db.add(new_snippet)
    db.commit()
    db.refresh(new_snippet)
    return RedirectResponse(url=f"/snippet/{new_snippet.id}", status_code=303)


@app.get("/snippet/{snippet_id}", response_class=HTMLResponse)
def read_snippet(snippet_id: int, request: Request, db: Session = Depends(get_db)):
    snippet = db.query(database.Snippet).filter(database.Snippet.id == snippet_id).first()
    if not snippet:
        return templates.TemplateResponse("index.html", {"request": request, "snippets": []})

    user = get_current_user(request, db)
    is_liked = False
    if user:
        like_check = db.query(database.Like).filter(
            database.Like.user_id == user.id,
            database.Like.snippet_id == snippet_id
        ).first()
        if like_check:
            is_liked = True

    return templates.TemplateResponse("snippet.html", {
        "request": request,
        "snippet": snippet,
        "user": user,
        "is_liked": is_liked,
        "likes_count": len(snippet.likes)
    })


# Лайки
@app.post("/snippet/{snippet_id}/like")
def toggle_like(snippet_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    # Перевіряємо, чи вже є лайк
    existing_like = db.query(database.Like).filter(
        database.Like.user_id == user.id,
        database.Like.snippet_id == snippet_id
    ).first()

    if existing_like:
        db.delete(existing_like)
    else:
        new_like = database.Like(user_id=user.id, snippet_id=snippet_id)
        db.add(new_like)

    db.commit()
    return RedirectResponse(url=f"/snippet/{snippet_id}", status_code=303)


# Коментарі
@app.post("/snippet/{snippet_id}/comment")
def create_comment(
        snippet_id: int,
        request: Request,
        content: str = Form(...),
        db: Session = Depends(get_db)
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    new_comment = database.Comment(
        content=content,
        user_id=user.id,
        snippet_id=snippet_id
    )
    db.add(new_comment)
    db.commit()

    return RedirectResponse(url=f"/snippet/{snippet_id}", status_code=303)