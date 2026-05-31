import os
import re

import firebase_admin
from fastapi import FastAPI, HTTPException
from firebase_admin import credentials, firestore
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

if not firebase_admin._apps:
    cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

    if cred_path:
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)
    else:
        firebase_admin.initialize_app()

db = firestore.client()
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

def make_document_id(project: str, user_key: str) -> str:
    return f"{project}:{user_key}".replace("/", "_")


class FeedbackRequest(BaseModel):
    project: str
    userKey: str
    email: str
    rating: int = Field(ge=1, le=5)
    positive: str | None = None
    improvement: str | None = None

@app.post("/api/feedback")
async def save_feedback(request: FeedbackRequest):
    email = request.email.strip()
    if not email:
        raise HTTPException(status_code=400, detail="이메일을 입력해주세요.")

    if not EMAIL_PATTERN.match(email):
        raise HTTPException(status_code=400, detail="이메일 형식을 확인해주세요.")

    document_id = make_document_id(request.project, request.userKey)
    doc_ref = db.collection("feedbacks").document(document_id)

    feedback = {
        "project": request.project,
        "userKey": request.userKey,
        "email": email,
        "rating": request.rating,
        "positive": request.positive,
        "improvement": request.improvement,
        "status": "new",
        "updatedAt": firestore.SERVER_TIMESTAMP
    }

    snapshot = doc_ref.get()
    if not snapshot.exists:
        feedback["createdAt"] = firestore.SERVER_TIMESTAMP

    doc_ref.set(feedback, merge=True)

    return {
        "message": "피드백이 저장되었습니다.",
        "id": document_id
    }

@app.get("/api/feedback")
async def get_feedback(project: str, userKey: str):
    document_id = make_document_id(project, userKey)
    snapshot = db.collection("feedbacks").document(document_id).get()

    if not snapshot.exists:
        raise HTTPException(status_code=404, detail="저장된 피드백이 없습니다.")

    feedback = snapshot.to_dict()
    return {
        "project": feedback.get("project"),
        "userKey": feedback.get("userKey"),
        "email": feedback.get("email"),
        "rating": feedback.get("rating"),
        "positive": feedback.get("positive"),
        "improvement": feedback.get("improvement"),
        "status": feedback.get("status")
    }
