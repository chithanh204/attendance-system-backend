from datetime import date, datetime, time, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.models import Camera, Employee, Meeting, MeetingParticipant


async def get_meeting_record(db: AsyncSession, meeting_id: int) -> Meeting | None:
    query = select(Meeting).where(Meeting.id == meeting_id)
    result = await db.execute(query)
    return result.scalar_one_or_none()


async def list_meeting_records(
    db: AsyncSession,
    date_from: date | None = None,
    date_to: date | None = None,
    status: str | None = None,
) -> list[tuple[Meeting, int]]:
    query = (
        select(Meeting, func.count(MeetingParticipant.id))
        .outerjoin(MeetingParticipant, MeetingParticipant.meeting_id == Meeting.id)
        .group_by(Meeting.id)
        .order_by(Meeting.scheduled_start.desc(), Meeting.id.desc())
    )

    conditions = []
    if date_from:
        start_dt, _ = _build_day_range(date_from)
        conditions.append(Meeting.scheduled_start >= start_dt)
    if date_to:
        _, end_dt = _build_day_range(date_to)
        conditions.append(Meeting.scheduled_start < end_dt)
    if status:
        conditions.append(Meeting.status == status)
    if conditions:
        query = query.where(*conditions)

    result = await db.execute(query)
    return list(result.all())


async def list_meeting_participants(
    db: AsyncSession,
    meeting_id: int,
) -> list[tuple[MeetingParticipant, str | None]]:
    query = (
        select(MeetingParticipant, Employee.full_name)
        .join(Employee, Employee.id == MeetingParticipant.employee_id)
        .where(MeetingParticipant.meeting_id == meeting_id)
        .order_by(MeetingParticipant.id.asc())
    )
    result = await db.execute(query)
    return list(result.all())


async def get_meeting_participant(
    db: AsyncSession,
    meeting_id: int,
    employee_id: int,
) -> MeetingParticipant | None:
    query = select(MeetingParticipant).where(
        MeetingParticipant.meeting_id == meeting_id,
        MeetingParticipant.employee_id == employee_id,
    )
    result = await db.execute(query)
    return result.scalar_one_or_none()


async def create_meeting_record(
    db: AsyncSession,
    title: str,
    description: str | None,
    scheduled_start: datetime,
    scheduled_end: datetime | None,
    location: str | None,
    camera_id: int | None,
    created_by: int,
) -> Meeting:
    meeting = Meeting(
        title=title,
        description=description,
        scheduled_start=scheduled_start,
        scheduled_end=scheduled_end,
        location=location,
        camera_id=camera_id,
        created_by=created_by,
        status="scheduled",
    )
    db.add(meeting)
    await db.flush()
    return meeting


async def create_meeting_participants(
    db: AsyncSession,
    meeting_id: int,
    employee_ids: list[int],
) -> list[MeetingParticipant]:
    participants: list[MeetingParticipant] = []
    for employee_id in employee_ids:
        participant = MeetingParticipant(
            meeting_id=meeting_id,
            employee_id=employee_id,
            status="invited",
        )
        db.add(participant)
        participants.append(participant)
    await db.flush()
    return participants


async def delete_meeting_participant(
    db: AsyncSession,
    meeting_id: int,
    employee_id: int,
) -> None:
    await db.execute(
        delete(MeetingParticipant).where(
            MeetingParticipant.meeting_id == meeting_id,
            MeetingParticipant.employee_id == employee_id,
        )
    )


async def list_existing_employee_ids(
    db: AsyncSession,
    employee_ids: list[int],
) -> set[int]:
    if not employee_ids:
        return set()
    query = select(Employee.id).where(Employee.id.in_(employee_ids))
    result = await db.execute(query)
    return {row[0] for row in result.all()}


async def get_camera_record(db: AsyncSession, camera_id: int) -> Camera | None:
    query = select(Camera).where(Camera.id == camera_id)
    result = await db.execute(query)
    return result.scalar_one_or_none()


def _build_day_range(target_date: date) -> tuple[datetime, datetime]:
    start_dt = datetime.combine(target_date, time.min)
    end_dt = start_dt + timedelta(days=1)
    return start_dt, end_dt
