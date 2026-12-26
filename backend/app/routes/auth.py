from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import (
    check_auth_rate_limit,
    clear_auth_failures,
    create_access_token,
    get_current_user,
    hash_password,
    record_auth_failure,
    verify_dummy_password,
    verify_password,
)
from app.database import get_db
from app.models import User
from app.schemas import LoginRequest, LoginResponse, RegisterRequest, UserResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
def register(data: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    check_auth_rate_limit(request, "register", data.email)
    existing = db.scalar(select(User).where(User.email == data.email))
    if existing is not None:
        record_auth_failure(request, "register", data.email)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="این ایمیل قبلاً ثبت شده است",
        )
    user = User(
        name=data.name,
        email=data.email,
        password_hash=hash_password(data.password),
        role="user",
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        record_auth_failure(request, "register", data.email)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="این ایمیل قبلاً ثبت شده است",
        )
    clear_auth_failures(request, "register", data.email)
    db.refresh(user)
    return user


@router.post("/login", response_model=LoginResponse)
def login(data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    check_auth_rate_limit(request, "login", data.email)
    try:
        user = db.scalar(select(User).where(User.email == data.email))
    except LookupError:
        user = None
    if user is None:
        verify_dummy_password(data.password)
        record_auth_failure(request, "login", data.email)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="ایمیل یا رمز عبور اشتباه است",
        )
    if not verify_password(data.password, user.password_hash):
        record_auth_failure(request, "login", data.email)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="ایمیل یا رمز عبور اشتباه است",
        )
    clear_auth_failures(request, "login", data.email)
    return {
        "access_token": create_access_token(user),
        "token_type": "bearer",
        "user": user,
    }


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return current_user
