from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException

from infrastructure.database.models import Employee, FaceVector, RecognitionLog, UnknownQueue
from infrastructure.settings.runtime_settings import get_runtime_settings
from infrastructure.vector_db.qdrant_client import upsert_vector
from modules.recognition.orchestrator import process_recognition
from modules.recognition.runtime_store import temp_vectors
from modules.recognition.schemas import ConfirmRequest, ConfirmResponse, RecognizeResponse
from storage.image_store import copy_to_unknown_queue, copy_to_vector_source


async def recognize_face(
    db: AsyncSession,
    image_bytes: bytes,
    camera_id: int | str | None,
) -> RecognizeResponse:
    result = await process_recognition(db, image_bytes, camera_id)

    if result["label"] == "no_face":
        return RecognizeResponse(label="no_face")

    emp_id = result.get("employee_id")
    employee_info = None

    if emp_id:
        query = select(Employee).where(Employee.id == int(emp_id))
        emp_result = await db.execute(query)
        emp_db = emp_result.scalar_one_or_none()
        if emp_db:
            employee_info = {
                "id": emp_db.id,
                "full_name": emp_db.full_name,
            }

    return RecognizeResponse(
        label=result["label"],
        recognition_log_id=result.get("recognition_log_id"),
        employee=employee_info,
        score=result.get("score"),
        candidates=result.get("candidates"),
    )


async def confirm_recognition(
    db: AsyncSession,
    req: ConfirmRequest,
) -> ConfirmResponse:
    query = select(RecognitionLog).where(RecognitionLog.id == req.recognition_log_id)
    result = await db.execute(query)
    log_entry = result.scalar_one_or_none()

    if not log_entry:
        raise HTTPException(status_code=404, detail="Khong tim thay recognition_log_id")

    if log_entry.resolved_at is not None:
        return ConfirmResponse(success=True, message="recognition_log da duoc xu ly")

    temp_entry = temp_vectors.get(req.recognition_log_id)
    vector = temp_entry["vector"] if temp_entry else None
    face_quality = temp_entry["face_quality"] if temp_entry else None

    log_entry.resolved_at = func.now()

    if req.action == "sure_ok":
        log_entry.final_label = "confirmed"
        if vector:
            await _handle_selective_upsert(
                db=db,
                emp_id=log_entry.employee_id,
                vector=vector,
                source="auto_sure",
                score=log_entry.top_score,
                source_image_path=log_entry.face_image_path,
                quality_score=face_quality,
            )

    elif req.action == "sure_wrong_choose":
        if not req.employee_id:
            raise HTTPException(status_code=400, detail="action='sure_wrong_choose' yeu cau employee_id")
        log_entry.employee_id = req.employee_id
        log_entry.final_label = "confirmed"
        if vector:
            await _handle_selective_upsert(
                db=db,
                emp_id=req.employee_id,
                vector=vector,
                source="manual",
                score=log_entry.top_score,
                source_image_path=log_entry.face_image_path,
                quality_score=face_quality,
            )

    elif req.action == "sure_wrong_no_match":
        log_entry.final_label = "rejected"
        log_entry.employee_id = None
        if vector:
            new_uq = UnknownQueue(
                image_path=await copy_to_unknown_queue(log_entry.face_image_path),
                vector=vector,
                face_quality=face_quality,
                attempt_count=1,
            )
            db.add(new_uq)

    elif req.action == "review_correct":
        log_entry.final_label = "confirmed"
        if vector:
            await _handle_selective_upsert(
                db=db,
                emp_id=log_entry.employee_id,
                vector=vector,
                source="auto_reviewed",
                score=log_entry.top_score,
                source_image_path=log_entry.face_image_path,
                quality_score=face_quality,
            )

    elif req.action == "review_choose":
        if not req.employee_id:
            raise HTTPException(status_code=400, detail="action='review_choose' yeu cau employee_id")
        log_entry.employee_id = req.employee_id
        log_entry.final_label = "confirmed"
        if vector:
            await _handle_selective_upsert(
                db=db,
                emp_id=req.employee_id,
                vector=vector,
                source="manual",
                score=log_entry.top_score,
                source_image_path=log_entry.face_image_path,
                quality_score=face_quality,
            )

    elif req.action == "review_no_match":
        log_entry.final_label = "rejected"
        log_entry.employee_id = None
        if vector:
            new_uq = UnknownQueue(
                image_path=await copy_to_unknown_queue(log_entry.face_image_path),
                vector=vector,
                face_quality=face_quality,
                attempt_count=1,
            )
            db.add(new_uq)

    else:
        raise HTTPException(status_code=400, detail="Action khong hop le")

    await db.commit()

    if req.recognition_log_id in temp_vectors:
        del temp_vectors[req.recognition_log_id]

    return ConfirmResponse(success=True)


async def _handle_selective_upsert(
    db: AsyncSession,
    emp_id: int,
    vector: list[float],
    source: str,
    score: float,
    source_image_path: str | None,
    quality_score: float | None,
) -> None:
    runtime_settings = await get_runtime_settings(db)
    count_query = select(func.count()).where(FaceVector.employee_id == emp_id, FaceVector.is_active == True)
    count_result = await db.execute(count_query)
    vec_count = count_result.scalar()

    if (score and score < runtime_settings.upsert_score_max) or (
        vec_count < runtime_settings.upsert_min_vecs
    ):
        if not source_image_path:
            raise HTTPException(status_code=400, detail="Thieu anh nguon de tao vector moi")

        vector_source_path = await copy_to_vector_source(source_image_path)
        new_vec = FaceVector(
            employee_id=emp_id,
            qdrant_point_id=0,
            source=source,
            source_image_path=vector_source_path,
            quality_score=quality_score,
            score_at_create=score,
            is_active=True,
        )
        db.add(new_vec)
        await db.flush()

        new_vec.qdrant_point_id = new_vec.id

        payload = {
            "employee_id": emp_id,
            "face_vec_id": new_vec.id,
            "is_active": True,
        }
        upsert_vector(new_vec.id, vector, payload)
