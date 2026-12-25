import json
import re
from typing import Optional

from auth import create_token, get_current_user, hash_password, verify_password
from database import get_db, init_db
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from llm_client import ask_llm
from prompts import notes_prompt, quiz_prompt, tutor_prompt
from pydantic import BaseModel

app = FastAPI(title="AI Tutor Full Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AuthReq(BaseModel):
    email: str
    password: str
    name: Optional[str] = None


class ChatReq(BaseModel):
    course_id: int
    message: str


class NotesReq(BaseModel):
    course_id: int
    topic: Optional[str] = None


class QuizReq(BaseModel):
    course_id: int
    num_questions: int = 3


class QuizSubmitReq(BaseModel):
    course_id: int
    score: int
    total: int


def _extract_json_object(raw_text: str) -> dict:
    cleaned = re.sub(r"<think>.*?</think>", "", raw_text or "", flags=re.S).strip()
    if cleaned.startswith("```"):
        cleaned = (
            cleaned.removeprefix("```json")
            .removeprefix("```")
            .removesuffix("```")
            .strip()
        )

    match = re.search(r"\{.*\}", cleaned, re.S)
    candidate = match.group(0) if match else cleaned

    # Trailing commas काढण्याचा सुरक्षित प्रयत्न
    candidate = re.sub(r",\s*([}\]])", r"\1", candidate)
    return json.loads(candidate)


@app.on_event("startup")
def startup():
    init_db()


@app.post("/api/auth/signup")
def signup(req: AuthReq):
    conn = get_db()
    existing = conn.execute(
        "SELECT id FROM users WHERE email = ?", (req.email,)
    ).fetchone()
    if existing:
        conn.close()
        raise HTTPException(status_code=400, detail="Email आधीच नोंदवलेला आहे.")

    pw_hash = hash_password(req.password)
    cur = conn.execute(
        "INSERT INTO users (email, password_hash, name) VALUES (?, ?, ?)",
        (req.email, pw_hash, req.name or req.email.split("@")[0]),
    )
    conn.commit()
    user_id = cur.lastrowid
    conn.close()
    return {"token": create_token({"sub": str(user_id), "email": req.email})}


@app.post("/api/auth/login")
def login(req: AuthReq):
    conn = get_db()
    user = conn.execute(
        "SELECT id, email, password_hash, name FROM users WHERE email = ?",
        (req.email,),
    ).fetchone()
    conn.close()
    if not user or not verify_password(req.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials.")
    return {
            "token": create_token(user["id"], user["email"]),
            "name": user["name"],
        }


@app.get("/api/courses")
def list_courses(user=Depends(get_current_user)):
    conn = get_db()
    rows = conn.execute("SELECT id, title, syllabus_text FROM courses").fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.post("/api/tutor")
def tutor_chat(req: ChatReq, user=Depends(get_current_user)):
    conn = get_db()
    course = conn.execute(
        "SELECT id, title, syllabus_text FROM courses WHERE id = ?",
        (req.course_id,),
    ).fetchone()
    conn.close()
    if not course:
        raise HTTPException(status_code=404, detail="Course सापडला नाही.")

    reply = ask_llm(
        tutor_prompt(course["title"], course["syllabus_text"], req.message),
        expect_json=False,
    )
    return {"course": course["title"], "reply": reply}


@app.post("/api/notes")
def generate_notes(req: NotesReq, user=Depends(get_current_user)):
    conn = get_db()
    course = conn.execute(
        "SELECT id, title, syllabus_text FROM courses WHERE id = ?",
        (req.course_id,),
    ).fetchone()
    conn.close()
    if not course:
        raise HTTPException(status_code=404, detail="Course सापडला नाही.")

    notes = ask_llm(
        notes_prompt(course["title"], course["syllabus_text"], req.topic),
        expect_json=False,
    )
    return {"course": course["title"], "notes": notes}


@app.post("/api/quiz")
def generate_quiz(req: QuizReq, user=Depends(get_current_user)):
    conn = get_db()
    course = conn.execute(
        "SELECT id, title, syllabus_text FROM courses WHERE id = ?",
        (req.course_id,),
    ).fetchone()
    conn.close()
    if not course:
        raise HTTPException(status_code=404, detail="Course सापडला नाही.")

    raw = ask_llm(
        quiz_prompt(course["title"], course["syllabus_text"], req.num_questions),
        expect_json=True,
    )

    try:
        data = _extract_json_object(raw)
        questions = data.get("questions", [])
        if not isinstance(questions, list) or not questions:
            raise ValueError("Empty questions list")
    except Exception as exc:
        print("RAW QUIZ OUTPUT:", raw[:800], "| ERR:", exc)
        questions = [
            {
                "question": f"{course['title']} - Key concept question {i + 1}",
                "options": ["Option A", "Option B", "Option C", "Option D"],
                "answer": "Option A",
            }
            for i in range(max(1, req.num_questions))
        ]

    return {"course": course["title"], "quiz": questions}


@app.post("/api/quiz/submit")
def submit_quiz(req: QuizSubmitReq, user=Depends(get_current_user)):
    user_id = user["id"] if isinstance(user, dict) else getattr(user, "id", user)
    conn = get_db()
    conn.execute(
        "INSERT INTO quiz_results (user_id, course_id, score, total) VALUES (?, ?, ?, ?)",
        (user_id, req.course_id, req.score, req.total),
    )
    conn.commit()
    conn.close()
    return {"status": "saved", "score": req.score, "total": req.total}


@app.get("/api/dashboard")
def get_dashboard(user=Depends(get_current_user)):
    user_id = user["id"] if isinstance(user, dict) else getattr(user, "id", user)
    conn = get_db()
    rows = conn.execute(
        """
        SELECT id, course_id, score, total
        FROM quiz_results
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 10
        """,
        (user_id,),
    ).fetchall()
    conn.close()
    recent = [dict(r) for r in rows]
    return {
        "quizzes_taken": len(recent),
        "recent_quizzes": recent,
    }