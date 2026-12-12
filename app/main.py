import os
import uuid
import boto3
from fastapi import FastAPI, Depends, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from sqlalchemy.orm import Session
from groq import Groq
from dotenv import load_dotenv

import models
from database import engine, get_db

load_dotenv()
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Voice & Text Chat DevOps Project")
templates = Jinja2Templates(directory="templates")

groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

AWS_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
S3_BUCKET = os.getenv("S3_BUCKET_NAME")

def upload_to_s3(file_bytes: bytes, filename: str, content_type: str) -> str:
    if not AWS_ACCESS_KEY or AWS_ACCESS_KEY == "пока_пусто":
        return f"local-mock://{filename}"

    s3_client = boto3.client(
        "s3",
        aws_access_key_id=AWS_ACCESS_KEY,
        aws_secret_access_key=AWS_SECRET_KEY,
        region_name=AWS_REGION,
    )
    s3_key = f"voice_messages/{filename}"
    s3_client.put_object(
        Bucket=S3_BUCKET,
        Key=s3_key,
        Body=file_bytes,
        ContentType=content_type,
    )
    domain = "amazon" + "aws.com"
    return f"https://{S3_BUCKET}.s3.{AWS_REGION}.{domain}/{s3_key}"

def ask_llm(prompt: str) -> str:
    chat_completion = groq_client.chat.completions.create(
        messages=[
            {"role": "system", "content": "Ты полезный ИИ-ассистент. Отвечай кратко и по делу."},
            {"role": "user", "content": prompt},
        ],
        model="openai/gpt-oss-120b",
    )
    return chat_completion.choices[0].message.content

@app.get("/", response_class=HTMLResponse)
async def get_chat_page(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")

@app.post("/api/login")
async def login_user(email: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == email).first()
    if not user:
        user = models.User(email=email)
        db.add(user)
        db.commit()
        db.refresh(user)

    history = (
        db.query(models.Message)
        .filter(models.Message.user_id == user.id)
        .order_by(models.Message.created_at.asc())
        .all()
    )
    return {
        "user_id": user.id,
        "email": user.email,
        "history": [
            {
                "sender": msg.sender,
                "type": msg.message_type,
                "content": msg.content,
                "s3_url": msg.s3_audio_url,
            }
            for msg in history
        ],
    }

@app.post("/api/chat/text")
async def chat_text(
    user_id: int = Form(...),
    message: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    user_msg = models.Message(
        user_id=user.id,
        sender="user",
        message_type="text",
        content=message,
    )
    db.add(user_msg)
    db.commit()

    ai_reply = ask_llm(message)

    ai_msg = models.Message(
        user_id=user.id,
        sender="ai",
        message_type="text",
        content=ai_reply,
    )
    db.add(ai_msg)
    db.commit()

    return {"user_text": message, "ai_reply": ai_reply}

@app.post("/api/chat/voice")
async def chat_voice(
    user_id: int = Form(...),
    audio: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    audio_bytes = await audio.read()
    unique_filename = f"{user.id}_{uuid.uuid4().hex}.webm"

    s3_url = upload_to_s3(audio_bytes, unique_filename, audio.content_type or "audio/webm")

    transcription = groq_client.audio.transcriptions.create(
        file=(unique_filename, audio_bytes),
        model="whisper-large-v3-turbo",
    )
    transcribed_text = transcription.text

    user_msg = models.Message(
        user_id=user.id,
        sender="user",
        message_type="voice",
        content=transcribed_text,
        s3_audio_url=s3_url,
    )
    db.add(user_msg)
    db.commit()

    ai_reply = ask_llm(transcribed_text)
    ai_msg = models.Message(
        user_id=user.id,
        sender="ai",
        message_type="text",
        content=ai_reply,
    )
    db.add(ai_msg)
    db.commit()

    return {
        "transcribed_text": transcribed_text,
        "s3_url": s3_url,
        "ai_reply": ai_reply,
    }
