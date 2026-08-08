from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.models import Meeting, User
from modules.meetings import repository
from modules.meetings.schemas import (
    MeetingActionResponse,
    MeetingAttendanceResponse,
    MeetingCreateRequest,
    MeetingDetailResponse,
    MeetingListItemResponse,
    MeetingParticipantResponse,
    MeetingUpdateRequest,
)

ALLOWED_STATUSES = {"scheduled", "in_progress", "completed", "cancelled"}


async def list_meetings(
    db: AsyncSession,
    date_from=None,
    date_to=None,
    status: str | None = None,
) -> list[MeetingListItemResponse]:
    rows = await repository.list_meeting_records(
        db=db,
        date_from=date_from,
        date_to=date_to,
        status=status,
    )
    return [
        MeetingListItemResponse(
            id=meeting.id,
            title=meeting.title,
            scheduled_start=meeting.scheduled_start,
            scheduled_end=meeting.scheduled_end,
            location=meeting.location,
            camera_id=meeting.camera_id,
            status=meeting.status,
            participant_count=int(participant_count),
            created_by=meeting.created_by,
            created_at=meeting.created_at,
            updated_at=meeting.updated_at,
        )
        for meeting, participant_count in rows
    ]


async def get_meeting_detail(
    db: AsyncSession,
    meeting_id: int,
) -> MeetingDetailResponse:
    meeting = await _get_meeting_or_404(db=db, meeting_id=meeting_id)
    participants = await _list_participants(db=db, meeting_id=meeting_id)
    return _build_meeting_detail_response(meeting=meeting, participants=participants)


async def create_meeting(
    db: AsyncSession,
    payload: MeetingCreateRequest,
    current_user: User,
) -> MeetingDetailResponse:
    _validate_schedule(payload.scheduled_start, payload.scheduled_end)
    if payload.camera_id is not None:
        await _ensure_camera_exists(db=db, camera_id=payload.camera_id)

    meeting = await repository.create_meeting_record(
        db=db,
        title=payload.title,
        description=payload.description,
        scheduled_start=payload.scheduled_start,
        scheduled_end=payload.scheduled_end,
        location=payload.location,
        camera_id=payload.camera_id,
        created_by=current_user.id,
    )
    await db.commit()
    await db.refresh(meeting)
    return _build_meeting_detail_response(meeting=meeting, participants=[])


async def update_meeting(
    db: AsyncSession,
    meeting_id: int,
    payload: MeetingUpdateRequest,
) -> MeetingDetailResponse:
    meeting = await _get_meeting_or_404(db=db, meeting_id=meeting_id)

    if payload.status:
        _ensure_status(payload.status)
        meeting.status = payload.status

    if payload.title is not None:
        meeting.title = payload.title
    if payload.description is not None:
        meeting.description = payload.description
    if payload.scheduled_start is not None:
        meeting.scheduled_start = payload.scheduled_start
    if payload.scheduled_end is not None:
        meeting.scheduled_end = payload.scheduled_end
    if payload.actual_start is not None:
        meeting.actual_start = payload.actual_start
    if payload.actual_end is not None:
        meeting.actual_end = payload.actual_end
    if payload.location is not None:
        meeting.location = payload.location
    if payload.camera_id is not None:
        await _ensure_camera_exists(db=db, camera_id=payload.camera_id)
        meeting.camera_id = payload.camera_id

    _validate_schedule(meeting.scheduled_start, meeting.scheduled_end)

    await db.commit()
    await db.refresh(meeting)
    participants = await _list_participants(db=db, meeting_id=meeting.id)
    return _build_meeting_detail_response(meeting=meeting, participants=participants)


async def cancel_meeting(db: AsyncSession, meeting_id: int) -> MeetingActionResponse:
    meeting = await _get_meeting_or_404(db=db, meeting_id=meeting_id)
    meeting.status = "cancelled"
    await db.commit()
    return MeetingActionResponse(success=True, message="Da huy cuoc hop")


