from sqlalchemy import create_engine, Column, Integer, String, Text, ForeignKey, DateTime
from sqlalchemy.orm import sessionmaker, declarative_base, relationship
from datetime import datetime

SQLALCHEMY_DATABASE_URL = "sqlite:///./codeshare.db"

engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    password_hash = Column(String)

    # Один юзер має багато сніпетів
    snippets = relationship("Snippet", back_populates="author")


class Snippet(Base):
    __tablename__ = "snippets"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String)
    code = Column(Text)
    language = Column(String)
    created_at = Column(DateTime, default=datetime.now)

    # Сніпет належить одному юзеру
    user_id = Column(Integer, ForeignKey("users.id"))
    author = relationship("User", back_populates="snippets")


Base.metadata.create_all(bind=engine)