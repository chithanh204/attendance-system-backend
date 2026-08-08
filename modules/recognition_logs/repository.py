from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.models import Employee, RecognitionLog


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
) -> list[tuple[RecognitionLog, str | None]]:
    query = (
        select(RecognitionLog, Employee.full_name)
        .outerjoin(Employee, Employee.id == RecognitionLog.employee_id)
        .order_by(RecognitionLog.captured_at.desc(), RecognitionLog.id.desc())
        .limit(limit)
    )

    conditions = []
    if date_value:
        start_dt, end_dt = _build_day_range(date_value)
        conditions.extend([RecognitionLog.captured_at >= start_dt, RecognitionLog.captured_at < end_dt])
    if date_from:
        start_dt, _ = _build_day_range(date_from)
        conditions.append(RecognitionLog.captured_at >= start_dt)
    if date_to:
        _, end_dt = _build_day_range(date_to)
        conditions.append(RecognitionLog.captured_at < end_dt)
    if camera_id is not None:
        conditions.append(RecognitionLog.camera_id == camera_id)
    if employee_id is not None:
        conditions.append(RecognitionLog.employee_id == employee_id)
    if result_label:
        conditions.append(RecognitionLog.result_label == result_label)
    if final_label:
        conditions.append(RecognitionLog.final_label == final_label)

    if conditions:
        query = query.where(*conditions)

    result = await db.execute(query)
    return list(result.all())


def _build_day_range(target_date: date) -> tuple[datetime, datetime]:
    start_dt = datetime.combine(target_date, time.min)
    end_dt = start_dt + timedelta(days=1)
    return start_dt, end_dt