async def add_participants(
    db: AsyncSession,
    meeting_id: int,
    employee_ids: list[int],
) -> MeetingActionResponse:
    await _get_meeting_or_404(db=db, meeting_id=meeting_id)
    clean_ids = sorted({emp_id for emp_id in employee_ids if emp_id is not None})
    if not clean_ids:
        raise HTTPException(status_code=400, detail="Danh sach nguoi tham gia dang rong")

    existing_ids = await repository.list_existing_employee_ids(db=db, employee_ids=clean_ids)
    missing_ids = [emp_id for emp_id in clean_ids if emp_id not in existing_ids]
    if missing_ids:
        raise HTTPException(status_code=400, detail="Co nhan vien khong ton tai")

    created_ids = []
    for emp_id in clean_ids:
        existing = await repository.get_meeting_participant(db=db, meeting_id=meeting_id, employee_id=emp_id)
        if existing:
            continue
        created_ids.append(emp_id)

    if created_ids:
        await repository.create_meeting_participants(db=db, meeting_id=meeting_id, employee_ids=created_ids)
        await db.commit()

    return MeetingActionResponse(success=True, message="Da cap nhat danh sach tham gia")


async def remove_participant(
    db: AsyncSession,
    meeting_id: int,
    employee_id: int,
) -> MeetingActionResponse:
    await _get_meeting_or_404(db=db, meeting_id=meeting_id)
    await repository.delete_meeting_participant(db=db, meeting_id=meeting_id, employee_id=employee_id)
    await db.commit()
    return MeetingActionResponse(success=True, message="Da xoa nguoi tham gia")


async def get_meeting_attendance(
    db: AsyncSession,
    meeting_id: int,
) -> MeetingAttendanceResponse:
    await _get_meeting_or_404(db=db, meeting_id=meeting_id)
    participants = await _list_participants(db=db, meeting_id=meeting_id)

    total = len(participants)
    present_count = sum(1 for item in participants if item.status == "present")
    absent_count = sum(1 for item in participants if item.status == "absent")
    excused_count = sum(1 for item in participants if item.status == "excused")
    invited_count = sum(1 for item in participants if item.status == "invited")

    return MeetingAttendanceResponse(
        meeting_id=meeting_id,
        total_participants=total,
        present_count=present_count,
        absent_count=absent_count,
        excused_count=excused_count,
        invited_count=invited_count,
        participants=participants,
    )


def _build_meeting_detail_response(
    meeting: Meeting,
    participants: list[MeetingParticipantResponse],
) -> MeetingDetailResponse:
    return MeetingDetailResponse(
        id=meeting.id,
        title=meeting.title,
        description=meeting.description,
        scheduled_start=meeting.scheduled_start,
        scheduled_end=meeting.scheduled_end,
        actual_start=meeting.actual_start,
        actual_end=meeting.actual_end,
        location=meeting.location,
        camera_id=meeting.camera_id,
        status=meeting.status,
        created_by=meeting.created_by,
        created_at=meeting.created_at,
        updated_at=meeting.updated_at,
        participants=participants,
    )


async def _list_participants(
    db: AsyncSession,
    meeting_id: int,
) -> list[MeetingParticipantResponse]:
    rows = await repository.list_meeting_participants(db=db, meeting_id=meeting_id)
    return [
        MeetingParticipantResponse(
            id=participant.id,
            employee_id=participant.employee_id,
            employee_name=employee_name,
            status=participant.status,
            check_in_time=participant.check_in_time,
            check_in_log_id=participant.check_in_log_id,
            note=participant.note,
        )
        for participant, employee_name in rows
    ]


async def _get_meeting_or_404(db: AsyncSession, meeting_id: int) -> Meeting:
    meeting = await repository.get_meeting_record(db=db, meeting_id=meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Khong tim thay cuoc hop")
    return meeting


def _ensure_status(status: str) -> None:
    if status not in ALLOWED_STATUSES:
        allowed = ", ".join(sorted(ALLOWED_STATUSES))
        raise HTTPException(status_code=400, detail=f"Trang thai khong hop le. Chi ho tro: {allowed}")


async def _ensure_camera_exists(db: AsyncSession, camera_id: int) -> None:
    camera = await repository.get_camera_record(db=db, camera_id=camera_id)
    if not camera:
        raise HTTPException(status_code=400, detail="Khong tim thay camera")


def _validate_schedule(start_at, end_at) -> None:
    if end_at and start_at and end_at < start_at:
        raise HTTPException(status_code=400, detail="Thoi gian ket thuc phai sau thoi gian bat dau")


