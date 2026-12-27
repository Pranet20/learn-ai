from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from pwdlib.hashers.bcrypt import BcryptHasher
from sqlalchemy.orm import Session

from app.config import JWT_SECRET
from app.database import get_db
from app.models import User, UserRole

passwords = PasswordHash((Argon2Hasher(), BcryptHasher()))
bearer = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def issue_token(user: User):
    expires = datetime.now(timezone.utc) + timedelta(hours=1)
    token = jwt.encode({"sub": str(user.id), "exp": expires}, JWT_SECRET, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}


def current_user(token: str = Depends(bearer), db: Session = Depends(get_db)):
    invalid = HTTPException(401, "Invalid or expired session", headers={"WWW-Authenticate": "Bearer"})
    try:
        claims = jwt.decode(token, JWT_SECRET, algorithms=["HS256"], options={"require": ["sub", "exp"]})
        user_id = int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise invalid from None
    user = db.get(User, user_id)
    if user is None:
        raise invalid
    return user


def require_admin(user: User = Depends(current_user)):
    if user.role != UserRole.ADMIN:
        raise HTTPException(403, "Administrator access required")
    return user
