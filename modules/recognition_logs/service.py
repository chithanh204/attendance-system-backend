from datetime import date

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from modules.employees import repository as employees_repository
from modules.recognition_logs import repository
from modules.admin.schemas import RecognitionLogItemResponse
from storage.image_store import build_image_url


async def list_recognition_logs(
    db: AsyncSession,
    date_value: date | None = None,
    camera_id: int | None = None,
    employee_id: int | None = None,
    result_label: str | None = None,
    final_label: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = 100,
) -> list[RecognitionLogItemResponse]:
    """Lay danh sach recognition log theo cac bo loc de admin xem log tong quat hoac log trong ngay."""
    rows = await repository.list_recognition_logs(
        db=db,
        date_value=date_value,
        camera_id=camera_id,
        employee_id=employee_id,
        result_label=result_label,
        final_label=final_label,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
    )
    return [_build_recognition_log_response(log_entry, employee_name) for log_entry, employee_name in rows]


async def list_employee_recognition_logs(
    db: AsyncSession,
    emp_id: int,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = 100,
) -> list[RecognitionLogItemResponse]:
    """Lay lich su recognition log cua rieng mot nhan vien cho tab History ben admin."""
    employee = await employees_repository.get_employee_record(db, emp_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Khong tim thay nhan vien")

    return await list_recognition_logs(
        db=db,
        employee_id=emp_id,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
    )


def _build_recognition_log_response(
    log_entry,
    employee_name: str | None,
) -> RecognitionLogItemResponse:
    """Doi ORM recognition log thanh response gon de FE dung cho bang log va lich su."""
    return RecognitionLogItemResponse(
        id=log_entry.id,
        camera_id=log_entry.camera_id,
        captured_at=log_entry.captured_at,
        face_image_path=log_entry.face_image_path,
        face_image_url=build_image_url(log_entry.face_image_path),
        result_label=log_entry.result_label,
        top_score=log_entry.top_score,
        employee_id=log_entry.employee_id,
        employee_name=employee_name,
        final_label=log_entry.final_label,
        resolved_at=log_entry.resolved_at,
    )
