import json
from datetime import date, time

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import StudyState, User
from app.services.auth_service import current_user, passwords

router = APIRouter()


class Event(BaseModel):
    id: int
    title: str = Field(min_length=1, max_length=300)
    date: date
    time: time
    type: str = Field(max_length=80)


class Changes(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
    name: str | None = Field(None, min_length=1, max_length=100)
    events: list[Event] | None = Field(None, max_length=1000)
    peers: list[str] | None = Field(None, max_length=500)
    notifications: bool | None = None
    discovery: bool | None = None
    reminders: bool | None = None
    avatar: str | None = Field(None, max_length=2800000, pattern=r"^data:image/(png|jpeg|gif);base64,[a-zA-Z0-9+/]+=*$")
    current_password: str | None = Field(None, max_length=128)
    new_password: str | None = Field(None, min_length=12, max_length=128)


@router.get("/me")
def profile(user: User = Depends(current_user), db: Session = Depends(get_db)):
    state = db.get(StudyState, user.id)
    return {"id": user.id, "name": user.name, "email": user.email,
            "role": user.role.value, "subjects": user.subjects,
            "events": json.loads(state.events) if state else [],
            "peers": json.loads(state.peers) if state else [],
            "reminders": bool(state and state.reminders),
            "discovery": not state or bool(state.discovery),
            "notifications": not state or bool(state.notifications),
            "avatar": state.avatar if state else None}


@router.patch("/me")
def update(data: Changes, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if data.new_password is not None or data.current_password is not None:
        if not data.new_password or not data.current_password or not passwords.verify(data.current_password, user.password):
            raise HTTPException(400, "Check your current and new passwords")
        user.password = passwords.hash(data.new_password)
    if data.name is not None:
        if not data.name.strip():
            raise HTTPException(422, "Name is required")
        user.name = data.name.strip()
    state = db.get(StudyState, user.id) or StudyState(user_id=user.id)
    for key in ("events", "peers", "notifications", "reminders", "discovery", "avatar"):
        value = getattr(data, key)
        if value is None:
            continue
        if key == "events":
            value = json.dumps([{**e.model_dump(mode="json"), "time": e.time.strftime("%H:%M")} for e in value])
        elif key == "peers":
            value = json.dumps(value)
        setattr(state, key, value)
    db.add(state)
    db.commit()
    return {"saved": True}
