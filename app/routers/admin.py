from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.schemas import UserCreate, UserOut
from app.crud import create_user, get_user_by_email, get_users_by_role
from app.auth import require_role
from app.models import User

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/hr", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_hr_account(
    user: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    db_user = get_user_by_email(db, user.email)
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    return create_user(db, user, role="hr")


@router.get("/hrs", response_model=List[UserOut])
def list_hrs(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    return get_users_by_role(db, "hr")
