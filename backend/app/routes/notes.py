from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Note, User
from app.services.auth_service import current_user

router = APIRouter()


class NoteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    course_id: int = Field(gt=0)
    content: str = Field(max_length=50000)


@router.post("/save")
def save_note(data: NoteCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    note = Note(user_id=user.id, course_id=data.course_id, content=data.content)
    db.add(note)
    db.commit()
    return {"message": "Note saved successfully", "id": note.id}


@router.get("/{course_id}")
def get_notes(course_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    notes = db.query(Note).filter_by(user_id=user.id, course_id=course_id).order_by(Note.id.desc())
    return [{"id": n.id, "course_id": n.course_id, "content": n.content} for n in notes]
