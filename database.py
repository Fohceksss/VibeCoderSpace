from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, DateTime, Text, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "sqlite:///./codeshare.db"  # fallback для локальної розробки
)

# Render дає URL що починається з postgres:// але SQLAlchemy потребує postgresql://
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(
    DATABASE_URL,
    # connect_args потрібен тільки для SQLite
    **({"connect_args": {"check_same_thread": False}} if DATABASE_URL.startswith("sqlite") else {})
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    password_hash = Column(String)

    snippets = relationship("Snippet", back_populates="author")
    comments = relationship("Comment", back_populates="author")
    likes = relationship("Like", back_populates="user")
    saved = relationship("SavedSnippet", back_populates="user")
    sent_messages = relationship("Message", foreign_keys="Message.sender_id", back_populates="sender")
    received_messages = relationship("Message", foreign_keys="Message.receiver_id", back_populates="receiver")


class Snippet(Base):
    __tablename__ = "snippets"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    language = Column(String)
    code = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    author_id = Column(Integer, ForeignKey("users.id"))

    author = relationship("User", back_populates="snippets")
    comments = relationship("Comment", back_populates="snippet", cascade="all, delete")
    likes = relationship("Like", back_populates="snippet", cascade="all, delete")
    saved_by = relationship("SavedSnippet", back_populates="snippet", cascade="all, delete")


class Comment(Base):
    __tablename__ = "comments"
    id = Column(Integer, primary_key=True, index=True)
    content = Column(String)
    created_at = Column(DateTime, default=datetime.now)

    user_id = Column(Integer, ForeignKey("users.id"))
    snippet_id = Column(Integer, ForeignKey("snippets.id"))

    author = relationship("User", back_populates="comments")
    snippet = relationship("Snippet", back_populates="comments")


class Like(Base):
    __tablename__ = "likes"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    snippet_id = Column(Integer, ForeignKey("snippets.id"))

    user = relationship("User", back_populates="likes")
    snippet = relationship("Snippet", back_populates="likes")


class SavedSnippet(Base):
    __tablename__ = "saved_snippets"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    snippet_id = Column(Integer, ForeignKey("snippets.id"))
    saved_at = Column(DateTime, default=datetime.now)

    __table_args__ = (UniqueConstraint("user_id", "snippet_id", name="uq_user_snippet"),)

    user = relationship("User", back_populates="saved")
    snippet = relationship("Snippet", back_populates="saved_by")


class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, index=True)
    content = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    sender_id = Column(Integer, ForeignKey("users.id"))
    receiver_id = Column(Integer, ForeignKey("users.id"))

    sender = relationship("User", foreign_keys=[sender_id], back_populates="sent_messages")
    receiver = relationship("User", foreign_keys=[receiver_id], back_populates="received_messages")


Base.metadata.create_all(bind=engine)