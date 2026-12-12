from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    messages = relationship("Message", back_populates="user")

class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    sender = Column(String(50), nullable=False)  # 'user' или 'ai'
    message_type = Column(String(20), nullable=False)  # 'text' или 'voice'
    content = Column(Text, nullable=False)  # Текст или транскрибация голоса
    s3_audio_url = Column(String(512), nullable=True)  # Ссылка на файл в S3
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="messages")
