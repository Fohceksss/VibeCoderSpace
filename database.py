from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime

DATABASE_URL = "sqlite:///./codeshare.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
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


class Snippet(Base):
    __tablename__ = "snippets"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    language = Column(String)
    code = Column(String)
    created_at = Column(DateTime, default=datetime.now)
    author_id = Column(Integer, ForeignKey("users.id"))

    author = relationship("User", back_populates="snippets")
    comments = relationship("Comment", back_populates="snippet", cascade="all, delete")
    likes = relationship("Like", back_populates="snippet", cascade="all, delete")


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


Base.metadata.create_all(bind=engine)