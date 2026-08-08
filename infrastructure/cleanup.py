import asyncio
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import select

from core.config import settings
from infrastructure.database.models import Employee, FaceVector, RecognitionLog, UnknownQueue
from infrastructure.database.session import AsyncSessionLocal
from infrastructure.settings.runtime_settings import get_runtime_settings
from storage.image_store import delete_image, ensure_storage_dirs, normalize_relative_path


async def cleanup_old_images() -> dict[str, int]:
    ensure_storage_dirs()

    async with AsyncSessionLocal() as db:
        runtime_settings = await get_runtime_settings(db)
        retention_days = runtime_settings.image_retention_days
        cutoff = datetime.now() - timedelta(days=retention_days)
        protected_paths = await _load_protected_paths(db)
        deleted_recognition_log_images = await _cleanup_old_recognition_log_images(
            db=db,
            cutoff=cutoff,
            protected_paths=protected_paths,
        )
        await db.commit()

    deleted_unreferenced_files = _cleanup_unreferenced_files(
        cutoff=cutoff,
        protected_paths=protected_paths,
    )
    return {
        "deleted_recognition_log_images": deleted_recognition_log_images,
        "deleted_unreferenced_files": deleted_unreferenced_files,
        "retention_days": retention_days,
    }


async def run_periodic_cleanup() -> None:
    while True:
        try:
            await cleanup_old_images()
        except Exception as error:
            print(f"Loi cleanup anh dinh ky: {error}")
        await asyncio.sleep(settings.IMAGE_CLEANUP_INTERVAL_HOURS * 3600)


async def _load_protected_paths(db) -> set[str]:
    protected_paths: set[str] = set()

    avatar_result = await db.execute(select(Employee.avatar_path).where(Employee.avatar_path.is_not(None)))
    protected_paths.update(normalize_relative_path(path) for path in avatar_result.scalars().all() if path)

    vector_result = await db.execute(select(FaceVector.source_image_path).where(FaceVector.source_image_path.is_not(None)))
    protected_paths.update(normalize_relative_path(path) for path in vector_result.scalars().all() if path)

    unknown_result = await db.execute(
        select(UnknownQueue.image_path).where(
            UnknownQueue.resolved_at.is_(None),
            UnknownQueue.image_path.is_not(None),
        )
    )
    protected_paths.update(normalize_relative_path(path) for path in unknown_result.scalars().all() if path)

    return protected_paths


async def _cleanup_old_recognition_log_images(db, cutoff: datetime, protected_paths: set[str]) -> int:
    log_result = await db.execute(
        select(RecognitionLog).where(
            RecognitionLog.face_image_path.is_not(None),
            RecognitionLog.captured_at < cutoff,
        )
    )
    old_logs = list(log_result.scalars().all())
    deleted_count = 0

    for log_entry in old_logs:
        relative_path = normalize_relative_path(log_entry.face_image_path)
        if relative_path in protected_paths:
            continue
        await delete_image(relative_path)
        log_entry.face_image_path = None
        deleted_count += 1

    return deleted_count


def _cleanup_unreferenced_files(cutoff: datetime, protected_paths: set[str]) -> int:
    root = Path(settings.IMAGE_STORAGE_PATH)
    if not root.exists():
        return 0

    deleted_count = 0
    for file_path in root.rglob("*"):
        if not file_path.is_file():
            continue

        relative_path = normalize_relative_path(file_path.relative_to(root).as_posix())
        if relative_path in protected_paths:
            continue

        file_mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
        if file_mtime < cutoff:
            try:
                file_path.unlink()
                deleted_count += 1
            except OSError as error:
                print(f"Loi khi cleanup file {file_path}: {error}")

    return deleted_count
