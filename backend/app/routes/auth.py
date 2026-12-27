from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, UserRole
from app.services.auth_service import issue_token, passwords

router = APIRouter()


class Registration(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)

    @field_validator("name", mode="before")
    @classmethod
    def trim_name(cls, value):
        return value.strip() if isinstance(value, str) else value


@router.post("/register", status_code=201)
def register(data: Registration, db: Session = Depends(get_db)):
    email = data.email.lower()
    conflict = HTTPException(409, "Email already registered")
    if db.query(User).filter(func.lower(User.email) == email).first():
        raise conflict
    user = User(name=data.name, email=email, password=passwords.hash(data.password), role=UserRole.STUDENT)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise conflict from None
    return issue_token(user)


@router.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(func.lower(User.email) == form.username.strip().lower()).first()
    if not user or not passwords.verify(form.password, user.password):
        raise HTTPException(401, "Invalid email or password")
    return issue_token(user)
