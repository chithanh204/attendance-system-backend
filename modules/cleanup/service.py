from modules.admin.schemas import CleanupRunResponse
from infrastructure.cleanup import cleanup_old_images


async def run_manual_cleanup() -> CleanupRunResponse:
    """Chay cleanup anh ngay lap tuc de admin chu dong don anh qua han khi can."""
    summary = await cleanup_old_images()
    return CleanupRunResponse(
        success=True,
        deleted_recognition_log_images=summary["deleted_recognition_log_images"],
        deleted_unreferenced_files=summary["deleted_unreferenced_files"],
        retention_days=summary["retention_days"],
    )
