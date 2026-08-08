from fastapi import HTTPException, UploadFile
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.vector_db.qdrant_client import delete_vectors, set_vector_active, set_vectors_active
from modules.admin.schemas import AdminActionResponse, EmployeeListItemResponse, EmployeeVectorItemResponse
from modules.employees import repository
from modules.employees import support
from modules.users import repository as users_repository
from modules.users import service as users_service
from storage.image_store import build_image_url, save_avatar_image


async def list_employees(
    db: AsyncSession,
    status_filter: str | None = None,
) -> list[EmployeeListItemResponse]:
    """Lay danh sach nhan vien kem avatar va so vector active."""
    rows = await repository.list_employee_records(db, status=status_filter)
    return [
        EmployeeListItemResponse(
            id=employee.id,
            full_name=employee.full_name,
            employee_code=employee.employee_code,
            avatar_path=employee.avatar_path,
            avatar_url=build_image_url(employee.avatar_path),
            status=employee.status,
            vector_count=int(vector_count),
        )
        for employee, vector_count in rows
    ]


async def list_employee_vectors(
    db: AsyncSession,
    emp_id: int,
) -> list[EmployeeVectorItemResponse]:
    """Lay danh sach vector active cua nhan vien kem dung anh nguon va diem tao vector."""
    employee = await repository.get_employee_record(db, emp_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Khong tim thay nhan vien")

    vectors = await repository.get_employee_vector_records(db, emp_id)
    return [
        EmployeeVectorItemResponse(
            id=vector.id,
            source=vector.source,
            source_image_path=vector.source_image_path,
            source_image_url=build_image_url(vector.source_image_path),
            quality_score=vector.quality_score,
            score_at_create=vector.score_at_create,
            created_at=vector.created_at,
        )
        for vector in vectors
    ]


async def create_employee(
    db: AsyncSession,
    full_name: str,
    employee_code: str,
    avatar: UploadFile,
    vector_images: list[UploadFile] | None,
) -> tuple[bool, int]:
    """Tao nhan vien moi tu avatar va toi da 5 anh bo sung de sinh vector."""
    avatar_bytes = await support.read_required_file(upload_file=avatar, field_name="avatar")
    clean_vector_files = support.normalize_upload_files(files=vector_images)
    support.validate_vector_upload_limit(clean_vector_files)

    try:
        employee = await repository.create_employee_record(
            db=db,
            full_name=full_name,
            employee_code=employee_code,
            avatar_path=None,
        )

        employee.avatar_path = await save_avatar_image(
            image_bytes=avatar_bytes,
            employee_id=employee.id,
            original_name=avatar.filename,
        )

        if clean_vector_files:
            for upload_file in clean_vector_files:
                await support.create_face_vector_from_upload(
                    db=db,
                    employee_id=employee.id,
                    upload_file=upload_file,
                    source="manual",
                )
        else:
            await support.create_face_vector_from_avatar(
                db=db,
                employee_id=employee.id,
                avatar_bytes=avatar_bytes,
                avatar_name=avatar.filename,
            )

        await db.commit()
        return True, employee.id
    except IntegrityError as error:
        await db.rollback()
        if "unique" in str(error).lower():
            raise HTTPException(
                status_code=400,
                detail="Ma nhan vien (employee_code) da ton tai. Vui long chon ma khac!",
            )
        raise


async def update_employee_avatar(
    db: AsyncSession,
    emp_id: int,
    avatar: UploadFile,
) -> bool:
    """Doi avatar cho nhan vien ma khong lam thay doi cac vector dang co."""
    employee = await repository.get_employee_record(db, emp_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Khong tim thay nhan vien")

    avatar_bytes = await support.read_required_file(upload_file=avatar, field_name="avatar")
    employee.avatar_path = await save_avatar_image(
        image_bytes=avatar_bytes,
        employee_id=employee.id,
        original_name=avatar.filename,
    )
    await db.commit()
    return True


async def add_employee_vectors(
    db: AsyncSession,
    emp_id: int,
    vector_images: list[UploadFile] | None,
) -> bool:
    """Bo sung toi da 5 vector moi cho nhan vien cu bang anh upload truc tiep."""
    employee = await repository.get_employee_record(db, emp_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Khong tim thay nhan vien")

    clean_vector_files = support.normalize_upload_files(files=vector_images)
    if not clean_vector_files:
        raise HTTPException(status_code=400, detail="Can it nhat 1 anh de bo sung vector")
    support.validate_vector_upload_limit(clean_vector_files)

    for upload_file in clean_vector_files:
        await support.create_face_vector_from_upload(
            db=db,
            employee_id=employee.id,
            upload_file=upload_file,
            source="manual",
        )

    await db.commit()
    return True


async def delete_employee_vector(db: AsyncSession, emp_id: int, vec_id: int) -> bool:
    """Xoa mem mot vector cua nhan vien va tat point tuong ung trong Qdrant."""
    vector = await repository.get_employee_vector_record(db, emp_id, vec_id)
    if not vector:
        raise HTTPException(status_code=404, detail="Khong tim thay vector")

    vector.is_active = False
    set_vector_active(vector.qdrant_point_id, False)
    await db.commit()
    return True


async def deactivate_employee(db: AsyncSession, emp_id: int) -> AdminActionResponse:
    """Vo hieu hoa nhan vien, toan bo vector va account lien ket neu co."""
    employee = await repository.get_employee_record(db, emp_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Khong tim thay nhan vien")

    linked_user = await users_repository.get_user_by_employee_id(db, emp_id)
    vectors = await repository.get_employee_vector_records(db, emp_id, include_inactive=True)

    employee.status = "inactive"
    point_ids = []
    for vector in vectors:
        vector.is_active = False
        point_ids.append(vector.qdrant_point_id)

    set_vectors_active(point_ids, False)

    if linked_user:
        linked_user.is_active = False

    await db.commit()
    return AdminActionResponse(success=True, message="Da vo hieu hoa nhan vien")


async def reactivate_employee(db: AsyncSession, emp_id: int) -> AdminActionResponse:
    """Kich hoat lai nhan vien, account lien ket va toan bo vector cua nhan vien do."""
    employee = await repository.get_employee_record(db, emp_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Khong tim thay nhan vien")

    linked_user = await users_repository.get_user_by_employee_id(db, emp_id)
    vectors = await repository.get_employee_vector_records(db, emp_id, include_inactive=True)

    employee.status = "active"
    point_ids = []
    for vector in vectors:
        vector.is_active = True
        point_ids.append(vector.qdrant_point_id)

    set_vectors_active(point_ids, True)

    if linked_user:
        linked_user.is_active = True

    await db.commit()
    return AdminActionResponse(success=True, message="Da kich hoat lai nhan vien")


async def permanently_delete_employee(db: AsyncSession, emp_id: int) -> AdminActionResponse:
    """Xoa han nhan vien, toan bo vector, point Qdrant va account lien ket neu co."""
    employee = await repository.get_employee_record(db, emp_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Khong tim thay nhan vien")

    linked_user = await users_repository.get_user_by_employee_id(db, emp_id)
    vectors = await repository.get_employee_vector_records(db, emp_id, include_inactive=True)
    point_ids = [vector.qdrant_point_id for vector in vectors]

    delete_vectors(point_ids)
    await repository.clear_employee_links_in_logs(db, emp_id)
    await repository.delete_face_vectors_by_employee_id(db, emp_id)

    if linked_user:
        await users_service.cleanup_user_links_before_delete(db=db, user=linked_user)
        await db.delete(linked_user)

    await db.delete(employee)
    await db.commit()
    return AdminActionResponse(success=True, message="Da xoa han nhan vien")
