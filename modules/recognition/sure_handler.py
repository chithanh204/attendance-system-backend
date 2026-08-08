from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.models import RecognitionLog
from modules.recognition.runtime_store import temp_vectors
from storage.image_store import save_recognition_log_image


async def handle(
    db: AsyncSession,
    top_candidate: dict[str, Any],
    vector: list[float],
    face_quality: float,
    image_bytes: bytes,
    camera_id: int | str | None,
) -> dict[str, Any]:
    image_path = await save_recognition_log_image(image_bytes)

    emp_id = top_candidate["employee_id"]
    top_score = top_candidate["score"]

    if isinstance(camera_id, str):
        camera_id = int(camera_id)

    log_entry = RecognitionLog(
        camera_id=camera_id,
        face_image_path=image_path,
        result_label="sure",
        top_score=top_score,
        employee_id=emp_id,
    )
    db.add(log_entry)
    await db.flush()

    temp_vectors[log_entry.id] = {
        "vector": vector,
        "face_quality": face_quality,
    }

    return {
        "label": "sure",
        "employee_id": emp_id,
        "score": top_score,
        "recognition_log_id": log_entry.id,
    }
