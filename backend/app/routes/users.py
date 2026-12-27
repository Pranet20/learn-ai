from fastapi import APIRouter, Depends

from app.models import User
from app.services.auth_service import current_user

router = APIRouter()


@router.get("/me")
def profile(user: User = Depends(current_user)):
    return {"id": user.id, "name": user.name, "email": user.email,
            "role": user.role.value, "subjects": user.subjects}
