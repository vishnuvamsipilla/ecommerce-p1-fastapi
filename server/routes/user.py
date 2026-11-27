from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from config.db import get_db
from config.settings import settings
from helpers.auth import (
    CurrentUser,
    create_access_token,
    hash_password,
    verify_password,
)
from modals.user import User
from schemas.user import (
    LoginResponse,
    LogiRequest,
    UserCreate,
    UserResponse,
)

user_router = APIRouter()


@user_router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_user(user: UserCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(
        select(User).where(
            func.lower(User.user_name) == user.user_name.lower(),
        ),
    )

    existing_user = result.scalars().first()

    # here i commed since globa error handler is going to check db error errors like unique key
    # if existing_user:
    #     raise HTTPException(
    #         status_code=status.HTTP_400_BAD_REQUEST,
    #         detail="Username already exists",
    #     )
    # result = await db.execute(
    #     select(User).where(func.lower(User.email) == user.email.lower()),
    # )
    # existing_email = result.scalars().first()
    # if existing_email:
    #     raise HTTPException(
    #         status_code=status.HTTP_400_BAD_REQUEST,
    #         detail="Email already registered",
    #     )

    new_user = User(
        user_name=user.user_name,
        email=user.email.lower(),
        role=user.role,
        # password_hash=hash_password(user.password),
        password=hash_password(user.password),
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user


@user_router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    userCredentials = form_data
    result = await db.execute(
        select(User).where(func.lower(User.email) == userCredentials.username.lower())
    )
    user = result.scalars().first()

    # Verify user exists and password is correct
    # Don't reveal which one failed (security best practice)

    if not user or not verify_password(userCredentials.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Create access token with user id as subject
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        # The frontend reads `role` from the token payload to pick the redirect
        data={"sub": str(user.id), "role": user.role.lower()},
        expires_delta=access_token_expires,
    )

    return LoginResponse(access_token=access_token, token_type="bearer")


@user_router.get(
    "/user",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
)
async def get_user(current_user: CurrentUser):
    return current_user
