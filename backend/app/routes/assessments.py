import json
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.services.auth_service import current_user

router = APIRouter()


class QuizResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    subject: Literal["Mathematics", "Physics", "Chemistry", "Literature"]
    score: int = Field(ge=0, le=100, strict=True)


@router.post("/submit")
def submit_assessment(result: QuizResult, user: User = Depends(current_user), db: Session = Depends(get_db)):
    scores = json.loads(user.subjects or "{}")
    scores[result.subject] = result.score
    user.subjects = json.dumps(scores)
    db.commit()
    return {"message": "Score updated", "new_stats": scores}
