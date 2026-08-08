from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from api.deps import require_roles
from infrastructure.database.session import get_db
from modules.admin.schemas import RecognitionLogItemResponse
from modules.recognition_logs import service

router = APIRouter()


@router.get("/recognition-logs", response_model=list[RecognitionLogItemResponse])
async def get_recognition_logs(
    date_value: date | None = Query(default=None, alias="date"),
    camera_id: int | None = None,
    employee_id: int | None = None,
    result_label: str | None = None,
    final_label: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    _current_user=Depends(require_roles("admin", "reviewer")),
):
    return await service.list_recognition_logs(
        db=db,
        date_value=date_value,
        camera_id=camera_id,
        employee_id=employee_id,
        result_label=result_label,
        final_label=final_label,
        limit=limit,
    )
