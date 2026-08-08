from fastapi import APIRouter, Depends, File, Query, UploadFile, Form
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import get_current_user
from infrastructure.database.models import User
from infrastructure.database.session import get_db
from modules.me import service
from modules.me.schemas import (
    MyPasswordUpdateRequest,
    MyProfileResponse,
    MyRecognitionLogItemResponse,
    SelfActionResponse,
)

router = APIRouter()


@router.get("/profile", response_model=MyProfileResponse)
async def get_my_profile(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await service.get_my_profile(db=db, current_user=current_user)


@router.patch("/profile", response_model=MyProfileResponse)
async def update_my_profile(
    full_name: str | None = Form(default=None),
    email: str | None = Form(default=None),
    avatar: UploadFile | None = File(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await service.update_my_profile(
        db=db,
        current_user=current_user,
        full_name=full_name,
        email=email,
        avatar=avatar,
    )


@router.patch("/password", response_model=SelfActionResponse)
async def update_my_password(
    payload: MyPasswordUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await service.update_my_password(
        db=db,
        current_user=current_user,
        payload=payload,
    )


@router.get("/recognition-logs/today", response_model=list[MyRecognitionLogItemResponse])
async def get_my_recognition_logs_today(
    limit: int = Query(default=100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await service.list_my_recognition_logs_today(
        db=db,
        current_user=current_user,
        limit=limit,
    )
